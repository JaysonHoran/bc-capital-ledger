# Provincial financial reports, 2006–2015

[Browse the earlier entries](https://jaysonhoran.github.io/bc-capital-ledger/#projects?period=earlier) · [Reports and PDF links](reports.csv) · [Project records](observations.csv) · [Sector subtotals](subtotals.csv)

Ten budgets, ten year-end financial reviews, 19 quarterly reports and two budget updates supply 1,842 project records. The September 2009 update covers the June quarter. The June 2013 update and the 2013 financial review both report costs through March 31. They remain separate publications.

These records belong to 143 financial histories. Of those, 58 continue into the 2016–2026 collection and 85 appear only in 2006–2015. Some histories describe separate procurement components of the same construction project. In the unified directory, these 143 financial histories are grouped into 102 entries alongside their linked [Major Projects Inventory](../inventory/README.md) histories from 2006 onward (2,420 directory entries in total have at least one 2006–2015 record across either primary series).

## Reading the figures

Amounts are nominal Canadian dollars in millions. The first seven tables report only the provincial share. Their 138 records have separate `approved_share` and `forecast_share` fields. Full cost and financing fields stay blank. For example, the [2006 budget](https://www.bcbudget.gov.bc.ca/2006/bfp/BudgetandFiscalPlan_06.pdf#page=48) shows a $108 million provincial forecast for Pitt River Bridge. The [September 2007 quarter](https://www2.gov.bc.ca/assets/gov/british-columbians-our-governments/government-finances/quarterly-reports/2007-08-q2-report.pdf#page=51) shows $108 million provincial and $90 million federal. The $198 million total covers both.

From the second quarter of 2007/08 the tables report total project costs. The internal column includes the provincial contribution in the earlier format. A separate P3 financing column first appears in this collection in the 2012 year-end review. Blank means unavailable or inapplicable. A printed dash represents zero. The 2010 budget and review list spending on Ruskin Dam while its total was pending. The next two quarterly reports list the Waneta expansion with amounts pending. No zero estimate is assigned.

The reference date is the spending cutoff where given. In the first seven tables it identifies the reporting period or budget date. The second page of the September 2010 table retains a June heading. Both pages are indexed under that report’s September quarter. Publication dates give the month for quarterly reports and reviews. Pages count from the first PDF page, including covers.

## Matching and verification

The project key follows a financial line through changes in wording or name. For example, Clayton North Secondary continues as Salish Secondary. Whole projects and separately reported procurement components retain distinct financial keys. Names in `raw` are normalized for spacing, broken lines, footnotes and extraction artifacts. Use the linked page to check the printed wording. Matching is editorial and a change in scope can affect comparability.

Run `python -B verify.py` from the repository root. The checks compare project costs with spending plus remaining costs and with financing. They reconcile all 28 printed grand totals and 54 sector subtotals from the 13 reports without a grand total. A subtotal checks only the lines it covers. These checks cannot establish that every project in B.C. appears in the reports.

The integrated [database](../inventory/combined.sqlite) includes both decades. The original study, its analytical tables and its separate database retain the 2016–2026 scope. To reproduce the earlier extract from the integrated database, use the following query.

```sql
SELECT o.*, r.url || '#page=' || o.page AS source_page
FROM observations o JOIN reports r USING (report)
WHERE substr(o.report, 2, 4) < '2016'
ORDER BY r.through, o.report, o.rowid;
```
