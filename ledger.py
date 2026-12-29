"""Rebuild B.C. Capital Ledger from three source tables and the documented joins.

Python 3.11 or later. No network calls or third-party modules.
"""
import csv
import hashlib
import itertools
import json
import re
import sqlite3
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
COLS = "spent remaining total internal p3 federal other".split()
TYPES = ("annual", "yearend", "interim")
RULES = ["Remaining", "Largest", "Last change"]


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write(path, columns, rows):
    with path.open("w", encoding="utf8", newline="") as stream:
        w = csv.writer(stream, lineterminator="\n")
        w.writerow(columns.split())
        w.writerows(rows)


def number(n):
    if n is None or n.strip() in ("", "TBC", "TBD", "N/A"):
        return None
    return int(n)


def project_id(name):
    return "bc-" + hashlib.sha256(name.encode()).hexdigest()[:10]


def inputs():
    labels = read(DATA/"matches.csv")
    match = {(r["report"], r["page"], r["name"]): r["project"] for r in labels}
    assert len(labels) == len(match)
    sources, totals, history = {}, {}, defaultdict(dict)
    for kind in TYPES:
        folder = ROOT / "source" / kind
        for r in read(folder/"sources.csv"):
            q = r["report"]
            assert q not in sources and r["url"].startswith("https://")
            sources[q] = r
        for row in read(folder/"rows.csv"):
            q = row["report"]
            if row["kind"] != "project":
                if row["kind"] == "aggregate":
                    totals[q] = [number(row[k]) for k in COLS]
                continue
            name = match.pop((q,row["page"],row["name"]))
            assert name not in history[q], (q, name)
            row["sector"] = row["sector"].replace("Self-supported transportation","Transportation (self-supported)")
            history[q][name] = dict(report=q, project=project_id(name), label=name, raw=row["name"],
                sector=row["sector"], page=int(row["page"]), finish=row["finish"],
                **{k:number(row[k]) for k in COLS})
    assert not match and sources.keys()==history.keys()==totals.keys()
    seq = sorted(sources, key=lambda q: sources[q]["through"])
    assert len(seq)==len(set(sources[q]["through"] for q in seq))==44
    for q in seq:
        sources[q]["total"] = totals[q][2]
        assert sources[q]["total"] and all(r["page"] > 0 for r in history[q].values())
    assert len({p for q in seq for p in history[q]}) == len({r["project"] for q in seq for r in history[q].values()})
    return seq,sources,history,totals


def bridge(a,b,col="total"):
    # A row needs a reported amount at both dates to count as a revision.
    x,y=({k:r[col] for k,r in group.items() if r[col] is not None} for group in (a,b))
    changes=[y[k]-x[k] for k in x.keys() & y.keys()]
    rise=sum(max(0,d) for d in changes)
    fall=sum(min(0,d) for d in changes)
    added=sum(y[k] for k in y.keys()-x.keys())
    left=-sum(x[k] for k in x.keys()-y.keys())
    assert sum(x.values())+rise+fall+added+left == sum(y.values())
    return [len(changes),rise,fall,rise+fall,added,left]


def compare(reports,history,totals):
    rows=[]
    for a,b in itertools.pairwise(reports):
        for j,col in enumerate(COLS):
            values=bridge(history[a],history[b],col)
            u,v=totals[a][j],totals[b][j]
            residual=None if u is None or v is None else v-u-sum(values[3:])
            rows.append([a,b,col,u,*values,residual,v])
    return rows


def summary(seq,history,totals):
    rows=[]
    end=seq.index("B2026")
    paths={"Endpoints":[seq[0],seq[end]],
           "Budgets":[q for q in seq if q.startswith("B")],
           "Through Budget 2026":seq[:end+1],
           "Through 2026 Q1":seq[:seq.index("Q2026")+1],
           "Through Fall 2026":seq}
    for label,path in paths.items():
        steps=[r for r in compare(path,history,totals) if r[2]=="total"]
        result=[sum(r[i] for r in steps) for i in range(5,11)]
        rows.append([label,len(path),steps[0][3],*result,steps[-1][-1]])
    return rows


def rank(group, prior, rule):
    # Use raw report labels for selection, without a future alias dictionary.
    prior_total={r["raw"]:r["total"] for r in prior.values()}
    ranked=[]
    for name,r in group.items():
        if r["total"] is None or r["remaining"] is None:
            continue
        old=prior_total.get(r["raw"])
        value={"Remaining":r["remaining"],"Largest":r["total"],
               "Last change":0 if old is None else abs(r["total"]-old)}[rule]
        ranked.append((-value,r["raw"],name))
    return [(name,-value) for value,raw,name in sorted(ranked)[:5]]


def trial(seq,history):
    picks,tests=[],[]
    for i in range(1,len(seq)):
        q=seq[i]
        for rule in RULES:
            ranked=rank(history[q],history[seq[i-1]],rule)
            if i==len(seq)-1:
                for pos,(name,score) in enumerate(ranked,1):
                    r=history[q][name]
                    picks.append([q,rule,pos,r["project"],r["raw"],score,r["total"],r["remaining"],r["finish"]])
                continue
            later=seq[i+1]
            pairs={n:(r,history[later][n]) for n,r in history[q].items()
                   if n in history[later] and None not in (r["total"],history[later][n]["total"])}
            change={n:abs(y["total"]-x["total"]) for n,(x,y) in pairs.items()}
            slip={n:int(y["finish"])>int(x["finish"]) for n,(x,y) in pairs.items()
                  if re.fullmatch(r"20\d\d",x["finish"]) and re.fullmatch(r"20\d\d",y["finish"])}
            selected={n for n,v in ranked}
            tests.append([q,later,rule,len(change),len(selected-change.keys()),sum(change.values()),
                          sum(v for k,v in change.items() if k in selected),sum(slip.values()),
                          sum(v for k,v in slip.items() if k in selected)])
    return picks,tests


def database(path,tables):
    path.unlink(missing_ok=True)
    with sqlite3.connect(path) as db:
        for tab,(cols,rows) in tables.items():
            fields=cols.split()
            types={"report","project","label","raw","sector","finish","url","title","through","old_finish","new_finish","old_page","new_page",
                   "published","sha256","pages","notes","earlier","later","measure","method","rule",
                   "support","line","source","reason","event","group_name","choice","scope","evidence","names"}
            defs=", ".join('"'+k+'" '+("TEXT" if k in types else "INTEGER") for k in fields)
            db.execute(f'CREATE TABLE "{tab}" ({defs})')
            db.executemany(f'INSERT INTO "{tab}" VALUES ({",".join("?" for k in fields)})',rows)
        db.executescript("""
        CREATE UNIQUE INDEX observation_key ON observations (report,project);
        CREATE INDEX project_history ON observations (project,report);
        CREATE UNIQUE INDEX report_key ON reports (report);
        CREATE VIEW chronology AS
        SELECT r.through,r.published,o.*,r.url || '#page=' || o.page AS evidence
        FROM observations o JOIN reports r USING(report)
        ORDER BY o.project,r.through;
        """)
    db.close()


def generate(out):
    seq,s,h,t=inputs()
    picks,tests=trial(seq,h)
    annual=read(ROOT/'spending/annual.csv')
    annual_fields="year_end report page support line budget actual prior_actual variance source"
    revisions=[]
    for a,b in itertools.pairwise(seq):
        for name in h[b]:
            if name not in h[a]:
                continue
            x,y=h[a][name],h[b][name]
            delta=y["total"]-x["total"]
            if not delta:
                continue
            revisions.append([a,b,y["project"],name,x["total"],y["total"],delta,
                x["finish"],y["finish"],s[a]["url"]+"#page="+str(x["page"]),s[b]["url"]+"#page="+str(y["page"])])
    sources="report title published through url sha256 pages notes total"
    cols="report project label raw sector page finish "+" ".join(COLS)
    tables={
        "spending":(annual_fields,[[r[k] for k in annual_fields.split()] for r in annual]),
        "revisions":("earlier later project label opening closing movement old_finish new_finish old_page new_page",revisions),
        "reports":(sources,[[s[q][k] for k in sources.split()] for q in seq]),
        "observations":(cols,[[r[k] for k in cols.split()] for q in seq for r in h[q].values()]),
        "bridges":("earlier later measure opening matches increases decreases revisions added removed residual closing",compare(seq,h,t)),
        "comparisons":("method reports opening increases decreases revisions added removed residual closing",summary(seq,h,t)),
        "watchlist":("report rule position project raw score total remaining finish",picks),
        "backtest":("earlier later rule comparable unmatched movement captured delays flagged",tests)
    }
    for tab,(cols,rows) in tables.items():
        if tab != "spending":
            write(out/(tab+".csv"),cols,rows)
    database(out/"ledger.sqlite",tables)
    events=read(DATA/"evidence.csv")
    assert all(e['report'] in seq and e['project'] in {r['project'] for r in h[e['report']].values()} for e in events)
    payload={"maps":[r for r in read(ROOT/"sensitivity/maps.csv") if r["end"] in ("B2026","Q2026","Q2026B")],"reports":[[q,s[q]["title"],s[q]["published"],s[q]["through"],s[q]["url"],t[q],s[q]["pages"]] for q in seq],
             "observations":tables["observations"][1],"events":events,"picks":picks,
             "tests":tests,"comparisons":tables["comparisons"][1]}
    data=json.dumps(payload,separators=(",",":"),ensure_ascii=False).replace("<",r"\u003c")
    (out/"series.js").write_bytes(("const ledger = "+data+";\n").encode())
    return tables


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    if sys.argv[1:]==["--build"]:
        generate(DATA)
    else:
        import tempfile
        with tempfile.TemporaryDirectory() as temp:
            files=generate(Path(temp))
            for p in Path(temp).glob("*"):
                if p.suffix==".sqlite":
                    with sqlite3.connect(p) as db, sqlite3.connect("file:"+(DATA/p.name).as_posix()+"?mode=ro",uri=True) as saved:
                        for tab in files:
                            assert list(db.execute(f'SELECT * FROM "{tab}"'))==list(saved.execute(f'SELECT * FROM "{tab}"')),tab
                    saved.close()
                    db.close()
                else:
                    assert p.read_bytes()==(DATA/p.name).read_bytes(), p.name
            print(len(files["observations"][1]),"observations, 44 publications, 301 bridges and 3 review rules verified.")
