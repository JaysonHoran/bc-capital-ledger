# B.C. interim capital expenditure tables

The [province’s archive](https://www2.gov.bc.ca/gov/content/governments/finances/reports/quarterly-reports) supplies the 21 interim reports in this directory. They cover the first and second quarters of 2016/17 through 2026/27. The September 2017 budget update is handled with the budgets. The fall updates replace second-quarter reports in 2020, 2024 and 2026. The July 2020 economic update and presentation have no comparable capital project table.

## Reproduce the observations

Run these commands in this directory with Python 3.11 or later. The first checks the archived CSV without a network connection or external package. The second and third install PyMuPDF and retrieve the original reports with curl. Use a new file name for the output.

```sh
python -B extract.py
python -m pip install PyMuPDF
python -B extract.py --pdf-dir originals --fetch --out reproduced.csv
```

If you already have the reports, name each PDF after its report code in `sources.csv` and omit `--fetch`. Each PDF must match its saved SHA-256 digest. Changes to a source edition, layout or PDF text extraction may require a new comparison against the printed pages.

## Reading the files

- `sources.csv` gives the publication date, cumulative cost cutoff, source URL and inclusive PDF page range. The first report for a fiscal year uses June 30 and the second or fall update uses September 30. Printed page numbers can differ from PDF page numbers.
- `rows.csv` preserves the project lines, printed subtotals and three report aggregates. Filter on `kind = project` before adding the lines. A procurement component counts as one table entry. Paired public-private partnership and direct procurement lines can describe different parts of one project.
- Amounts are in millions of Canadian dollars. The project total is the anticipated lifetime cost. Financing is split into internal or borrowing, P3 liability, federal and other contributions. Printed dashes and empty positions in the numeric columns contribute zero to the arithmetic. An explicit TBD or TBC in a financing cell remains blank in the CSV. Summing disclosed contributions alone cannot establish the final financing mix.
- The script uses each page’s column headings to read the table from its text positions. It joins wrapped names and retains parent headings for procurement components, institutions and utilities. Footnote markers are removed. See the original notes for the scope of each estimate.
- Some rows represent overlapping work. The province cautions that the seismic mitigation program may include spending separately listed for schools. Projects can remain on the schedule after entering service. The [Fall 2026 notes](https://www2.gov.bc.ca/assets/gov/british-columbians-our-governments/government-finances/quarterly-reports/fall-2026-economic-fiscal-update.pdf#page=31) also explain how projects approved under the previous $50 million threshold remain in the table after the threshold for new projects rose to $125 million.

## Reconciliation

All 141 printed sector subtotals agree with their underlying entries in all seven numeric columns when adding disclosed amounts. The script checks every project, subtotal and aggregate for the following exceptions and rejects additional differences.

| Report | What the printed figures show |
| --- | --- |
| Q2016, PDF pp. 24–25 | The taxpayer-supported and grand totals each show $1 million less than the sum of the rows for cost to complete, anticipated total and internal financing. |
| Q2016B, PDF pp. 28–29 | The same two aggregates each show $1 million less than the rows for anticipated total and internal financing. Cumulative cost plus remaining cost exceeds the reported total by $1 million. |
| Q2021B, PDF pp. 29–30 | The Royal BC Museum collections building shows $19 million to date and $206 million remaining against a $224 million estimate. This $1 million difference carries through the sector, taxpayer-supported and grand totals. |
| Q2026 and Q2026B, PDF pp. 39 and 31 respectively | Both reports include $2 billion for phase one of the North Coast transmission line. Internal and federal financing are each marked TBC. Consequently the disclosed financing adds to $2 billion less than anticipated cost in the power, self-supported and grand totals. |
