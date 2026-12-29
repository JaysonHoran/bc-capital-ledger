"""Independent arithmetic and transcription checks for B.C. Capital Ledger 1.0.

Run python -B audit.py with Python 3.11+. Add --write to replace exceptions.csv.
All money is nominal CAD millions. Differences are reported minus recalculated.
This checks the archived CSV extracts, not the PDF extraction or editorial
judgments behind project matches. The one narrative amount is a manual reading.
"""
import argparse
import csv
import hashlib
import io
import re
from collections import Counter, defaultdict
from itertools import pairwise
from pathlib import Path


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--write", action="store_true")
parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent,
                    help="ledger folder containing source/ and data/")
args = parser.parse_args()
if not __debug__:
    raise ValueError("Run without -O so all checks execute.")
root = args.root
amounts = "spent remaining total internal p3 federal other".split()


def read(file):
    with (root / file).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def indexed(rows, *keys):
    out = {}
    for row in rows:
        k = tuple(row[c] for c in keys)
        assert k not in out, ("duplicate", k)
        out[k] = row
    return out


def verify(row, **values):
    for key, expected in values.items():
        assert row[key] == str(expected), (key, row, expected)


def section(row):
    if row["sector"] == "Power" or "self-supported" in row["sector"].lower():
        return "Total self-supported"
    return "Total taxpayer-supported"


# Identify printed controls by label, independently of row order.
sources = []
projects = defaultdict(list)
controls = defaultdict(list)
for group in ("annual", "interim", "yearend"):
    sources.extend(read(f"source/{group}/sources.csv"))
    for row in read(f"source/{group}/rows.csv"):
        assert row["kind"] in {"project", "subtotal", "aggregate"}
        dest = projects if row["kind"] == "project" else controls
        dest[row["report"]].append(row)

reports = indexed(read("data/reports.csv"), "report")
dates = sorted(sources, key=lambda r: r["through"])
seq = [r["report"] for r in dates]
assert len(seq) == len(set(seq)) == len(reports) == len({r["through"] for r in dates}) == 44
assert Counter(q[0] for q in seq) == {"B": 11, "Q": 21, "U": 1, "Y": 11}
assert set(seq) == projects.keys() == controls.keys()
for r in dates:
    verify(reports[r["report"],], **r)

matches = indexed(read("data/matches.csv"), "report", "page", "name")
observations = indexed(read("data/observations.csv"), "report", "page", "raw")
assert len(matches) == len(observations) == 5242
history = defaultdict(dict)
labels = {}
totals = {}
issues = []
counters = Counter()


def url(q, page):
    return reports[q,]["url"] + "#page=" + str(page)


def issue(r, test, field, printed, calc, explanation, second_url=""):
    q = r["report"]
    issues.append([q, r["page"], r["kind"], r["name"], test, field, printed, calc,
                   printed - calc, explanation, url(q, r["page"]), second_url])
    counters[test] += 1


for q in seq:
    for r in projects[q]:
        k = q, r["page"], r["name"]
        label = matches.pop(k)["project"]
        code = "bc-" + hashlib.sha256(label.encode()).hexdigest()[:10]
        assert labels.setdefault(code, label) == label and code not in history[q]
        sector = r["sector"].replace("Self-supported transportation", "Transportation (self-supported)")
        verify(observations.pop(k), label=label, project=code, sector=sector,
               finish=r["finish"], **{c: r[c] for c in amounts})
        history[q][code] = r

    for r in projects[q] + controls[q]:
        total = int(r["total"])
        spent = int(r["spent"]) + int(r["remaining"])
        if spent != total:
            assert spent - total == 1 and q in {"Q2016B", "Q2021B", "B2022"}
            note = ("The taxpayer-supported and overall totals differ internally by $1m."
                    if q == "Q2016B" else
                    "The museum building shows $19m incurred and $206m remaining against $224m. "
                    "This difference carries through the subtotals.")
            issue(r, "cost identity", "total", total, spent, note)
        missing = [c for c in amounts[3:] if not r[c]]
        disclosed = sum(int(r[c]) for c in amounts[3:] if r[c])
        if missing:
            counters["blank cells"] += len(missing)
            assert r["kind"] == "project"
            assert (total - disclosed == 2000 if "North Coast" in r["name"] else total == disclosed)
            note = ("The province has yet to allocate phase one between internal and federal financing."
                    if total != disclosed else
                    "The reported sources cover the full total. The outstanding share remains unconfirmed.")
            issue(r, "unconfirmed financing", " ".join(missing), total, disclosed, note)
        elif total != disclosed:
            assert r["kind"] != "project" and q in {"Q2026", "Q2026B"} and total - disclosed == 2000
            issue(r, "financing identity", "total", total, disclosed,
                  "North Coast phase one accounts for the $2,000m unallocated between internal and federal sources.")

    for r in controls[q]:
        if r["kind"] == "subtotal":
            members = [x for x in projects[q] if x["sector"] == r["sector"]]
        elif r["name"] in {"Total taxpayer-supported", "Total self-supported"}:
            members = [x for x in projects[q] if section(x) == r["name"]]
        else:
            assert q not in totals
            totals[q] = {c: int(r[c]) for c in amounts}
            verify(reports[q,], total=r["total"])
            members = projects[q]
        assert members
        for c in amounts:
            # Compare published columns with sums of disclosed figures only.
            calc = sum(int(x[c]) for x in members if x[c])
            published = int(r[c])
            if published != calc:
                assert q in {"Q2016", "Q2016B", "B2017", "Y2017"} and calc - published == 1
                issue(r, "column sum", c, published, calc,
                      "The taxpayer-supported entries sum to $1m more than printed. "
                      "The same gap appears in the overall total. Rounding is possible but unconfirmed.")
assert not observations and not matches and len(labels) == 328
assert len(totals) == 44 and sum(map(len, controls.values())) == 432
print("44 source records, 5,242 project records, 328 identities and 432 control rows checked.")
print("10,484 project identity tests, 864 control identity tests and 3,024 column reconciliations.")
print("Arithmetic and disclosure exceptions:", dict(counters))


# Rebuild bridges by classifying each identity in the union of the two reports.
def reconcile(a, b, field):
    lines = Counter()
    deltas = {}
    for code in sorted(history[a].keys() | history[b].keys()):
        x, y = [history[q].get(code, {}).get(field, "") for q in (a, b)]
        if x and y:
            d = int(y) - int(x)
            deltas[code] = d
            lines["increases" if d > 0 else "decreases"] += d
        elif x:
            lines["removed"] -= int(x)
        elif y:
            lines["added"] += int(y)
    lines["matches"] = len(deltas)
    lines["revisions"] = sum(deltas.values())
    for key in ("added", "removed", "increases", "decreases"):
        lines.setdefault(key, 0)
    for key, q in (("opening", a), ("closing", b)):
        lines[key] = totals[q][field]
    lines["residual"] = (lines["closing"] - lines["opening"] - lines["revisions"]
                         - lines["added"] - lines["removed"])
    return lines, deltas


bridges = indexed(read("data/bridges.csv"), "earlier", "later", "measure")
assert len(bridges) == 301
for a, b in pairwise(seq):
    for c in amounts:
        values, _ = reconcile(a, b, c)
        verify(bridges.pop((a, b, c)), **values)
assert not bridges
paths = [
    ("Endpoints", ["B2016", "B2026"], 8361),
    ("Budgets", [q for q in seq if q.startswith("B")], 17039),
    ("Through Budget 2026", seq[:41], 16948),
    ("Through 2026 Q1", seq[:43], 21490),
    ("Through Fall 2026", seq, 21538),
]
comparisons = indexed(read("data/comparisons.csv"), "method")
for name, path, net in paths:
    combined = Counter()
    by_project = Counter()
    for a, b in pairwise(path):
        step, changes = reconcile(a, b, "total")
        combined.update(step)
        by_project.update(changes)
    del combined["matches"]
    combined["opening"] = totals[path[0]]["total"]
    combined["closing"] = totals[path[-1]]["total"]
    verify(comparisons.pop((name,)), reports=len(path), **combined)
    assert combined["revisions"] == sum(by_project.values()) == net
    if name == "Endpoints":
        assert dict(by_project) == {
            "bc-4f98c47fd1": 7225, "bc-b66b2eed24": 726, "bc-1e2ef3420b": 364,
            "bc-75308eab76": 30, "bc-3a1aeb3573": 16, "bc-c8a4f6c7a2": 0,
        }
    if len(path) >= 41:
        largest = by_project.most_common(5)
        expected = [7225, 1986, 1221, 1098, 759] if len(path) == 41 else [7225, 4344, 1986, 1221, 1098]
        assert [v for _, v in largest] == expected
        print(name, "net", net, "five largest project contributions", sum(expected),
              f"({100 * sum(expected) / net:.2f}%)")
assert not comparisons
assert totals["B2026"]["total"] == 84725 and totals["B2016"]["total"] == 26854
assert 84725 - 26854 == 57871 and totals["Q2026"]["total"] == 91613
assert totals["Q2026B"]["total"] == 89283
tunnel = "bc-4ccd7c8dc2"
verify(history["Y2026"][tunnel], total=4148, finish=2030)
verify(history["Q2026"][tunnel], total=8492, finish=2031, federal="")
assert 8492 - 4148 == 4344
print("301 measure bridges, five paths and all six endpoint matches checked.")

# The Budget 2026 note on PDF page 68 gives 1,148. Check the previous table
# and recompute the financing change using both readings of the prior amount.
hospital = "bc-f5791d8c83"
prior = history["Q2025B"][hospital]
later = history["B2026"][hospital]
verify(prior, internal=1184, other=65, total=1249, page=28)
verify(later, internal=1782, other=77, total=1859, page=72)
other = int(later["other"]) - int(prior["other"])
increase = int(later["internal"]) - int(prior["internal"])
note = 1148
assert increase == 598 and other == 12 and increase + other == 610
assert int(later["total"]) - int(prior["total"]) == 610
assert int(later["internal"]) - note + other == 646
issue(dict(later, kind="narrative", page=68), "prior amount", "internal", note, int(prior["internal"]),
      "The Budget 2026 note implies $646m of additional financing. The prior quarterly table "
      "implies $610m, matching the cost revision.", url("Q2025B", 28))

assert counters == {"blank cells": 26, "unconfirmed financing": 20, "cost identity": 10,
                    "financing identity": 6, "column sum": 22, "prior amount": 1}


# Replay the historical rankings. Only exact names known at the ranking date
# count toward the recent-change score. Evaluate outcomes on ledger identities.
tests = indexed(read("data/backtest.csv"), "earlier", "later", "rule")
watch = indexed(read("data/watchlist.csv"), "report", "rule", "position")
assert len(tests) == 126 and len(watch) == 15
results = []
for previous, q in pairwise(seq):
    old = {r["name"]: int(r["total"]) for r in projects[previous]}
    scores = defaultdict(dict)
    for k, r in history[q].items():
        value = int(r["total"])
        scores["Remaining"][k] = int(r["remaining"])
        scores["Largest"][k] = value
        scores["Last change"][k] = abs(value - old.get(r["name"], value))
    for rule, points in scores.items():
        picks = sorted(points, key=lambda k: (-points[k], history[q][k]["name"]))[:5]
        if q == seq[-1]:
            for i, code in enumerate(picks, 1):
                row = history[q][code]
                verify(watch.pop((q, rule, str(i))), project=code, score=points[code],
                       total=row["total"], remaining=row["remaining"],
                       finish=row["finish"], raw=row["name"])
            continue
        following = seq[seq.index(q) + 1]
        movement = captured = delays = flagged = comparable = 0
        for k, r in history[q].items():
            if k not in history[following]:
                continue
            comparable += 1
            s = history[following][k]
            difference = abs(int(s["total"]) - int(r["total"]))
            delay = int(all(re.fullmatch("20[0-9]{2}", x["finish"]) for x in (r, s))
                        and s["finish"] > r["finish"])
            movement += difference
            delays += delay
            if k in picks:
                captured += difference
                flagged += delay
        verify(tests.pop((q, following, rule)), comparable=comparable,
               unmatched=len(set(picks) - history[following].keys()), movement=movement,
               captured=captured, delays=delays, flagged=flagged)
        if rule == "Remaining":
            results.append((movement, captured))
assert not tests and not watch
assert len(results) == 42 and tuple(map(sum, zip(*results))) == (25197, 15351)
assert sum(bool(m) for m, _ in results) == 41
assert sum(m > 0 and c == 0 for m, c in results) == 31
print("126 historical results and 15 watchlist positions checked.")

# Retain exceptions at every level where they appear. The same dollar can
# affect more than one control. Do not add differences down this file.
output = io.StringIO(newline="")
writer = csv.writer(output, lineterminator="\n")
writer.writerow("report page kind name check field reported recalculated difference explanation url related_url".split())
writer.writerows(sorted(issues, key=lambda r: (seq.index(r[0]), int(r[1]), r[2], r[3], r[5])))
file = Path(__file__).resolve().with_name("exceptions.csv")
if args.write:
    file.write_bytes(output.getvalue().encode("utf-8"))
assert file.read_text(encoding="utf-8") == output.getvalue(), "Review the exceptions register."
print(f"{len(issues)} exceptions verified, including repeated effects and the Royal Columbian note.")
