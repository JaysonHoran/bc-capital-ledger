"""Build and verify the unified research database, directory and browser data."""
from collections import defaultdict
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
    relationship TEXT CHECK(relationship IN ('project','duplicate_id','related')), note TEXT,
    PRIMARY KEY(project,mpi_id));
CREATE TABLE directory_entries(
    entry_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    sources TEXT NOT NULL CHECK(sources IN ('both','financial','inventory')),
    entry_kind TEXT NOT NULL CHECK(entry_kind IN ('single','matched','grouped')),
    funding TEXT NOT NULL CHECK(funding IN ('provincial_ledger','public_inventory','private_or_unflagged')),
    is_public INTEGER NOT NULL CHECK(is_public IN (0,1)),
    is_provincial INTEGER NOT NULL CHECK(is_provincial IN (0,1)),
    is_federal INTEGER NOT NULL CHECK(is_federal IN (0,1)),
    is_municipal INTEGER NOT NULL CHECK(is_municipal IN (0,1)),
    sector TEXT NOT NULL,
    municipality TEXT,
    region TEXT,
    mpi_status TEXT,
    first_through TEXT NOT NULL,
    latest_through TEXT NOT NULL,
    display_cost_m REAL,
    display_cost_source TEXT NOT NULL CHECK(display_cost_source IN ('financial','inventory')),
    display_cost_through TEXT NOT NULL,
    fiscal_cost_m REAL,
    fiscal_through TEXT,
    mpi_cost_m REAL,
    mpi_through TEXT,
    fiscal_series_count INTEGER NOT NULL,
    mpi_series_count INTEGER NOT NULL,
    fiscal_records INTEGER NOT NULL,
    mpi_records INTEGER NOT NULL,
    total_records INTEGER NOT NULL,
    primary_fiscal_id TEXT,
    primary_mpi_id INTEGER,
    fiscal_sector TEXT,
    mpi_category TEXT,
    note TEXT
);
CREATE TABLE directory_members(
    entry_id TEXT NOT NULL REFERENCES directory_entries,
    source TEXT NOT NULL CHECK(source IN ('financial','inventory')),
    source_id TEXT NOT NULL,
    member_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('primary','duplicate_id','related')),
    first_through TEXT NOT NULL,
    last_through TEXT NOT NULL,
    latest_cost_m REAL,
    record_count INTEGER NOT NULL,
    note TEXT,
    PRIMARY KEY(entry_id,source,source_id),
    UNIQUE(source,source_id)
);
CREATE INDEX directory_members_lookup ON directory_members(source,source_id);
CREATE VIEW mpi_comparisons AS
SELECT i.through,i.issue,m.mpi_id,m.name AS inventory_name,m.cost_m AS inventory_m,
       r.report,o.project,o.raw AS fiscal_name,o.total AS fiscal_m,
       round(o.total-m.cost_m,3) AS difference_m, o.page,m.source_row
FROM mpi_links l JOIN mpi_observations m USING(mpi_id)
JOIN mpi_issues i USING(issue) JOIN reports r ON r.through=i.through AND r.report<>'U2013'
JOIN observations o ON o.report=r.report AND o.project=l.project AND o.total IS NOT NULL
WHERE l.relationship='project';
CREATE VIEW unified_observations AS
SELECT dm.entry_id,
       'financial' AS source,
       o.project AS source_id,
       o.report AS publication,
       r.through AS through,
       r.published AS published,
       o.raw AS reported_name,
       CAST(o.total AS REAL) AS cost_m,
       CAST(o.spent AS REAL) AS spent_m,
       CAST(o.remaining AS REAL) AS remaining_m,
       CAST(NULL AS TEXT) AS status,
       o.sector AS sector_or_category,
       CAST(NULL AS TEXT) AS municipality,
       CAST(NULL AS TEXT) AS region,
       1 AS public_flag,
       1 AS provincial_flag,
       CAST(NULL AS TEXT) AS start_date,
       o.finish AS finish_date,
       'p. ' || o.page AS source_location,
       r.url || '#page=' || o.page AS source_url,
       o.approved_share AS approved_share_m, o.forecast_share AS forecast_share_m
FROM observations o
JOIN reports r USING(report)
JOIN directory_members dm ON dm.source='financial' AND dm.source_id=o.project
UNION ALL
SELECT dm.entry_id,
       'inventory' AS source,
       CAST(m.mpi_id AS TEXT) AS source_id,
       m.issue AS publication,
       i.through AS through,
       CAST(NULL AS TEXT) AS published,
       m.name AS reported_name,
       m.cost_m AS cost_m,
       CAST(NULL AS REAL) AS spent_m,
       CAST(NULL AS REAL) AS remaining_m,
       m.status AS status,
       m.category AS sector_or_category,
       m.municipality AS municipality,
       m.region AS region,
       m.public AS public_flag,
       m.provincial AS provincial_flag,
       m.start AS start_date,
       m.finish AS finish_date,
       'Row ' || m.source_row AS source_location,
       i.workbook AS source_url, NULL, NULL
FROM mpi_observations m
JOIN mpi_issues i USING(issue)
JOIN directory_members dm ON dm.source='inventory' AND dm.source_id=CAST(m.mpi_id AS TEXT);
"""


def unified_sector(fiscal_sector, mpi_category):
    if fiscal_sector:
        if fiscal_sector in ('Health', 'Schools', 'Post-secondary', 'Housing'):
            return fiscal_sector
        if fiscal_sector.startswith('Transportation'):
            return 'Transportation & warehousing'
        if fiscal_sector == 'Power':
            return 'Power & utilities'
        if fiscal_sector.startswith('Other '):
            return 'Other'
    if mpi_category:
        c = mpi_category.replace('Residential Commercial', 'Residential/Commercial')
        mapping = {
            'Residential/Commercial': 'Residential & commercial',
            'Utilities (incl sewage treatment)': 'Power & utilities',
            'Public Services': 'Public services',
            'Transportation & Warehousing': 'Transportation & warehousing',
            'Mining & Oil & Gas Extraction': 'Mining, oil & gas',
            'Manufacturing': 'Manufacturing',
            'Other Services': 'Other',
        }
        if c in mapping:
            return mapping[c]
        lc = c.lower()
        if any(k in lc for k in ('utilities', 'sewage', 'waste treatment', 'water,')):
            return 'Power & utilities'
        if any(k in lc for k in ('educational', 'health care', 'correctional', 'public administration', 'information services', 'transportation/education')):
            return 'Public services'
        if any(k in lc for k in ('pipeline', 'port', 'harbour', 'warehousing', 'transportation', 'compressor station')):
            return 'Transportation & warehousing'
        if any(k in lc for k in ('mining', 'oil', 'gas processing', 'carbon capture')):
            return 'Mining, oil & gas'
        if 'manufacturing' in lc:
            return 'Manufacturing'
        if any(k in lc for k in ('residential', 'commercial', 'retail', 'accommodation', 'resort', 'housing')):
            return 'Residential & commercial'
        return 'Other'
    return 'Not classified'


def build_directory(db, links):
    # Gather per-project financial histories ordered by cutoff date
    f_hist = defaultdict(list)
    for row in db.execute(
        """SELECT o.project, o.label, o.raw, o.sector, r.through, o.report,
                  o.total, o.federal
           FROM observations o JOIN reports r USING(report)
           ORDER BY r.through, r.report"""
    ):
        f_hist[row[0]].append(row)

    # Gather per-mpi_id inventory histories ordered by cutoff date
    m_hist = defaultdict(list)
    for row in db.execute(
        """SELECT m.mpi_id, m.name, m.municipality, m.region, m.category,
                  m.status, i.through, m.issue, m.cost_m,
                  m.public, m.provincial, m.federal, m.municipal
           FROM mpi_observations m JOIN mpi_issues i USING(issue)
           ORDER BY i.through"""
    ):
        m_hist[row[0]].append(row)

    # Connected components across mpi_links using union-find over ('f', pid) and ('m', mid)
    parent = {}

    def find(x):
        while parent.get(x, x) != x:
            parent[x] = parent.get(parent[x], parent[x])
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for pid in f_hist:
        parent[('f', pid)] = ('f', pid)
    for mid in m_hist:
        parent[('m', mid)] = ('m', mid)
    for pid, _, mid, _, _, _ in links:
        union(('f', pid), ('m', mid))

    comp_f = defaultdict(list)
    comp_m = defaultdict(list)
    for kind, key in parent:
        root_node = find((kind, key))
        if kind == 'f':
            comp_f[root_node].append(key)
        else:
            comp_m[root_node].append(key)

    links_by_f = defaultdict(list)
    links_by_m = defaultdict(list)
    for l in links:
        links_by_f[l[0]].append(l)
        links_by_m[l[2]].append(l)

    def last_specific_sector(rows):
        sec = None
        for r in rows:
            if r[3] != 'Adjusted timelines':
                sec = r[3]
        return sec or rows[-1][3]

    entries = []
    members = []

    all_roots = sorted(set(comp_f) | set(comp_m))
    for root_node in all_roots:
        fids = sorted(comp_f.get(root_node, []))
        mids = sorted(comp_m.get(root_node, []))
        comp_links = [l for l in links if l[0] in fids or l[2] in mids]
        direct_links = [l for l in comp_links if l[4] == 'project']
        dup_links = [l for l in comp_links if l[4] == 'duplicate_id']
        rel_links = [l for l in comp_links if l[4] == 'related']

        # Determine canonical entry_id, name, primary IDs, display cost, and kind
        primary_fid = None
        primary_mid = None
        if not mids:
            # Financial-only single entry
            assert len(fids) == 1
            primary_fid = fids[0]
            f_last = f_hist[primary_fid][-1]
            entry_id = primary_fid
            name = f_last[1]
            entry_kind = 'single'
            display_cost_m = f_last[6]
            display_cost_source = 'financial'
            display_cost_through = f_last[4]
            fiscal_cost_m, fiscal_through = display_cost_m, display_cost_through
            mpi_cost_m, mpi_through = None, None
            note = None
        elif not fids:
            # Inventory-only single entry
            assert len(mids) == 1
            primary_mid = mids[0]
            m_last = m_hist[primary_mid][-1]
            entry_id = f'mpi-{primary_mid}'
            name = m_last[1]
            entry_kind = 'single'
            display_cost_m = m_last[8]
            display_cost_source = 'inventory'
            display_cost_through = m_last[6]
            fiscal_cost_m, fiscal_through = None, None
            mpi_cost_m, mpi_through = display_cost_m, display_cost_through
            note = None
        elif direct_links:
            # Direct 'project' link exists (possibly plus duplicate_id and/or related links)
            assert len(direct_links) == 1
            primary_fid = direct_links[0][0]
            primary_mid = direct_links[0][2]
            f_last = f_hist[primary_fid][-1]
            # Latest observation across primary + duplicate MPI IDs (primary wins tie)
            same_scope_mids = [primary_mid] + [l[2] for l in dup_links]
            best_m = max(
                (m_hist[m][-1] for m in same_scope_mids),
                key=lambda r: (r[6], r[0] == primary_mid),
            )
            entry_id = primary_fid
            name = f_last[1]
            entry_kind = 'grouped' if rel_links else 'matched'
            fiscal_cost_m, fiscal_through = f_last[6], f_last[4]
            mpi_cost_m, mpi_through = best_m[8], best_m[6]
            if fiscal_cost_m is not None and (fiscal_through >= mpi_through or mpi_cost_m is None):
                display_cost_m = fiscal_cost_m
                display_cost_source = 'financial'
                display_cost_through = fiscal_through
            elif mpi_cost_m is not None:
                display_cost_m = mpi_cost_m
                display_cost_source = 'inventory'
                display_cost_through = mpi_through
            else:
                display_cost_m = None
                display_cost_source = 'financial'
                display_cost_through = fiscal_through
            parts = []
            if dup_links:
                dup_ids = ', '.join(f'MPI {l[2]}' for l in sorted(dup_links, key=lambda x: x[2]))
                parts.append(f'Includes duplicate provincial inventory ID(s): {dup_ids}.')
            if rel_links:
                parts.append(f'Groups {len(fids)} financial series and {len(mids)} inventory ID(s) for the same undertaking.')
            note = ' '.join(parts) or None
        elif len(fids) == 1:
            # 1 financial entry + 1+ related MPI entries (different scope/split schools/site acquisition)
            primary_fid = fids[0]
            primary_mid = max(mids, key=lambda m: (m_hist[m][-1][6], m_hist[m][-1][8] or -1, m))
            f_last = f_hist[primary_fid][-1]
            m_last = m_hist[primary_mid][-1]
            entry_id = primary_fid
            name = f_last[1]
            entry_kind = 'grouped'
            fiscal_cost_m, fiscal_through = f_last[6], f_last[4]
            mpi_cost_m, mpi_through = m_last[8], m_last[6]
            display_cost_m = fiscal_cost_m
            display_cost_source = 'financial'
            display_cost_through = fiscal_through
            note = f'Related inventory scope ({len(mids)} MPI ID(s)); estimates are kept separate by source.'
        else:
            # Multiple financial entries + 1+ MPI entries (sequential proposals or concurrent split contracts/phases)
            dup_mids = {l[2] for l in dup_links}
            cand_mids = [m for m in mids if m not in dup_mids] or mids
            primary_mid = max(cand_mids, key=lambda m: (m_hist[m][-1][6], m_hist[m][-1][8] or -1, m))
            m_last = m_hist[primary_mid][-1]
            # Check if financial entries overlap in any report
            f_reports = [set(r[5] for r in f_hist[fid]) for fid in fids]
            overlaps = any(
                f_reports[i] & f_reports[j]
                for i in range(len(f_reports))
                for j in range(i + 1, len(f_reports))
            )
            if not overlaps:
                # Sequential proposals (e.g. George Massey Tunnel -> Fraser River Tunnel)
                primary_fid = max(fids, key=lambda fid: f_hist[fid][-1][4])
                f_last = f_hist[primary_fid][-1]
                entry_id = primary_fid
                name = f_last[1]
                entry_kind = 'grouped'
                fiscal_cost_m, fiscal_through = f_last[6], f_last[4]
                mpi_cost_m, mpi_through = m_last[8], m_last[6]
                if fiscal_cost_m is not None and (fiscal_through >= mpi_through or mpi_cost_m is None):
                    display_cost_m, display_cost_source, display_cost_through = fiscal_cost_m, 'financial', fiscal_through
                elif mpi_cost_m is not None:
                    display_cost_m, display_cost_source, display_cost_through = mpi_cost_m, 'inventory', mpi_through
                else:
                    display_cost_m, display_cost_source, display_cost_through = None, 'financial', fiscal_through
                note = f'Groups {len(fids)} sequential financial series with MPI {primary_mid}.'
            else:
                # Concurrent split contracts (P3/Direct) or concurrent phases (Burnaby Hospital, Kelowna/Vernon)
                entry_id = f'mpi-{primary_mid}'
                name = m_last[1]
                entry_kind = 'grouped'
                mpi_cost_m, mpi_through = m_last[8], m_last[6]
                display_cost_m, display_cost_source, display_cost_through = mpi_cost_m, 'inventory', mpi_through
                # Do NOT sum or arbitrarily pick one half of a split contract as fiscal_cost_m
                fiscal_cost_m = None
                fiscal_through = max(f_hist[fid][-1][4] for fid in fids)
                if len(mids) > 1:
                    note = f'Groups {len(fids)} financial series and {len(mids)} inventory IDs for the same undertaking.'
                else:
                    note = f'Whole-project inventory listing; financial reports list {len(fids)} separate contracts or phases.'

        # Aggregate metadata cleanly across all members without inventing values
        all_f_rows = [r for fid in fids for r in f_hist[fid]]
        all_m_rows = [r for mid in mids for r in m_hist[mid]]

        sources = 'both' if (fids and mids) else ('financial' if fids else 'inventory')
        is_public = 1 if (fids or any(r[9] == 1 for r in all_m_rows)) else 0
        is_provincial = 1 if (fids or any(r[10] == 1 for r in all_m_rows)) else 0
        is_federal = 1 if (
            any((r[7] or 0) > 0 for r in all_f_rows) or any(r[11] == 1 for r in all_m_rows)
        ) else 0
        is_municipal = 1 if any(r[12] == 1 for r in all_m_rows) else 0
        funding = 'provincial_ledger' if fids else ('public_inventory' if is_public else 'private_or_unflagged')

        f_sec_rows = f_hist[primary_fid] if primary_fid else (f_hist[fids[0]] if fids else None)
        f_sec = last_specific_sector(f_sec_rows) if f_sec_rows else None

        if mids:
            ref_m_last = m_hist[primary_mid][-1] if primary_mid else max((m_hist[m][-1] for m in mids), key=lambda r: r[6])
            muni = ref_m_last[2] or None
            region = ref_m_last[3] or None
            m_cat = (ref_m_last[4] or '').replace('Residential Commercial', 'Residential/Commercial') or None
            mpi_status = ref_m_last[5] or None
        else:
            muni = region = m_cat = mpi_status = None

        sector = unified_sector(f_sec, m_cat)
        all_dates = [r[4] for r in all_f_rows] + [r[6] for r in all_m_rows]
        first_through = min(all_dates)
        latest_through = max(all_dates)

        entries.append((
            entry_id, name, sources, entry_kind, funding,
            is_public, is_provincial, is_federal, is_municipal,
            sector, muni, region, mpi_status,
            first_through, latest_through,
            display_cost_m, display_cost_source, display_cost_through,
            fiscal_cost_m, fiscal_through, mpi_cost_m, mpi_through,
            len(fids), len(mids), len(all_f_rows), len(all_m_rows), len(all_f_rows) + len(all_m_rows),
            primary_fid, primary_mid, f_sec, m_cat, note,
        ))

        for fid in fids:
            rows_f = f_hist[fid]
            role = 'primary' if fid == primary_fid else 'related'
            f_notes = [l[5] for l in links_by_f.get(fid, []) if l[5]]
            members.append((
                entry_id, 'financial', fid, rows_f[-1][1], role,
                rows_f[0][4], rows_f[-1][4], rows_f[-1][6], len(rows_f),
                f_notes[0] if f_notes else None,
            ))

        for mid in mids:
            rows_m = m_hist[mid]
            m_links = links_by_m.get(mid, [])
            if mid == primary_mid:
                role = 'primary'
            elif any(l[4] == 'duplicate_id' for l in m_links):
                role = 'duplicate_id'
            else:
                role = 'related'
            m_notes = [l[5] for l in m_links if l[5]]
            members.append((
                entry_id, 'inventory', str(mid), rows_m[-1][1], role,
                rows_m[0][6], rows_m[-1][6], rows_m[-1][8], len(rows_m),
                m_notes[0] if m_notes else None,
            ))

    entries.sort(key=lambda e: (e[15] is None, -(e[15] or 0), e[1].lower(), e[0]))
    members.sort(key=lambda m: (m[0], 0 if m[1] == 'financial' else 1, 0 if m[4] == 'primary' else (1 if m[4] == 'duplicate_id' else 2), m[2]))
    return entries, members


db = sqlite3.connect(':memory:')
source = sqlite3.connect((base.parent / 'data/ledger.sqlite').as_uri() + '?mode=ro', uri=True)
source.backup(db)
source.close()
db.execute('pragma foreign_keys=ON')
# Append the earlier financial tables only to the integrated database.
history = base.parent / 'history'
db.execute("ALTER TABLE observations ADD COLUMN approved_share INTEGER")
db.execute("ALTER TABLE observations ADD COLUMN forecast_share INTEGER")
for table, count in [('reports', 41), ('observations', 1842)]:
    with (history / (table + '.csv')).open(encoding='utf8', newline='') as file:
        reader = csv.reader(file)
        cols = next(reader)
        assert cols == [row[1] for row in db.execute('pragma table_info(' + table + ')')]
        records = [[v or None for v in row] for row in reader]
        assert len(records) == count
        db.executemany('INSERT INTO ' + table + ' VALUES (' + ','.join('?' * len(cols)) + ')', records)
assert db.execute("SELECT count(DISTINCT report), count(DISTINCT sha256) FROM reports").fetchone() == (85,85)
assert not list(db.execute("SELECT report,project FROM observations GROUP BY 1,2 HAVING count(*)<>1"))
assert not list(db.execute("SELECT project FROM observations GROUP BY 1 HAVING count(DISTINCT label)>1"))
earlier = list(db.execute("""SELECT report,title,published,through,url,total,pages
    FROM reports WHERE substr(report,2,4) < '2016' ORDER BY through, report"""))
old_rows = []
for q, title, published, cut, url, total, pages in earlier:
    rows = list(db.execute('SELECT * FROM observations WHERE report=? ORDER BY rowid', (q,)))
    assert rows and url.startswith('https://')
    limits = list(map(int, pages.split('-')))
    for row in rows:
        assert limits[0] <= row[5] <= limits[-1]
        spent, remaining, estimate, internal, p3, federal, other, approved, forecast = row[7:]
        if forecast is not None:
            assert approved is not None and all(x is None for x in row[7:14])
        elif estimate is not None:
            assert estimate == (spent or 0) + (remaining or 0)
            assert estimate == sum(x or 0 for x in row[10:14])
        else:
            assert q in ('B2010','Y2010','Q2010','Q2010B')
    if total is not None:
        assert sum(row[9] or 0 for row in rows) == total, q
    old_rows.extend(rows)
assert len(old_rows) == 1842 and sum(r[15] is not None for r in old_rows) == 138
assert sum(r[5] is not None for r in earlier) == 28
with (history / 'subtotals.csv').open(encoding='utf8', newline='') as file:
    checks = list(csv.DictReader(file))
    assert len(checks) == 54 and {c['report'] for c in checks} == {r[0] for r in earlier if r[5] is None}
    for c in checks:
        sector = {'power':'Power', 'health':'Health', 'post-secondary':'Post-secondary',
                  'transportation':'Transportation', 'other':'Other capital'}[c['line'].split()[1]]
        values = [r[15] if r[15] is not None else r[9] for r in old_rows
                  if r[0] == c['report'] and r[4] == sector]
        assert values and sum(values) == int(c['amount']), c
db.executescript(schema)

tables = {}
for table in ['issues', 'observations', 'links']:
    with (base / (table + '.csv')).open(encoding='utf8', newline='') as file:
        rows = csv.reader(file)
        header = next(rows)
        assert header == [r[1] for r in db.execute('pragma table_info(mpi_' + table + ')')]
        db.executemany(
            'INSERT INTO mpi_' + table + ' VALUES (' + ','.join(['?'] * len(header)) + ')',
            ([v or None for v in row] for row in rows),
        )
    tables[table] = list(db.execute('SELECT * FROM mpi_' + table + ' ORDER BY rowid'))
db.commit()

issues, rows, links = tables.values()
assert len(issues) == 76 and len(rows) == 71674 and len({r[1] for r in rows}) == 3709
assert {f'{y}Q{q}' for y in range(2006, 2026) for q in range(1, 5)} - {r[0] for r in issues} == {
    '2024Q2', '2024Q3', '2025Q1', '2025Q4'
}
# Regression checks for the 2016-2025 inventory counts
later_issues = [r for r in issues if r[0] >= '2016Q1']
later_rows = [r for r in rows if r[0] >= '2016Q1']
assert len(later_issues) == 36 and len(later_rows) == 34729 and len({r[1] for r in later_rows}) == 2188
assert len({r[1] for r in later_rows if r[8]}) == 805
ALLOWED_HOSTS = (
    'www2.gov.bc.ca/assets/',
    'www.jtst.gov.bc.ca/ministry/major_projects_inventory/',
    'www.jti.gov.bc.ca/ministry/major_projects_inventory/',
)
for q, cut, sheet, n, p, v, sha, url in issues:
    assert len(sha) == 64 and url.startswith('https://web.archive.org/web/') and any(h in url for h in ALLOWED_HOSTS), (q, url)
    assert cut == q[:4] + ['', '-03-31', '-06-30', '-09-30', '-12-31'][int(q[-1])]
    assert db.execute(
        'SELECT count(*),sum(public),sum(provincial) FROM mpi_observations WHERE issue=?', (q,)
    ).fetchone() == (n, p, v), (q, n, p, v)
    rep_hits = sum(1 for _ in db.execute('SELECT 1 FROM reports WHERE through=?', (cut,)))
    expected_hits = 0 if q == '2006Q4' else (2 if q == '2013Q1' else 1)
    assert rep_hits == expected_hits, (q, cut, rep_hits)
assert issues[-1][3:6] == (1004, 344, 182) and issues[-3][3:6] == (1007, 357, 193)
assert all((r[2] or (r[0], r[1]) == ('2008Q4', 2111)) and (r[7] is None or r[7] >= 0) and all(x in (0, 1, None) for x in r[8:13]) for r in rows)

# Validate link integrity: project links strictly 1-to-1; duplicate_id & related must carry explanatory notes
names = {r[1]: r[2] for r in rows}
ledger = dict(db.execute('SELECT project,label FROM observations'))
direct = [r for r in links if r[4] == 'project']
dups = [r for r in links if r[4] == 'duplicate_id']
related = [r for r in links if r[4] == 'related']
assert len(links) == 362 and len(direct) == 253 and len(dups) == 15 and len(related) == 94
assert len(direct) == len({r[0] for r in direct}) == len({r[2] for r in direct})
for project, label, key, name, kind, note in links:
    assert names[key] == name, (key, names[key], name)
    assert ledger[project] == label, (project, ledger[project], label)
    assert (kind != 'project') == bool(note), (project, key, kind, note)

# Build and populate the unified directory tables
dir_entries, dir_members = build_directory(db, links)
db.executemany(
    'INSERT INTO directory_entries VALUES (' + ','.join(['?'] * 32) + ')', dir_entries
)
db.executemany(
    'INSERT INTO directory_members VALUES (' + ','.join(['?'] * 10) + ')', dir_members
)
db.commit()

# Independent completeness & partition assertions on the unified layer
assert db.execute("SELECT count(*) FROM directory_members WHERE source='financial'").fetchone()[0] == 413
assert db.execute("SELECT count(*) FROM directory_members WHERE source='inventory'").fetchone()[0] == 3709
assert db.execute('SELECT sum(fiscal_records), sum(mpi_records), sum(total_records) FROM directory_entries').fetchone() == (7084, 71674, 78758)
assert db.execute('SELECT count(*) FROM unified_observations').fetchone()[0] == 78758
assert db.execute('SELECT count(DISTINCT entry_id) FROM unified_observations').fetchone()[0] == len(dir_entries)
assert not list(db.execute('pragma foreign_key_check'))

assert db.execute('SELECT count(forecast_share_m) FROM unified_observations').fetchone() == (138,)

# Coverage and funding labels used by the browser.
assert db.execute("SELECT count(*) FROM directory_entries WHERE first_through < '2016-01-01'").fetchone() == (2420,)
assert db.execute('''SELECT count(*) FROM (SELECT entry_id FROM unified_observations
    GROUP BY entry_id HAVING max(public_flag) IS NULL)''').fetchone() == (927,)
assert len([r for r in rows if r[0] < '2016Q1']) == 36945

# Verify mpi_comparisons independently in Python
q = db.execute('SELECT * FROM mpi_comparisons ORDER BY through,mpi_id')
pairs = q.fetchall()
assert sum(1 for r in pairs if r[1] >= '2016Q1') == 2059
comp_buf = io.StringIO()
writer = csv.writer(comp_buf, lineterminator='\n')
writer.writerow([v[0] for v in q.description])
writer.writerows(pairs)

index = {r[2]: r[0] for r in direct}
reports = dict(db.execute("SELECT through,report FROM reports WHERE report<>'U2013'"))
by_issue = {r[0]: reports[r[1]] for r in issues if r[1] in reports}
fiscal = {(q, p): v for q, p, v in db.execute('SELECT report,project,total FROM observations WHERE total IS NOT NULL')}
expected = {
    (q, k, cost, fiscal[by_issue[q], index[k]])
    for q, k, _, _, _, _, _, cost, *rest in rows
    if q in by_issue and k in index and (by_issue[q], index[k]) in fiscal
}
assert len(expected) == len(pairs) and expected == {(r[1], r[2], r[4], r[8]) for r in pairs}

# Export directory.csv from directory_entries
dq = db.execute('SELECT * FROM directory_entries')
dir_cols = [v[0] for v in dq.description]
dir_rows = dq.fetchall()
dir_buf = io.StringIO()
dwriter = csv.writer(dir_buf, lineterminator='\n')
dwriter.writerow(dir_cols)
dwriter.writerows(dir_rows)

# Store repeating labels once. Browser reads the exact same directory & members tables from SQLite.
pool = {}
fields = [2, 3, 4, 5, 6, 13, 14]
packed = [[pool.setdefault(v, len(pool)) if i in fields else v for i, v in enumerate(r)] for r in rows]
data = dict(
    earlierReports=[[q,t,p,d,url,[None,None,total],pages] for q,t,p,d,url,total,pages in earlier],
    earlierRows=old_rows,
    issues=issues,
    links=links,
    directory=[list(r) for r in dir_rows],
    members=[list(r) for r in db.execute('SELECT * FROM directory_members ORDER BY entry_id, source, source_id')],
    fields=fields,
    labels=list(pool),
    rows=packed,
)
script = 'const inventory=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n'

for name, output in [
    ('series.js', script),
    ('comparisons.csv', comp_buf.getvalue()),
    ('directory.csv', dir_buf.getvalue()),
]:
    if '--build' in sys.argv:
        (base / name).write_bytes(output.encode('utf8'))
    assert (base / name).read_bytes() == output.encode('utf8'), f'{name} out of date (run with --build)'

path = base / 'combined.sqlite'
if '--build' in sys.argv:
    with sqlite3.connect(path) as target:
        db.backup(target)
    target.close()

with sqlite3.connect(path.as_uri() + '?mode=ro', uri=True) as saved:
    assert saved.execute('pragma integrity_check').fetchone() == ('ok',)
    assert not list(saved.execute('pragma foreign_key_check'))
    for table in [
        'mpi_issues', 'mpi_observations', 'mpi_links',
        'directory_entries', 'directory_members',
        'reports', 'observations', 'mpi_comparisons', 'unified_observations',
    ]:
        sql = 'SELECT * FROM ' + table + ' ORDER BY 1,2,3'
        assert list(saved.execute(sql)) == list(db.execute(sql)), table
saved.close()
db.close()
print(
    f'Verified {len(dir_entries)} unified directory entries, {len(rows)} inventory rows, '
    f'{len(links)} cross-references ({len(direct)} direct, {len(dups)} duplicate IDs, {len(related)} related) '
    f'and {len(pairs)} paired observations.'
)
