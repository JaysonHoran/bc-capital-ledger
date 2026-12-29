"""Reconstruct the major capital project tables from the original B.C. budget PDFs."""
from pathlib import Path
from hashlib import sha256
import csv
import re
import subprocess
import sys
import pymupdf

ROOT = Path(__file__).resolve().parent
PDF = ROOT / "pdf"
# First and last physical PDF pages, date tabled, printed table number.
REPORTS = {
    "B2016": (42, 44, "2016-02-16", "1.17"),
    "B2017": (45, 47, "2017-02-21", "1.18"),
    "U2017": (45, 47, "2017-09-11", "1.19"),
    "B2018": (52, 54, "2018-02-20", "1.21"),
    "B2019": (53, 55, "2019-02-19", "1.23"),
    "B2020": (59, 61, "2020-02-18", "1.11"),
    "B2021": (68, 70, "2021-04-20", "1.8"),
    "B2022": (85, 87, "2022-02-22", "1.8"),
    "B2023": (68, 70, "2023-02-28", "1.8"),
    "B2024": (59, 62, "2024-02-22", "1.8"),
    "B2025": (54, 59, "2025-03-04", "1.8"),
    "B2026": (70, 75, "2026-02-17", "1.8"),
}


def document(report):
    year = int(report[1:])
    slug = "2017_Sept_Update" if report == "U2017" else str(year)
    folder = "bfp" if year < 2019 else "pdf"
    suffix = "Budget%20and%20Fiscal%20Plan" if year == 2021 else "Budget_and_Fiscal_Plan"
    url = f"https://www.bcbudget.gov.bc.ca/{slug}/{folder}/{slug}_{suffix}.pdf"
    path = PDF / f"{slug}.pdf"
    if not path.exists() and "--fetch" in sys.argv:
        PDF.mkdir(exist_ok=True)
        content = subprocess.check_output(["curl", "-fsSL", "--max-time", "90", url])
        assert content.startswith(b"%PDF")
        path.write_bytes(content)
    first, last, date, number = REPORTS[report]
    cutoff = "2017-06-30" if report == "U2017" else f"{year-1}-12-31"
    title = "Budget 2017 September Update" if report == "U2017" else f"Budget {year}"
    info = [report, title, date, cutoff, url, sha256(path.read_bytes()).hexdigest(),
            f"{first}-{last}", f"Table {number}"]
    return info, pymupdf.open(path)


def lines(page):
    """Group horizontal spans on each baseline. Omit superscript footnote markers."""
    spans = [s for block in page.get_text("dict")["blocks"]
             for line in block.get("lines", []) for s in line["spans"]
             if s["text"].strip()]
    baseline = next(s for s in spans if s["text"].strip() == "Completion")
    start = baseline["origin"][1] + 2
    groups = []
    for s in sorted(spans, key=lambda x: x["origin"][1]):
        y = s["origin"][1]
        if y < start or s["size"] < 5.28 or y > 740:
            continue
        if not groups or y - groups[-1][0]["origin"][1] > 3.8:
            groups.append([])
        groups[-1].append(s)
    for g in groups:
        maximum = max(s["size"] for s in g)
        yield sorted([s for s in g if s["size"] > maximum * .74],
                     key=lambda s: s["origin"][0])


HEADINGS = {
    "School districts": "Schools",
    "Schools": "Schools",
    "Post-secondary institutions": "Post-secondary",
    "Health facilities": "Health",
    "Transportation": "Transportation",
    "Other taxpayer-supported": "Other taxpayer-supported",
    "Other self-supported": "Other self-supported",
    "Power generation and transmission": "Power",
    "Housing": "Housing",
    "Approved projects with adjusted timelines": "Adjusted timelines",
}
PARENTS = {
    "BC Hydro", "Columbia River power projects", "British Columbia Lottery Corporation",
    "Insurance Corporation of British Columbia",
}


def split_cells(report, group):
    """Assign figures to columns by their approximate right edges in PDF points."""
    if report in ("B2016", "B2017"):
        cols = [318, 360, 401, 438, 471, 504, 543]
    elif report == "U2017" or report < "B2022":
        cols = [329, 370, 408, 444, 474, 507, 543]
    else:
        cols = [351, 385, 422, 456, 484, 513, 545]
    descriptions, amounts, finish = [], [""] * 7, ""
    for span in group:
        x, _, end, _ = span["bbox"]
        value = span["text"].strip()
        if end >= cols[0] - 14 and x > cols[0] - 40:
            col = min(range(7), key=lambda i: abs(cols[i] - end))
            amounts[col] += value
        elif x > 235 and re.fullmatch(r"20\d\d|TBC|TBD", value):
            finish = value
        else:
            descriptions.append(value)
    desc = re.sub(r"[.…]{2,}.*$", "", " ".join(descriptions))
    return " ".join(desc.replace("…", "").split()), finish, amounts


def normalize(name):
    """Repair PDF artifacts, with the UBC spelling documented in notes.md."""
    name = name.removesuffix(" .").replace("Mica SF gas", "Mica SF6 gas")
    if name.startswith("Red Fish Healing Centre"):
        return name.split(" - ")[0]
    if name.endswith(" - UBCO"):
        return "The University of British Columbia – x̌əl sic snpax̌nwixʷtn - UBCO"
    return name


def extract(report, doc):
    """Preserve the sector, parent heading and page for each printed amount row."""
    start, end, *_ = REPORTS[report]
    sector = parent = buf = ""
    tax = True
    for page in range(start, end + 1):
        for group in lines(doc[page-1]):
            name, year, fields = split_cells(report, group)
            if not year and all(s in ("", "-", "Self-supported", "Taxpayer-supported")
                                for s in fields):
                if name in HEADINGS:
                    sector = HEADINGS[name]
                    if not tax and sector == "Transportation":
                        sector = "Self-supported transportation"
                    parent = buf = ""
                elif name in PARENTS:
                    parent = name
                elif not re.search("continued|on (?:the )?next page|Taxpayer-supported|Self-supported",
                                   name, re.I):
                    buf += name + " "
                continue
            if not all(re.fullmatch(r"(?:[0-9,]+|-|TBD)?", v) for v in fields):
                raise ValueError((report, page, name, fields))
            amounts = [None if v == "TBD" else int(v.replace(",", "")) if v not in ("", "-")
                       else 0 for v in fields]
            kind = "project"
            if name.startswith("Total"):
                kind = "subtotal"
                if name in ["Total taxpayer-supported", "Total self-supported"] or "$50" in name:
                    kind = "aggregate"
                    tax = False
                parent = buf = ""
            else:
                if not year or not sector:
                    raise ValueError((report, page, name, year, sector))
                full = (buf + name).strip()
                if full.startswith(("–", "-")) and parent:
                    full = parent + " – " + full[1:].strip()
                elif buf:
                    parent = buf.strip()
                if sector == "Power" and parent == "BC Hydro" and not full.startswith("BC Hydro"):
                    full = "BC Hydro – " + full
                name = normalize(full)
                buf = ""
            category = "Total" if kind == "aggregate" else sector
            yield [report, page, category, kind, name, year, *amounts]
            if "$50" in name and kind == "aggregate":
                return
    raise ValueError(f"Missing grand total in {report}")


def reconcile(report, rows):
    """Compare all printed controls with their constituents. Keep the two exceptions."""
    self_supported = {"Power", "Other self-supported", "Self-supported transportation"}
    projects = [row for row in rows if row[3] == "project"]
    assert len(projects) == len({row[4] for row in projects})
    museum = {
        "Royal BC Museum – Collections and Research Building",
        "Total other", "Total taxpayer-supported", "Total $50 million projects",
    }
    for row in rows:
        sector, kind, name = row[2:5]
        spent, remaining, total, *financing = row[6:]
        gap = 1 if report == "B2022" and name in museum else 0
        assert spent + remaining - total == gap, row
        assert sum(value for value in financing if value is not None) == total, row
        if kind == "project":
            continue
        if kind == "subtotal":
            members = [p for p in projects if p[2] == sector]
        elif "$50" in name:
            members = projects
        else:
            own = name == "Total self-supported"
            members = [p for p in projects if (p[2] in self_supported) == own]
        differences = [sum(p[i] or 0 for p in members) - row[i] for i in range(6, 13)]
        expected = [0] * 7
        if report == "B2017" and kind == "aggregate" and name != "Total self-supported":
            expected = [0, 1, 1, 1, 0, 0, 0]
        assert differences == expected, (report, name, differences)
    return len(projects)


def compare(filename, entries):
    """Check each source digest and field without writing over the reference data."""
    with (ROOT / filename).open(encoding="utf-8", newline="") as stream:
        saved = list(csv.reader(stream))[1:]
    for i, (expected, row) in enumerate(zip(saved, entries, strict=True), 2):
        values = [str(x) if x is not None else "" for x in row]
        if values != expected:
            raise ValueError((filename, i, expected, values))


def main():
    if not __debug__:
        raise RuntimeError("Run without Python optimization")
    sources, records = [], []
    projects = 0
    for key in REPORTS:
        source, doc = document(key)
        sources.append(source)
        with doc:
            rows = list(extract(key, doc))
        projects += reconcile(key, rows)
        records.extend(rows)
    compare("sources.csv", sources)
    compare("rows.csv", records)
    print(f"{len(sources)} PDFs, {projects:,} project observations and "
          f"{len(records)-projects} printed controls verified.")


if __name__ == "__main__":
    main()
