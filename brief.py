"""Build Brief.pdf from the ledger CSVs with Python 3.10+ and ReportLab.
Run python brief.py [path/to/data] [--fonts path/to/fonts] [--output Brief.pdf].
Uses Georgia and Segoe UI from the local Windows installation. No network I/O.
"""
import argparse
import csv
import os
from datetime import datetime, timezone
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import letter
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

HERE = Path(__file__).resolve().parent
SITE = "https://jaysonhoran.github.io/bc-capital-ledger/"
AUTHOR = "Jayson M.S. Horan"
TITLE = "Why B.C.’s project total fell by $2.33 billion"
ap = argparse.ArgumentParser(description=__doc__)
default_data = next((p for p in (HERE / "data", HERE.parent / "data", HERE.parent / "capital/data")
                     if (p / "observations.csv").is_file()), Path("data"))
ap.add_argument("data", nargs="?", default=default_data, type=Path)
ap.add_argument("--fonts", default=Path(os.getenv("WINDIR", "C:/Windows")) / "Fonts", type=Path)
ap.add_argument("--output", default=HERE / "Brief.pdf", type=Path)
args = ap.parse_args()
if not __debug__:
    raise RuntimeError("Use Python without -O to retain the accounting checks")


def read(name):
    with (args.data / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


Q, F = "Q2026", "Q2026B"
reports = {r["report"]: r for r in read("reports")}
assert [(reports[q]["published"], reports[q]["through"]) for q in (Q, F)] == [
    ("2026-09-14", "2026-06-30"), ("2026-12-16", "2026-09-30")]
obs = read("observations")
a, b = [{r["project"]: r for r in obs if r["report"] == q} for q in (Q, F)]
assert len(a) == 211 and len(b) == 203
kept, gone, new = a.keys() & b.keys(), a.keys() - b.keys(), b.keys() - a.keys()
assert len(kept) == 202 and new == {"bc-68ca044f7d"}

# The province lists these seven completed entries separately from the two
# removals following government decisions. Fall 2026 Update, PDF p. 15.
done = {"bc-c8a4f6c7a2", "bc-9d54a97ef7", "bc-9bccaa2403", "bc-e523fe9e57",
        "bc-1edc046fe3", "bc-3754c5f22a", "bc-e622ee7dd9"}
burnaby, bertram = "bc-d07cc4815c", "bc-b894f00006"
other = {burnaby, bertram}
assert gone == done | other
measures = ("spent", "remaining", "total")


def amount(table, ids, sign=1):
    values = tuple(sign * sum(int(table[i][k]) for i in ids) for k in measures)
    assert sum(values[:2]) == values[2]
    return values


def add(*parts):
    return tuple(map(sum, zip(*parts)))


start, end = amount(a, a), amount(b, b)
revisions = add(amount(a, kept, -1), amount(b, kept))
completed, decisions, addition = amount(a, done, -1), amount(a, other, -1), amount(b, new)
change = add(revisions, completed, decisions, addition)
assert add(start, change) == end
assert start == (46767, 44846, 91613) and end == (48412, 40871, 89283)
assert revisions == (2353, -2305, 48) and change == (1645, -3975, -2330)
assert completed == (-653, 0, -653) and decisions == (-55, -1880, -1935)
assert add(completed, decisions) == (-708, -1880, -2588)
assert amount(a, [burnaby]) == (51, 1764, 1815) and amount(a, [bertram]) == (4, 116, 120)
assert [a[burnaby]["page"], a[bertram]["page"], b[next(iter(new))]["page"]] == ["38", "37", "28"]
assert addition == (0, 210, 210) and revisions[2] - 1815 + 210 == -1557
bridge = {r["measure"]: r for r in read("bridges") if r["earlier"] == Q and r["later"] == F}
for j, key in enumerate(measures):
    assert [int(bridge[key][k]) for k in ("opening", "revisions", "removed", "added", "residual", "closing")] == [
        start[j], revisions[j], completed[j] + decisions[j], addition[j], 0, end[j]]


def source(q, page):
    return reports[q]["url"] + "#page=" + str(page)


for face, file in {"Serif":"georgia", "Mast":"georgiab", "Body":"segoeui", "Bold":"segoeuib"}.items():
    pdfmetrics.registerFont(TTFont(face, str(args.fonts / (file + ".ttf"))))
W, H = letter
L, R = 42, W - 42
ink, dark, muted, green = "#132f35", "#113d3c", "#425f63", "#055d52"
rule, wash, gold, copper = "#bccdc7", "#e9f2ee", "#ffcf8e", "#93481d"
# Use the edition timestamp for reproducible metadata.
os.environ["SOURCE_DATE_EPOCH"] = str(int(datetime(2026,12,29,9,27,tzinfo=timezone.utc).timestamp()))
c = Canvas(str(args.output), pagesize=letter, invariant=1, pageCompression=1, lang="en-CA")
c.setTitle(TITLE)
c.setAuthor(AUTHOR)
c.setSubject("B.C. Capital Ledger | Reconciliation of the September and December 2026 project tables")
c.setCreator("B.C. Capital Ledger")
c.setKeywords("British Columbia, capital projects, cost estimates, financial reporting")
c.setViewerPreference("DisplayDocTitle", "true")


def box(x, y, w, h, color):
    c.setFillColor(HexColor(color))
    c.rect(x, H-y-h, w, h, fill=1, stroke=0)


def stroke(x1, y1, x2, y2, color=rule, size=.65):
    c.setStrokeColor(HexColor(color))
    c.setLineWidth(size)
    c.line(x1, H-y1, x2, H-y2)


def text(x, y, s, face="Body", size=11.3, color=ink, right=False, url="", track=0, max_x=R):
    width = pdfmetrics.stringWidth(s, face, size) + (len(s)-1)*track
    x -= width if right else 0
    assert L-1 <= x and x + width <= max_x + .1, (s, x, x+width, max_x)
    c.setFillColor(HexColor(color))
    line = c.beginText(x, H-y)
    line.setFont(face, size)
    line.setCharSpace(track)
    line.textOut(s)
    line.setCharSpace(0)
    c.drawText(line)
    if url:
        c.linkURL(url, (x-1, H-y-3, x+width+1, H-y+size*.86), relative=0, thickness=0)
        stroke(x, y+2.0, x+width, y+2.0, "#699889" if color!=gold else gold, .53)
    return x+width


def mark(x, y, size):
    c.saveState()
    c.translate(x, H-y-size)
    c.scale(size/46, size/46)
    c.setFillColor(HexColor("#123e3b"))
    c.roundRect(0, 0, 46, 46, 8, fill=1, stroke=0)
    c.setStrokeColor(HexColor("#fff8e9"))
    c.setLineWidth(2.6)
    c.line(7,12,39,12)
    for x, y in ((10,24),(19,16),(28,21),(37,11)):
        c.line(x,16,x,46-y)
    c.setStrokeColor(HexColor("#efb76e"))
    c.setLineWidth(2.3)
    c.lines([(6,26,19,38),(19,38,28,31),(28,31,39,41)])
    c.restoreState()


mark(L, 26, 23)
text(L+31, 44, "B.C. Capital Ledger", "Mast", 15.8, dark)
text(R, 42, "FINANCIAL BRIEF   /   DECEMBER 2026", "Bold", 8.9, copper, True, track=1.02)
stroke(L, 61, R, 61, dark, 1.6)
text(L, 101, TITLE, "Serif", 26.8, dark)
text(L, 128, "B.C.’s estimate for the major capital projects on its list fell from $91.613 billion in September’s")
text(L, 144, "report to $89.283 billion in December’s update. Yet the 202 entries I matched across the two")
text(L, 160, "tables rose by $48 million in total. The decline came from changes in which projects were listed.")
text(L, 192, "RECONCILIATION", "Bold", 9.1, copper, track=1.14)
text(R, 192, "Nominal CAD millions", "Body", 10.1, muted, True)
box(L, 203, R-L, 24, dark)
columns = (359, 459, 557)
for i, heading in enumerate(["Reporting period or change", "Cost to date", "Remaining", "Total cost"]):
    text(columns[i-1] if i else L+11, 219, heading, "Bold", 10.4, "#ffffff", bool(i))
rows = (
    ("September report", start, source(Q,39), "June 30 cutoff"),
    ("Change on 202 continuing entries", revisions, "", ""),
    ("Seven completed projects removed", completed, "", ""),
    ("Two other projects removed", decisions, "", ""),
    ("One project added", addition, "", ""),
    ("December update", end, source(F,31), "Sept. 30 cutoff"),
    ("Change between reports", change, "", ""))
for i, (label, values, url, period) in enumerate(rows):
    y = 227 + 23*i
    if i == 6:
        box(L, y, R-L, 24, wash)
    elif i:
        stroke(L,y,R,y, dark if i==5 else rule, .85 if i==5 else .45)
    face = "Bold" if i in (0,5,6) else "Body"
    colour = green if url else (dark if i==6 else ink)
    x = text(L+11, y+15.8, label, face, 10.8, colour, url=url, max_x=286)
    if period:
        text(x+10, y+15.8, period, "Body", 9.3, muted, max_x=286)
    for col, value in zip(columns, values):
        number = f"{value:+,}" if i not in (0,5) and value else f"{value:,}"
        text(col, y+15.8, number, face, 11, ink, True)
stroke(L,389,R,389,dark,.8)
text(L, 408, "I subtract removed entries at their earlier values and add new entries at their first reported values.", "Body", 10.1, muted)

text(L, 445, "Of the $2.588 billion removed, how much was already incurred?", "Serif", 17.2, dark)
split = (R-L) * 708/2588
box(L, 462, split, 33, dark)
box(L+split, 462, R-L-split, 33, gold)
text(L+12, 483, "$708m incurred", "Bold", 11.2, "#ffffff", max_x=L+split)
text(L+split+12, 483, "$1,880m remaining at June 30", "Bold", 11.2, dark)
text(L, 518, "The seven completed projects accounted for $653 million, all incurred by June 30. B.C. attributed")
text(L, 534, "the other two removals to government decisions. Costs to date were $51 million for Burnaby")
text(L, 550, "Hospital Phase 2 and BC Cancer Centre and $4 million for 1451 Bertram St. The tables cannot tell")
text(L, 566, "us how much, if anything, the province will save.")

box(L, 588, R-L, 100, "#f8f2e8")
box(L, 588, 3, 100, "#b5723b")
text(L+15, 611, "Why I kept the two Burnaby entries separate", "Serif", 16.3, dark)
text(L+15, 632, "The scopes differ, so I followed the province’s lead. B.C. removed the $1,815 million hospital", size=10.95, max_x=R-10)
text(L+15, 647, "and cancer centre project and added $210 million for emergency department and operating", size=10.95, max_x=R-10)
text(L+15, 662, "room renewal. A false match would turn the $48 million net increase in estimates into a", size=10.95, max_x=R-10)
text(L+15, 677, "$1,557 million decrease. The overall decline would still be $2,330 million.", size=10.95, max_x=R-10)
text(L, 712, "Source pages", "Bold", 9.9, muted)
text(128, 712, "B.C.’s explanation", "Body", 9.9, green, url=source(F,15))
text(231, 712, "Burnaby in September", "Body", 9.9, green, url=source(Q,38))
text(352, 712, "Burnaby in December", "Body", 9.9, green, url=source(F,28))
text(R, 712, "Bertram St.", "Body", 9.9, green, True, url=source(Q,37))
stroke(L, 731, R, 731, dark, .95)
text(L, 753, AUTHOR, "Bold", 10.5, dark)
text(205, 753, "jaysonhoran.github.io/bc-capital-ledger/", "Body", 10.5, green, url=SITE)
text(R, 753, "Full paper (PDF)", "Bold", 10.5, green, True, url=SITE+"Capital-Ledger.pdf")
c.showPage()
c.save()
print("Verified all amounts and wrote", args.output)
