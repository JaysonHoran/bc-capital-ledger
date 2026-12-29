# Annual budget tables

These files cover the 11 British Columbia budget plans dated 2016 through 2026 plus the September 2017 update. The [provincial budget archive](https://www.bcbudget.gov.bc.ca/default.htm) links to each edition. The project tables contain 1,321 project observations, 83 sector subtotals and 36 aggregate controls. Sum only rows marked `project`. A project can span many reports or have separate procurement components in the same report.

## Repeat the extraction

Run the commands in this directory with Python 3.11 or later and curl available. The extraction uses PyMuPDF. The first run downloads the 12 public PDFs into a local `pdf` folder. Subsequent runs use the saved files.

```sh
python -m pip install pymupdf
python -B extract.py --fetch
python -B extract.py
```

The script compares the document digests and every extracted field to the two saved tables. It checks the project rows, reconstructs each subtotal from the component rows and verifies all seven money columns against each printed control. A changed PDF or a layout change that alters the extraction requires review.

## Reading the data

- `sources.csv` gives the tabled date, cost cutoff, original PDF address, file digest, physical PDF pages and printed table number. The annual cutoff is the preceding December 31. The September 2017 update uses June 30.
- `rows.csv` preserves the published completion year, cost incurred, estimated cost remaining, anticipated total and four financing amounts, in current Canadian dollars rounded to millions. A dash or empty financing cell with the full total accounted for in other columns contributes zero. Explicitly undetermined contributions are blank. This affects the Peace Region Electricity Supply project in 2021–2023 and the light-duty public EV program in 2026.
- Labels retain their parent where the source puts an institution or project on its own line. Direct procurement and P3 contracts remain separate. The 2016 and February 2017 self-supported transportation entries are distinguished from the taxpayer-supported section. In 2026 the province grouped nine projects under adjusted timelines.
- The extractor drops raised note markers, joins wrapped lines, restores the subscript in SF6 and uses the English name of the Red Fish Healing Centre where alternate lettering is unreliable. The UBCO building name follows [UBC’s project page](https://campusplanning.ok.ubc.ca/planning-and-development/projects-and-engagement/xelsicsnpaxnwixwtn/).

## Two differences in the source tables

1. The five taxpayer-supported subtotals in February 2017 add to $9,534 million. The printed control is $9,533 million. Project rows exceed the printed taxpayer and grand totals by $1 million each in remaining cost, anticipated total and internal financing. [Table 1.18, PDF pp. 45–47](https://www.bcbudget.gov.bc.ca/2017/bfp/2017_Budget_and_Fiscal_Plan.pdf#page=45)
2. The 2022 Royal BC Museum collections and research building shows $19 million incurred and $206 million remaining, against a $224 million estimate. The same $1 million difference carries into three controls. [Table 1.8, PDF pp. 86–87](https://www.bcbudget.gov.bc.ca/2022/pdf/2022_Budget_and_Fiscal_Plan.pdf#page=86)

The CSV keeps the printed values. Rounding could produce differences at this scale. The figures alone do not establish the cause.
