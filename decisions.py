"""List changes in reported project names. Run python -B decisions.py [--write].

The ledger identities are inputs. This script checks the evidence register
against those identities and measures the effect of matching on raw names.
Requires Python 3.11 or later. No downloads or third-party packages.
"""
import argparse
import csv
import io
from collections import Counter, defaultdict
from itertools import pairwise
from pathlib import Path


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent)
parser.add_argument("--output", type=Path, help="default is ROOT/data/decisions.csv")
parser.add_argument("--write", action="store_true")
args = parser.parse_args()
if not __debug__:
    raise ValueError("Run without -O")
data = args.root / "data"
output = args.output or data / "decisions.csv"


def read(file):
    with (data / file).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


reports = {r["report"]: r for r in read("reports.csv")}
sequence = sorted(reports, key=lambda q: reports[q]["through"])
history = defaultdict(list)
by_report = defaultdict(dict)
for row in read("observations.csv"):
    q = row["report"]
    assert q in reports and row["raw"] not in by_report[q]
    by_report[q][row["raw"]] = row
    history[row["project"]].append(row)


def ref(report, page):
    return reports[report]["url"] + "#page=" + str(page)


# A source may appear later than the change. It is retrospective evidence,
# never an input to a historical ranking.
education = "https://www.bcbudget.gov.bc.ca/2018/sp/pdf/ministry/educ.pdf#page=14"
housing = "https://www.bcbudget.gov.bc.ca/Annual_Reports/"
hydro = ("https://www.bchydro.com/content/dam/BCHydro/customer-portal/documents/corporate/"
         "regulatory-planning-documents/service-plans/bchydro-service-plan-2026-27-2028-29.pdf#page=27")

# Keyed by ledger ID suffix and the first report with the changed wording.
evidence = {}


def add(code, q, kind, note, link=""):
    key = "bc-" + code, q
    assert key not in evidence
    evidence[key] = (kind, note, link)


add("94c65a98f5", "B2017", "Explicit",
    "The education ministry identifies Salish Secondary as the former Clayton North school.", education)
add("99b7c0095b", "B2017", "Supported",
    "Budget 2016 describes the clinical services building. The later patient care tower has a separate entry.",
    ref("B2016", 38))
add("64bdd751f1", "Y2022", "Supported",
    "The quarterly note uses $298m as the earlier direct procurement amount. The year-end table records an intermediate $295m.",
    ref("Q2022", 23))
add("fe0600d117", "Y2022", "Supported",
    "The earlier budget describes the redevelopment. Both entries refer to the P3 contract, separate from direct procurement.",
    ref("B2016", 38))
add("f978d7e70c", "Y2017", "Supported",
    "The earlier budget describes Phase 1. Phases 2 and 3 have their own entry.", ref("B2017", 40))
add("75308eab76", "Q2020", "Explicit",
    "The provincial note identifies the previous name of the Red Fish project.", ref("Q2020", 36))
add("3a1aeb3573", "B2018", "Supported",
    "The province attributes the $15m increase to including completion of Phase III. Scope changed.", ref("B2018", 55))
add("4f98c47fd1", "B2018", "Supported",
    "The budget explicitly revises the Site C estimate from $8,775m to $10,700m.", ref("B2018", 55))
add("a44ff8b238", "Y2019", "Explicit",
    "The new name retains Willoughby Slope in parentheses.", ref("Y2019", 40))
add("d5cbed77f2", "Y2021", "Explicit",
    "A footnote connects the Jim Pattison Pavilion operating rooms with Phase 1.", ref("Y2021", 51))
add("bfd76b4704", "Y2020", "Explicit",
    "The following quarter names the former route and confirms the $199m to $260m revision.", ref("Q2020", 24))
add("33c594035c", "Y2022", "Supported",
    "The quarterly report confirms the change from a 2022 to a 2023 completion date under the longer name.", ref("Q2022", 23))
add("52d2115f0f", "Q2018B", "Explicit",
    "The province identifies the former name and explains the $32m decrease. This purchase is separate from the 51% expansion interest.",
    ref("Q2018B", 13))
add("75bb453a7c", "Q2020B", "Explicit",
    "The report records the change from South Side to Stitos.", ref("Q2020B", 19))
add("75bb453a7c", "Y2021", "Explicit",
    "A footnote gives the earlier Stitos name.", ref("Y2021", 51))
add("79ddb62a33", "B2019", "Explicit",
    "The budget identifies the addition of brake check improvements to the title.", ref("B2019", 56))
for code in ("07dd6fc6c6", "bfb3c62d38"):
    add(code, "B2023", "Explicit",
        "Budget 2023 identifies the new tower name. The two procurement components stay separate.", ref("B2023", 66))
add("b9d6704462", "Y2019", "Inferred",
    "The highway number differs. Both named endpoints, completion year and $57m total agree. The 2019 budget also prints 7 in its discussion.", ref("B2019", 52))
add("87d29da5e8", "Q2019", "Supported",
    "The Waneta expansion interest and $991m purchase amount agree. The quarterly note identifies the purchasers.", ref("Q2019", 28))
add("de22bd6983", "B2022", "Explicit",
    "The budget names both Sheffield and Coast Salish.", ref("B2022", 83))
add("8c0e8eb7b9", "B2021", "Explicit",
    "The budget gives the new names of the elementary and middle schools in the combined entry.", ref("B2021", 66))
add("42d6b58a5f", "Y2022", "Supported",
    "The quarterly update identifies the replacement and confirms the change from $623m to $633m.", ref("Q2022", 23))
add("09cc477e97", "Y2023", "Supported",
    "The housing ministry identifies the same affordable rental project and explains the $9m increase.",
    housing + "2022_2023/pdf/ministry/hous.pdf#page=17")
add("9dc10aec4d", "Q2019B", "Explicit",
    "The report describes a name change to clarify the substation work.", ref("Q2019B", 14))
add("04f4ea2ce5", "Y2022", "Supported",
    "The quarterly update identifies the replacement and confirms the change from $116m to $158m.", ref("Q2022", 23))
add("0441f2326b", "B2022", "Explicit",
    "The budget records the longer Steveston Interchange name.", ref("B2022", 83))
add("4ccd7c8dc2", "B2022", "Explicit",
    "The budget expressly connects George Massey Crossing with the Fraser River Tunnel Project.", ref("B2022", 83))
add("283ad66538", "B2023", "Explicit",
    "Budget 2023 identifies the former Westside school name.", ref("B2023", 66))
add("2a0022aea3", "B2023", "Explicit",
    "The budget gives both versions of the implementation project title.", ref("B2023", 67))
add("ccbe8e783b", "Q2023B", "Explicit",
    "The report states that the F.W. Green project name changed.", ref("Q2023B", 15))
add("4ea295958e", "B2024", "Supported",
    "The budget describes replacing the terminal for $304m under the redevelopment heading.", ref("B2024", 52))
add("13c9a0c72e", "B2025", "Supported",
    "The ministry uses 296 as the heading and 300 in its description of the same 328 homes. Budget 2025 also confirms the $17m increase.",
    housing + "2024_2025/pdf/ministry/hous.pdf#page=36")
add("5d5422c21e", "Q2026", "Inferred",
    "BC Hydro describes Goldstream as land for a Langford substation. Both rows have the same completion year and all seven amounts. The service plan does not explicitly link the names.",
    hydro)
add("80b8ddfe29", "Y2026", "Explicit",
    "The year-end footnote gives the previous light-duty program name.", ref("Y2026", 62))

# Explanations for shorter and longer forms of a shared project description.
wording = {}
for codes, reason in [
    ("f978d7e70c f5791d8c83", "The same hospital and phase numbers remain under the redevelopment heading."),
    ("75308eab76", "The English project name stays the same when the longer bilingual title alternates with its short form."),
    ("33883f1da4 ef16ba724c 3a1aeb3573 e622ee7dd9 ed4b5bcec1", "The same station, equipment and unit numbers identify the work."),
    ("6e9461ba27", "The longer description specifies an upgrade to the named substation."),
    ("8c36ae959a", "Electric and electrical describe supply to the same two communities."),
    ("13f615ad7d 76d0a6c4c0", "The later title adds the highway number to the existing location."),
    ("bfd76b4704 79ddb62a33", "The road name agrees and four replaces the numeral 4."),
    ("94815035fb 90cec76022", "Only the parenthetical abbreviation changes."),
    ("75bb453a7c", "South Side Area and the $54m estimate carry forward when the title adds middle grades."),
    ("67c42a51c0 2929873cfe 3211ebf807 d95b398c84 88a65477ce", "The longer title specifies redevelopment or replacement of the same named hospital."),
    ("66c479b775 f48184d6ed 416cfef89d", "The same road endpoints appear with different street abbreviations."),
    ("09cc477e97", "The shorter name drops Hotel. Both entries have $9m internal and $69m other funding."),
    ("ae2579613f 821dae2635 310f7c9033", "The location or building name agrees. The funding program description changes."),
    ("4222202e0c", "The same street number and street name appear with different suffixes."),
    ("f0ae687ed9", "The same generator refurbishment is described with a verb instead of a noun."),
    ("b59a32479a", "Both entries identify the new Surrey hospital and cancer centre."),
    ("283ad66538", "The shorter school name omits the former Westside name."),
    ("c226ca045b", "The shorter title omits School."),
    ("ddb17c6391", "The project title remains and a description of the internet infrastructure is added."),
]:
    for code in codes.split():
        wording["bc-" + code] = reason


def compact(name):
    return "".join(c for c in name.casefold().replace("&", "and") if c.isalnum())


def classify(a, b):
    key = b["project"], b["report"]
    if key in evidence:
        return evidence.pop(key)
    if compact(a["raw"]) == compact(b["raw"]):
        return "Format", "Only capitalization, spacing, punctuation or the spelling of and differs.", ""
    if "(formerly " in b["raw"]:
        return "Explicit", "The later entry identifies the earlier name.", ref(b["report"], b["page"])
    return "Wording", wording[b["project"]], ""


rows = []
for code, series in history.items():
    series.sort(key=lambda r: sequence.index(r["report"]))
    for a, b in pairwise(series):
        if a["raw"] == b["raw"]:
            continue
        x, y = a["report"], b["report"]
        assert sequence.index(y) == sequence.index(x) + 1, ("check gap", code, x, y)
        kind, reason, note = classify(a, b)
        delta = int(b["total"]) - int(a["total"])
        row = [code, x, y, kind, delta, a["raw"], b["raw"]]
        for c in ("total", "spent", "remaining", "finish", "page"):
            row.extend([a[c], b[c]])
        rows.append(row + [ref(x, a["page"]), ref(y, b["page"]), reason, note])
assert not evidence and len(rows) == 187 and len({r[0] for r in rows}) == 103
assert sum(r[4] != 0 for r in rows) == 19
assert Counter(r[3] for r in rows) == {"Format": 89, "Wording": 56, "Explicit": 27,
                                      "Supported": 13, "Inferred": 2}
assert all(r[4] == 0 for r in rows if r[3] == "Inferred")

# Compare with a deliberately strict rule that requires identical source names.
# Check every step, so cancelling errors cannot disappear in the cumulative sum.
raw_sum = ledger_sum = 0
for x, y in pairwise(sequence):
    a, b = by_report[x], by_report[y]
    exact = sum(int(b[k]["total"]) - int(a[k]["total"]) for k in a.keys() & b.keys())
    u, v = [{r["project"]: int(r["total"]) for r in group.values()} for group in (a, b)]
    assert len(u) == len(a) and len(v) == len(b)
    linked = sum(v[k] - u[k] for k in u.keys() & v.keys())
    assert linked - exact == sum(r[4] for r in rows if r[2] == y)
    raw_sum += exact
    ledger_sum += linked
    if y in ("B2026", "Q2026B"):
        expected = (14851, 16948) if y == "B2026" else (19449, 21538)
        assert (raw_sum, ledger_sum) == expected
        print(y, "exact names", raw_sum, "ledger", ledger_sum, "difference", ledger_sum - raw_sum)

header = ("project earlier later basis revision name_before name_after total_before total_after "
          "spent_before spent_after remaining_before remaining_after finish_before finish_after "
          "page_before page_after url_before url_after reason evidence_url")
buf = io.StringIO(newline="")
writer = csv.writer(buf, lineterminator="\n")
writer.writerow(header.split())
writer.writerows(sorted(rows, key=lambda r: (sequence.index(r[2]), r[0])))
if args.write:
    output.write_bytes(buf.getvalue().encode("utf-8"))
assert output.read_text(encoding="utf-8") == buf.getvalue(), "Review decisions.csv"
for kind, n in sorted(Counter(r[3] for r in rows).items()):
    print(kind, n, "name changes, net revisions", sum(r[4] for r in rows if r[3] == kind))
