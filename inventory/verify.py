"""Build a joint research database from the original ledger and three inventory tables."""
import csv
import io
import json
from pathlib import Path
import sqlite3
import sys

base = Path(__file__).resolve().parent
if not __debug__:
    sys.exit('Run without -O')

schema = """
CREATE TABLE mpi_issues(issue TEXT PRIMARY KEY, through TEXT UNIQUE, worksheet TEXT,
    records INTEGER, public INTEGER, provincial INTEGER, sha256 TEXT, workbook TEXT);
CREATE TABLE mpi_observations(issue TEXT REFERENCES mpi_issues, mpi_id INTEGER,
    name TEXT, municipality TEXT, region TEXT, category TEXT, status TEXT, cost_m REAL,
    public INTEGER, provincial INTEGER, federal INTEGER, municipal INTEGER, other_public INTEGER,
    start TEXT, finish TEXT, source_row INTEGER, PRIMARY KEY(issue,mpi_id), UNIQUE(issue,source_row));
CREATE INDEX mpi_history ON mpi_observations(mpi_id,issue);
CREATE TABLE mpi_links(project TEXT, ledger_name TEXT, mpi_id INTEGER, inventory_name TEXT,
    relationship TEXT CHECK(relationship IN ('project','related')), note TEXT,
    PRIMARY KEY(project,mpi_id));
CREATE VIEW mpi_comparisons AS
SELECT i.through,i.issue,m.mpi_id,m.name AS inventory_name,m.cost_m AS inventory_m,
       r.report,o.project,o.raw AS fiscal_name,o.total AS fiscal_m,
       round(o.total-m.cost_m,3) AS difference_m, o.page,m.source_row
FROM mpi_links l JOIN mpi_observations m USING(mpi_id)
JOIN mpi_issues i USING(issue) JOIN reports r ON r.through=i.through
JOIN observations o ON o.report=r.report AND o.project=l.project
WHERE l.relationship='project';
"""
db = sqlite3.connect(':memory:')
source = sqlite3.connect((base.parent/'data/ledger.sqlite').as_uri()+'?mode=ro',uri=True)
source.backup(db)
source.close()
db.execute('pragma foreign_keys=ON')
db.executescript(schema)
tables = {}
for table in ['issues','observations','links']:
    with (base/(table+'.csv')).open(encoding='utf8', newline='') as file:
        rows = csv.reader(file)
        header = next(rows)
        assert header == [r[1] for r in db.execute('pragma table_info(mpi_'+table+')')]
        db.executemany('INSERT INTO mpi_'+table+' VALUES ('+','.join(['?']*len(header))+')',
                       ([v or None for v in row] for row in rows))
    tables[table] = list(db.execute('SELECT * FROM mpi_'+table+' ORDER BY rowid'))
db.commit()
issues, rows, links = tables.values()
assert len(issues)==36 and len(rows)==34729 and len({r[1] for r in rows})==2188
assert {f'{y}Q{q}' for y in range(2016,2026) for q in range(1,5)}-{r[0] for r in issues} == {
    '2024Q2','2024Q3','2025Q1','2025Q4'}
assert len({r[1] for r in rows if r[8]})==805
for q,cut,sheet,n,p,v,sha,url in issues:
    assert len(sha)==64 and url.startswith('https://web.archive.org/web/') and 'www2.gov.bc.ca/assets/' in url
    assert cut==q[:4]+['','-03-31','-06-30','-09-30','-12-31'][int(q[-1])]
    assert db.execute('SELECT count(*),sum(public),sum(provincial) FROM mpi_observations WHERE issue=?',
                      (q,)).fetchone()==(n,p,v)
    assert sum(1 for x in db.execute('SELECT 1 FROM reports WHERE through=?',(cut,)))==1
assert issues[-1][3:6]==(1004,344,182) and issues[-3][3:6]==(1007,357,193)
assert all(r[2] and (r[7] is None or r[7]>=0) and all(x in (0,1,None) for x in r[8:13]) for r in rows)
assert len(links)==237 and len({v[0] for v in links})==235 and len({v[2] for v in links})==222
names = {r[1]:r[2] for r in rows}
ledger = dict(db.execute('SELECT project,label FROM observations'))
direct = [r for r in links if r[4]=='project']
assert len(direct)==len({r[0] for r in direct})==len({r[2] for r in direct})==202
for project,label,key,name,kind,note in links:
    assert names[key]==name and ledger[project]==label and (kind=='related')==bool(note)
q = db.execute('SELECT * FROM mpi_comparisons ORDER BY through,mpi_id')
pairs = q.fetchall()
assert len(pairs)==2025 and len({r[2] for r in pairs})==201
assert sum(r[9] is None for r in pairs)==15 and sum(r[9]==0 for r in pairs)==1682
assert sum(bool(r[9]) for r in pairs if r[1]=='2025Q3')==16
buf = io.StringIO()
writer = csv.writer(buf,lineterminator='\n')
writer.writerow([v[0] for v in q.description])
writer.writerows(pairs)
# Recreate the join separately without SQL or carry-forward estimates.
index = {r[2]:r[0] for r in direct}
reports = dict(db.execute('SELECT through,report FROM reports'))
by_issue = {r[0]:reports[r[1]] for r in issues}
fiscal = {(q,p):v for q,p,v in db.execute('SELECT report,project,total FROM observations')}
expected = {(q,k,cost,fiscal[by_issue[q],index[k]]) for q,k,_,_,_,_,_,cost,*rest in rows
            if k in index and (by_issue[q],index[k]) in fiscal}
assert len(expected)==len(pairs) and expected=={(r[1],r[2],r[4],r[8]) for r in pairs}

# Store repeating labels once. The browser expands rows using the same column order as the CSV.
pool = {}
fields = [2,3,4,5,6,13,14]
packed = [[pool.setdefault(v,len(pool)) if i in fields else v for i,v in enumerate(r)] for r in rows]
data = dict(issues=issues,links=links,fields=fields,labels=list(pool),rows=packed)
script = 'const inventory='+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';\n'
for name,output in [('series.js',script),('comparisons.csv',buf.getvalue())]:
    if '--build' in sys.argv:
        (base/name).write_bytes(output.encode())
    assert (base/name).read_bytes()==output.encode()
path = base/'combined.sqlite'
if '--build' in sys.argv:
    with sqlite3.connect(path) as target:
        db.backup(target)
    target.close()
with sqlite3.connect(path.as_uri()+'?mode=ro',uri=True) as saved:
    assert saved.execute('pragma integrity_check').fetchone()==('ok',)
    assert not list(saved.execute('pragma foreign_key_check'))
    for table in ['mpi_issues','mpi_observations','mpi_links','reports','observations','mpi_comparisons']:
        sql = 'SELECT * FROM '+table+' ORDER BY 1,2,3'
        assert list(saved.execute(sql))==list(db.execute(sql))
saved.close()
db.close()
print('Verified',len(rows),'inventory rows,',len(links),'cross-references and',len(pairs),'paired observations.')
