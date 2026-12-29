"""Independent replay of all 42 historical comparisons and the final selections."""
import argparse
from collections import defaultdict
from pathlib import Path
from score import DATA, BASE, RULES, read, amount, index, frozen, compare


def rank(previous, now):
    # Selection uses the contemporaneous labels in the two tables, never a later row.
    totals = {r["raw"]:amount(r["total"]) for r in previous.values()}
    ranked = {k:[] for k in RULES}
    for key, r in now.items():
        rem, total = amount(r["remaining"]), amount(r["total"])
        if rem is None or total is None:
            continue
        old = totals.get(r["raw"])
        values = (rem, total, abs(total-old) if old is not None else 0)
        for rule, value in zip(RULES, values):
            ranked[rule].append((-value, r["raw"], r["label"], key))
    return {k:[item[-1] for item in sorted(v)[:5]] for k,v in ranked.items()}


def replay(data):
    base, picks, _ = frozen(data)
    groups = defaultdict(list)
    for row in read(data / "observations.csv"):
        groups[row["report"]].append(row)
    history = {k:index(v) for k,v in groups.items()}
    seq = [s["report"] for s in sorted(read(data/"reports.csv"), key=lambda r:r["through"])]
    assert seq[-1] == BASE and picks == rank(history[seq[-2]], base)
    expected = read(data / "backtest.csv")
    computed = []
    for prev, left, right in zip(seq, seq[1:], seq[2:]):
        now = history[left]
        result = compare(now, history[right], rank(history[prev], now))["rules"]
        for rule in RULES:
            record = dict(earlier=left, later=right, rule=rule)
            for k in ("comparable", "unmatched", "movement", "captured", "delays", "flagged"):
                record[k] = str(result[rule][k])
            computed.append(record)
    assert computed == expected and len(expected) == 126
    print("All 42 historical transitions, 126 scores and 15 fixed selections agree.")
    totals = {}
    for rule in RULES:
        rows = [r for r in expected if r["rule"] == rule]
        counts = [sum(int(r[k]) for r in rows) for k in
                  ("movement", "captured", "delays", "flagged", "unmatched")]
        positive = [int(x["captured"])/int(x["movement"]) for x in rows if int(x["movement"])]
        totals[rule] = [int(x["captured"]) for x in rows]
        print(rule, counts, f"pooled {counts[1]/counts[0]:.2%}",
              f"mean of {len(positive)} nonzero intervals {sum(positive)/len(positive):.2%}")
    pairs = list(zip(totals["Remaining"], totals["Largest"]))
    print("Remaining vs Largest. Wins, ties, losses:",
          sum(a>b for a,b in pairs), sum(a==b for a,b in pairs), sum(a<b for a,b in pairs))


def boundaries():
    def row(n, value, yr="2028"):
        return dict(report="Test", project=str(n), raw=f"Example {n}", total=str(value), finish=yr, page="1")
    a = index([row(i, 100) for i in range(6)])
    b = index([row(1, 90, "2029"), row(2, 110, "2027"), row(3, "TBD"),
               row(4, 100, "TBC"), row(5, 120), row(6, 800)])
    selected = {"Example":list("01234")}
    d = compare(a,b,selected)
    x = d["rules"]["Example"]
    assert x["captured"] == 20 and x["movement"] == 40 and x["coverage"] == .5
    assert x["year_pairs"] == 3 and x["flagged"] == 1 and x["delay_coverage"] == 1
    assert x["unmatched"] == 2 and len(d["rows"]) == 7
    assert d["rows"][3]["revision"] is None and d["rows"][4]["delay"] is None
    same = compare(a,a,selected)["rules"]["Example"]
    assert same["coverage"] is None and same["delay_coverage"] is None
    for bad in ([row(0, 1), row(0, 2)], [row(1, "-")], []):
        try:
            index(bad)
        except ValueError:
            continue
        raise AssertionError("Bad input accepted")
    print("Missing values, exits, additions, offsets, year changes, undefined ratios and duplicates verified.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without Python optimization")
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=DATA)
    replay(parser.parse_args().data)
    boundaries()
