"""Recreate the interim capital tables from the editions in sources.csv."""

import argparse
from collections import Counter
import csv
from hashlib import sha256
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parent
FIELDS = "report,page,sector,kind,name,finish,spent,remaining,total,internal,p3,federal,other".split(",")
HEADINGS = {
    "School districts": "Schools",
    "Schools": "Schools",
    "Post-secondary institutions": "Post-secondary",
    "Health facilities": "Health",
    "Transportation": "Transportation",
    "Other taxpayer-supported": "Other taxpayer-supported",
    "Power generation and transmission": "Power",
    "Other self-supported": "Other self-supported",
    "Housing": "Housing",
    "Approved projects with adjusted timelines": "Adjusted timelines",
}
SELF = {"Transportation (self-supported)", "Power", "Other self-supported"}
GRAND = {"Total taxpayer-supported", "Total self-supported", "Total projects over $50 million",
         "Total major capital projects", "Total $50 million projects"}
POWER = {"BC Hydro", "Columbia Basin power projects", "Columbia River power projects"}
DASH = ("– ", "- ")


def spans(page):
    """Use the text baseline to keep labels aligned with the numeric cells."""
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            for s in line["spans"]:
                text = s["text"].strip()
                if text:
                    yield (round(s["bbox"][0], 2), round(s["origin"][1], 2),
                           round(s["bbox"][2], 2), round(s["size"], 1), text, s["flags"])


def parse(page):
    """Recompute the column positions on each page using its own printed headings."""
    words = list(spans(page))
    left, baseline, right, *_ = next(w for w in words if w[4] == "Completion" and w[1] < 146)
    heads = {"Complete", "Borrowing", "Liability", "Gov't", "Contrib'ns"}
    ends = sorted(w[2] for w in words if w[4] in heads and w[1] < 146)
    assert len(ends) == 5, page.number
    targets = [(right + ends[0]) / 2, ends[0], (ends[0] + ends[1]) / 2, *ends[1:]]

    def column(x):
        return min(range(7), key=lambda i: abs(targets[i] - x))

    # The bottommost anticipated total sets the boundary between table and notes.
    stop = 3 + max(y for x, y, r, _, t, _ in words if y > baseline + 3 and x >= right-1
                   and abs(targets[2] - r) < 13 and re.fullmatch(r"[\d,()\-–]+|TBC|n/a|N/A", t))
    lines = []
    for word in sorted(words, key=lambda w: w[1]):
        x, y, r, size, t, flags = word
        if y < baseline + 4 or y > stop:
            continue
        if x < left and (flags & 1 or size < 5.6) and re.fullmatch(r"[\d,. ]+", t):
            continue
        if not lines or y - lines[-1][0][1] > 3.4:
            lines.append([])
        lines[-1].append(word)
    for line in lines:
        name, finish, values = [], "", [""]*7
        for x, y, r, size, t, flags in sorted(line):
            if abs((x+r)/2 - (left+right)/2) < 10 and x >= left-8 and "…" not in t:
                finish += t
            elif x < right-1:
                name.append(t)
                # Some 2019 entries print the completion year in the dot leader.
                suffix = re.search(r"[.…] *(20[0-9]{2})$", t)
                if suffix:
                    finish = suffix[1]
            else:
                values[column(r)] += t
        title = re.sub(r"[.…]{2,}.*|….*", "", " ".join(name)).strip()
        yield clean(title), finish, values


def clean(label):
    # Restore the chemical subscript in SF6. It uses the same font size as the note markers.
    text = " ".join(label.split()).replace("Mica SF gas", "Mica SF6 gas")
    return text.replace("Improvements2", "Improvements").replace(" .", "").rstrip(" .")


def amount(text):
    if text in ("TBD", "TBC"):
        return ""
    if text in ("", "-", "–"):
        return 0
    return int(text.replace(",", ""))


def rows(groups):
    """Expand line wraps, institutional headings and repeated procurement components."""
    sector, parent, prefix = "", "", []
    taxpayer = True
    for n, lines in groups:
        for title, finish, vals in lines:
            if title in HEADINGS:
                sector = HEADINGS[title]
                if not taxpayer and title == "Transportation":
                    sector = "Transportation (self-supported)"
                prefix, parent = [], ""
                continue
            if title.endswith("continued") or "supported" in "".join(vals):
                continue
            if not vals[2]:
                if title:
                    prefix.append(title)
                continue
            group = sector
            if title.startswith("Total"):
                kind = "aggregate" if title in GRAND else "subtotal"
                if kind == "aggregate":
                    group = "Total"
                if title == "Total taxpayer-supported":
                    taxpayer = False
            else:
                kind = "project"
                if sector == "Power":
                    if prefix and prefix[0] in POWER:
                        parent = prefix.pop(0)
                    title = parent + " – " + " ".join([*prefix, title]).lstrip("–- ")
                elif title.startswith(DASH) or (prefix and prefix[-1].startswith(DASH)):
                    while prefix and prefix[-1].startswith(DASH):
                        title = prefix.pop() + " " + title
                    if prefix:
                        parent = " ".join(prefix)
                    title = parent + " – " + title.lstrip("–- ")
                else:
                    title = " ".join([*prefix, title])
            prefix = []
            yield [n, group, kind, clean(title), finish, *map(amount, vals)]


def extract(source, pdf_dir, fetch):
    import pymupdf

    key = source["report"]
    file = pdf_dir / (key + ".pdf")
    if fetch and not file.exists():
        content = subprocess.check_output([
            "curl", "-fsSL", "--max-time", "90", "--retry", "2", source["url"]
        ])
        assert sha256(content).hexdigest() == source["sha256"], key
        file.write_bytes(content)
    assert sha256(file.read_bytes()).hexdigest() == source["sha256"], key
    start, end = map(int, source["pages"].split("-"))
    with pymupdf.open(file) as pdf:
        pages = ((i, parse(pdf[i-1])) for i in range(start, end+1))
        return [[key, *map(str, row)] for row in rows(pages)]


def check(key, records):
    """Retain exceptions in the source. Reject any other differences."""
    projects = [r for r in records if r[3] == "project"]
    assert len({(r[2], r[4]) for r in projects}) == len(projects)
    assert all(r[2] and r[4] and re.fullmatch(r"20\d\d|TBD|TBC", r[5]) for r in projects)
    assert sum(r[3] == "aggregate" for r in records) == 3
    for row in records:
        _, page, sector, kind, name, finish, *values = row
        v = [int(x or 0) for x in values]
        grand = name.startswith(("Total $", "Total projects", "Total major"))
        self_total = name == "Total self-supported"
        tax_total = name == "Total taxpayer-supported"
        cost_gap = 0
        funding_gap = 0
        if key == "Q2016B" and (tax_total or grand):
            cost_gap = 1
        if key == "Q2021B" and (tax_total or grand or name == "Total other"
                                and sector == "Other taxpayer-supported" or "Royal BC Museum" in name):
            cost_gap = 1
        if key.startswith("Q2026") and (self_total or grand or "North Coast transmission line" in name
                                        or name == "Total power generation and transmission"):
            funding_gap = 2000
        assert v[0]+v[1]-v[2] == cost_gap, row
        assert v[2]-sum(v[3:]) == funding_gap, row
        if kind == "project":
            continue
        if kind == "subtotal":
            group = [r for r in projects if r[2] == sector]
        elif grand:
            group = projects
        else:
            group = [r for r in projects if (r[2] in SELF) == self_total]
        residuals = [sum(int(r[i+6] or 0) for r in group) - x for i, x in enumerate(v)]
        expected = [0]*7
        if key in ("Q2016", "Q2016B") and (tax_total or grand):
            expected[1:4] = [int(key == "Q2016"), 1, 1]
        assert group and residuals == expected, (row, residuals)


def main():
    if not __debug__:
        raise RuntimeError("Run without -O to keep all checks active.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf-dir", type=Path, help="Re-extract the PDFs from this folder")
    parser.add_argument("--fetch", action="store_true", help="Download missing pinned originals with curl")
    parser.add_argument("--out", type=Path, help="Write verified re-extracted observations to a new CSV")
    args = parser.parse_args()
    if args.pdf_dir is None and (args.out or args.fetch):
        parser.error("--fetch and --out require --pdf-dir")
    if args.fetch:
        args.pdf_dir.mkdir(parents=True, exist_ok=True)
    with (ROOT/"sources.csv").open(encoding="utf-8", newline="") as file:
        sources = list(csv.DictReader(file))
    with (ROOT/"rows.csv").open(encoding="utf-8", newline="") as file:
        reader = csv.reader(file)
        assert next(reader) == FIELDS
        published = list(reader)
    assert len({s["report"] for s in sources}) == len(sources) == 21
    output = []
    for source in sources:
        key = source["report"]
        data = [r for r in published if r[0] == key]
        if args.pdf_dir:
            fresh = extract(source, args.pdf_dir, args.fetch)
            assert fresh == data, f"Extract differs from saved rows for {key}"
            data = fresh
        check(key, data)
        output.extend(data)
    assert output == published
    assert Counter(r[3] for r in output) == {"project": 2612, "subtotal": 141, "aggregate": 63}
    if args.out:
        with args.out.open("x", encoding="utf-8", newline="") as file:
            csv.writer(file).writerows([FIELDS, *output])
    print("21 interim reports, 2,612 project entries, 141 subtotals and 63 aggregates checked.")


if __name__ == "__main__":
    main()
