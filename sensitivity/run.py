"""Exact sensitivity to four documented changes of reporting unit. Python 3.11+."""
import csv
import io
import itertools
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
DATA = ROOT.parent / "data"
if len(sys.argv) > 1 and sys.argv[1] != "--write":
    DATA = Path(sys.argv[1])
if not __debug__:
    raise ValueError("Run without -O")


def read(file):
    with (DATA / file).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def emit(file, rows):
    buf = io.StringIO(newline="")
    csv.writer(buf, lineterminator="\n").writerows(rows)
    path = ROOT / file
    content = buf.getvalue().encode()
    if "--write" in sys.argv:
        path.write_bytes(content)
    else:
        assert path.read_bytes() == content, file


reports = {r["report"]: r for r in read("reports.csv")}
seq = sorted(reports, key=lambda q: reports[q]["through"])
obs = {q: {} for q in seq}
for r in read("observations.csv"):
    q, k = r["report"], r["project"]
    assert k not in obs[q]
    obs[q][k] = r
assert len(seq) == 44 and seq[40] == "B2026" and seq[-1] == "Q2026B"

# Identify boundary rows by source names, independent of later display-name edits.
cases = [
    ("P", "Y2016", "Q2016", "Penticton Regional Hospital", 325, [80, 232], "Q2016", 17),
    ("A", "Y2018", "Q2018", "Abbotsford courthouse", 157, [18, 134], "Q2018", 18),
    ("R", "Q2018B", "B2019", "Royal Inland Hospital Patient Care Tower", 417, [129, 288], "B2019", 56),
    ("H", "B2024", "Y2024", "Mount Lehman Road to Highway 11", 100, [2651], "Q2024", 22),
]
def source(q, page):
    return reports[q]["url"] + "#page=" + str(page)


links = [["choice","side","report","id","raw","total","table","note"]]
moves = []
owners = {}
for tag, a, b, text, old, new, note, page in cases:
    assert seq.index(a) + 1 == seq.index(b)
    for side, q, amounts in [("before", a, [old]), ("after", b, new)]:
        group = [r for r in obs[q].values() if text.lower() in r["raw"].lower()]
        assert sorted(int(r["total"]) for r in group) == sorted(amounts), (q, group)
        for row in group:
            k = row["project"]
            assert k not in owners
            owners[k] = tag
            assert k not in obs[b if side == "before" else a]
            links.append([tag, side, q, k, row["raw"], row["total"],
                          source(q, row["page"]), source(note, page)])
    moves.append((tag, seq.index(b), sum(new)-old))

# Each link joins two disjoint sets. Check that every post-split pair is intact
# in every report containing either component and never overlaps its parent.
for tag, a, b, *_ in cases:
    for i, q in enumerate(seq):
        present = [k for k in obs[q] if owners.get(k) == tag]
        if present:
            assert all(obs[q][k]["total"] for k in present)
            assert len(present) == (1 if i < seq.index(b) or tag == "H" else 2)
            assert all((k in obs[a]) == (i < seq.index(b)) for k in present)

def run(mask):
    last = {}
    sums = [0, 0, 0]
    start = None
    for q in seq:
        current = {}
        for k, row in obs[q].items():
            if not row["total"]:
                continue
            label = owners[k] if k in owners and owners[k] in mask else k
            current[label] = current.get(label, 0) + int(row["total"])
        total = sum(current.values())
        if start is None:
            start = total
        else:
            sums[0] += sum(current[k]-last[k] for k in current.keys() & last.keys())
            sums[1] += sum(current[k] for k in current.keys()-last.keys())
            sums[2] -= sum(last[k] for k in last.keys()-current.keys())
        residual = int(reports[q]["total"]) - int(reports[seq[0]]["total"]) - (total-start)
        assert sum(sums) == total-start
        yield (*sums, residual)
        last = current


all_maps = {}
for flags in itertools.product([False, True], repeat=4):
    code = "".join(tag if flag else "-" for (tag, *_), flag in zip(cases, flags))
    all_maps[code] = list(run(code))

def bounds(i):
    base = all_maps["----"][i][0]
    changes = [(tag,d) for tag,j,d in moves if j <= i]
    counts = {}
    for code, path in all_maps.items():
        total = path[i][0]
        assert total == base + sum(d for tag,d in changes if tag in code)
        counts[total] = counts.get(total,0)+1
    low = base + sum(min(d,0) for _,d in changes)
    high = base + sum(max(d,0) for _,d in changes)
    assert (low,high) == (min(counts),max(counts))
    assert all_maps["PAR-"][i][0] == low and all_maps["--RH"][i][0] == high
    return [seq[i],i+1,base,low,high,high-low,len(counts),"PAR-","--RH"]


ranges = [["end","reports","ledger","min","max","width","distinct","min_map","max_map"]]
maps = [["end","map","net_revisions","added","removed_signed","residual"]]
for i in range(1,len(seq)):
    row = bounds(i)
    ranges.append(row)
    for code,path in all_maps.items():
        maps.append([seq[i],code,*path[i]])
    if seq[i] in {"B2026","Q2026B"}:
        print(row)
emit("ranges.csv",ranges)
emit("maps.csv",maps)
emit("links.csv",links)

# Keep the two lines in the published methods note in sync with the CSVs.
paper = ROOT / "README.md"
before = paper.read_text(encoding="utf-8")
updated = before.splitlines()
for title, key in [("Budget 2026", "B2026"), ("Fall 2026", "Q2026B")]:
    row = next(row for row in ranges if row[0] == key)
    i, = [i for i, line in enumerate(updated) if line.startswith(f"| {title} |")]
    values = [row[1], row[2], row[3], row[4], row[6]]
    updated[i] = f"| {title} | " + " | ".join(f"{v:,}" for v in values) + " |"
after = "\n".join(updated) + "\n"
if "--write" in sys.argv:
    paper.write_bytes(after.encode("utf-8"))
else:
    assert before == after, "README.md"
