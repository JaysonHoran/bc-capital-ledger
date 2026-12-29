"""Reproduce the published results offline from the source tables. Python 3.11+."""
from pathlib import Path
import sqlite3
import subprocess
import sys

root = Path(__file__).resolve().parent
if not __debug__ or sys.version_info < (3,11):
    raise SystemExit("Use Python 3.11 or later without -O")
for script in ("ledger.py","audit.py","decisions.py","sensitivity/run.py","forecast/tests.py","spending/verify.py","inventory/verify.py"):
    subprocess.run([sys.executable, "-B", str(root/script)], cwd=root, check=True)

with sqlite3.connect((root/"data/ledger.sqlite").as_uri()+"?mode=ro",uri=True) as db:
    assert db.execute("pragma integrity_check").fetchone()==("ok",)
    queries=(root/"examples.sql").read_text("utf8").strip().split(";")
    q=[list(db.execute(sql)) for sql in queries if sql.strip()]
    assert len(q)==7
    assert q[0]==[(18833,-1885,16948)] and sum(row[2] for row in q[1])==12289
    assert q[2]==[("B2024",2456,751,897,100,4204),("Q2024",3207,0,897,100,4204),
                  ("Q2024B",3594,0,897,100,4591)]
    assert [r[2:5] for r in q[3]]==[(1184,65,1249),(1782,77,1859)]
    assert not q[4] and q[5][0]==("Remaining",41,31,60.92,15.06)
    assert len(q[6])==11 and all(r[3]<0 for r in q[6]) and q[6][-1][1:4]==(20202,15675,-4527)
    assert db.execute("select count(*),sum(movement),sum(abs(movement)>=100) from revisions").fetchone()==(387,21538,28)
    # Separate consecutive runs before comparing endpoints. A temporary absence breaks a run.
    for end,expected in [("B2026",16948),("Q2026",21490),("Q2026B",21538)]:
        result=db.execute("""
        WITH seq AS (SELECT report, row_number() OVER(ORDER BY through) AS i
                     FROM reports WHERE through<=(SELECT through FROM reports WHERE report=?)),
        blocks AS (SELECT project,i,total,i-row_number() OVER(PARTITION BY project ORDER BY i) AS run
                   FROM seq JOIN observations USING(report)),
        ends AS (SELECT project,run,min(i) AS start,max(i) AS finish FROM blocks GROUP BY project,run)
        SELECT count(*),sum(b.total-a.total) FROM ends e
        JOIN blocks a ON a.project=e.project AND a.i=e.start
        JOIN blocks b ON b.project=e.project AND b.i=e.finish
        """,(end,)).fetchone()
        assert result[1]==expected
        print(end, result[0], "continuous runs, net",result[1])
db.close()
print("Ledger, project matches, spending tables, seven SQL queries and independent checks passed.")
