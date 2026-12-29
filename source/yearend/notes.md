# March 31 capital schedules

The [B.C. Financial and Economic Reviews](https://www2.gov.bc.ca/gov/content/governments/finances/reports/financial-economic-review) provide eleven annual schedules. The report year is the year of the March 31 cumulative cost cutoff. Publication month comes from the title page. Estimates may incorporate information received after March 31.

Run `python -B extract.py --fetch` in this folder with Python 3.11 or later, PyMuPDF and curl. This downloads missing provincial reports, checks each financial identity and compares both regenerated CSVs with the archived extracts. Run `python -B extract.py` for local PDFs named 2016.pdf through 2026.pdf. Use `--write` only to generate new extracts.

Amounts are nominal CAD millions. The 1,309 observations include separate procurement components and some program totals as project rows. The printed sector subtotals and aggregate lines are separate. Sector headings follow each edition. In 2023 housing is part of Other taxpayer-supported. In 2026 a separate group covers projects with adjusted timelines.

Dashes and unmarked financing cells contribute zero to the printed arithmetic. Explicit TBD financing entries stay blank in the CSV. These apply to Peace Region Electricity Supply in 2021–23 and EV charging in 2026. The reported gross cost still reconciles to the quantified sources. Completion years marked TBC or TBD remain text.

In [2017, Table 2.10, PDF pages 37–39](https://www2.gov.bc.ca/assets/gov/british-columbians-our-governments/government-finances/financial-economic-review/financial-economic-review-2017.pdf#page=37) taxpayer-supported project amounts sum to $11,188 million against $11,187 million printed. The same $1 million difference carries through to the overall $33,688 million total and appears in remaining cost and internal financing. The checks preserve those differences without allocating them to a project. Every sector subtotal reconciles.
