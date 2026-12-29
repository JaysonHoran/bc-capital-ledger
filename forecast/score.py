"""Score the fixed Fall 2026 review lists against one later B.C. project table."""
import argparse
import csv
import hashlib
import json
import re
from datetime import date
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
BASE = "Q2026B"
WATCHLIST_SHA256 = "666a312dbd83c67d57ba897302bdcdf518d36ae102ee03c216876f13562c60cd"
RULES = ("Remaining", "Largest", "Last change")
FIELDS = {"report", "project", "raw", "total", "finish", "page"}


def read(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def amount(s):
    if s.strip().upper() in {"", "TBD", "TBC", "N/A"}:
        return None
    if not re.fullmatch(r"\d+", s):
        raise ValueError(f"Expected nonnegative whole millions or an empty field, got {s!r}")
    return int(s)


def year(s):
    return int(s) if re.fullmatch(r"20\d\d", s) else None


def index(rows):
    if not rows:
        raise ValueError("An empty table cannot be scored")
    by_id = {}
    for row in rows:
        if not FIELDS.issubset(row) or any(row[k] is None for k in FIELDS):
            raise ValueError(f"Required columns: {sorted(FIELDS)}")
        key = row["project"]
        if not key.strip() or not row["raw"].strip() or key in by_id:
            raise ValueError(f"Duplicate project ID or missing ID or label: {key!r}")
        if not row["page"].isdigit() or int(row["page"]) <= 0:
            raise ValueError(f"Missing physical page for {key}")
        amount(row["total"])
        by_id[key] = row
    if len({r["report"] for r in rows}) != 1 or not rows[0]["report"].strip():
        raise ValueError("Supply a single named report")
    return by_id


def frozen(data):
    observations = read(data / "observations.csv")
    base = index([r for r in observations if r["report"] == BASE])
    # Ignore only a UTF-8 BOM and platform-specific line endings.
    normalized = (data / "watchlist.csv").read_text(encoding="utf-8-sig").encode()
    if hashlib.sha256(normalized).hexdigest() != WATCHLIST_SHA256:
        raise ValueError("Use the original Fall 2026 watchlist")
    choices = read(data / "watchlist.csv")
    result = {}
    for rule in RULES:
        rows = [r for r in choices if r["rule"] == rule]
        if [r["position"] for r in rows] != list("12345"):
            raise ValueError(f"Incomplete list for {rule}")
        result[rule] = [r["project"] for r in rows]
        for r in rows:
            obs = base[r["project"]]
            if any(r[k] != obs[k] for k in ("report", "total", "raw", "finish", "remaining")):
                raise ValueError(f"Baseline differs for {r['project']}")
    if len(choices) != 15:
        raise ValueError("Expected 15 selections")
    return base, result, {r["report"] for r in observations}


def compare(before, after, selections):
    """Classify all rows first, then apply the original lists without substitutions."""
    details = []
    for key in sorted(before.keys() | after.keys()):
        a, b = before.get(key, {}), after.get(key, {})
        start, end = amount(a.get("total", "")), amount(b.get("total", ""))
        first, last = year(a.get("finish", "")), year(b.get("finish", ""))
        if not a:
            status = "later only"
        elif not b:
            status = "baseline only"
        elif start is None or end is None:
            status = "missing total"
        else:
            status = "comparable"
        ok = status == "comparable"
        details.append(dict(
            project=key, status=status, selected=[k for k,v in selections.items() if key in v],
            earlier=a.get("raw"), later=b.get("raw"), page_before=a.get("page"), page_after=b.get("page"),
            total_before=start, total_after=end, revision=end-start if ok else None,
            finish_before=a.get("finish"), finish_after=b.get("finish"),
            delay=last > first if ok and None not in (first, last) else None,
        ))
    matched = [x for x in details if x["revision"] is not None]
    movement = sum(abs(x["revision"]) for x in matched)
    delays = sum(x["delay"] is True for x in matched)
    results = {}
    for rule, picks in selections.items():
        if len(set(picks)) != 5 or len(picks) != 5 or not set(picks) <= before.keys():
            raise ValueError(f"Invalid selections for {rule}")
        scored = [x for x in matched if x["project"] in picks]
        captured = sum(abs(x["revision"]) for x in scored)
        flagged = sum(x["delay"] is True for x in scored)
        results[rule] = dict(
            comparable=len(matched), unmatched=5-len(scored), movement=movement,
            captured=captured, coverage=captured/movement if movement else None,
            year_pairs=sum(x["delay"] is not None for x in matched),
            selected_year_pairs=sum(x["delay"] is not None for x in scored),
            delays=delays, flagged=flagged, delay_coverage=flagged/delays if delays else None,
        )
    return {"rules":results, "rows":details}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("later", type=Path, help="All project rows from the first eligible report")
    parser.add_argument("--through", type=date.fromisoformat, required=True)
    parser.add_argument("--published", type=date.fromisoformat, required=True)
    parser.add_argument("--url", required=True, help="HTTPS source PDF")
    parser.add_argument("--count", type=int, required=True, help="Independently counted project rows")
    parser.add_argument("--data", type=Path, default=DATA)
    args = parser.parse_args()
    base, choices, past = frozen(args.data)
    later = index(read(args.later))
    report = next(iter(later.values()))["report"]
    if report in past or args.through <= date(2026, 9, 30) or args.published <= date(2026, 12, 16):
        parser.error("Use the next eligible release after the Fall 2026 report")
    if args.through > args.published or not args.url.startswith("https://") or args.count != len(later):
        parser.error("Check publication date, PDF URL and independent row count")
    out = compare(base, later, choices)
    out.update(baseline=BASE, later=report, published=args.published.isoformat(),
               through=args.through.isoformat(), url=args.url, count=args.count,
               input_sha256=hashlib.sha256(args.later.read_bytes()).hexdigest(),
               selections_normalized_sha256=WATCHLIST_SHA256)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
