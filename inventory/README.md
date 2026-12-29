# B.C. Major Projects Inventory

[Search the inventory](https://jaysonhoran.github.io/bc-capital-ledger/#inventory) · [Public funding](https://jaysonhoran.github.io/bc-capital-ledger/#inventory?fund=public) · [Final quarter](https://jaysonhoran.github.io/bc-capital-ledger/#inventory?issue=2025Q3) · [Compare estimates](https://jaysonhoran.github.io/bc-capital-ledger/#overlap)

The Province of British Columbia's [Major Projects Inventory](issues.csv) covered private and public construction. Its reporting thresholds were $15 million across B.C. and $20 million in the Lower Mainland–Vancouver area. The [last issue](https://web.archive.org/web/20260609062852/https://www2.gov.bc.ca/gov/content/employment-business/economic-development/industry/bc-major-projects-inventory) was Q3 2025.

## Coverage

This extract covers 36 of the 39 quarters from Q1 2016 through Q3 2025. The Q2 2024, Q3 2024 and Q1 2025 workbooks are missing. The inventory contains proposals, suspended work, construction and completions. A project can disappear between releases. No estimates or statuses are carried forward.

The 34,729 records represent 2,188 distinct inventory IDs. Of those, 805 carried a public funding flag in at least one issue. The web directory shows each ID once at its last qualifying observation. A search checks all names and municipalities in the history. The other filters must hold together in a single issue.

- [Issues](issues.csv) identifies each Province of British Columbia workbook by archived URL, SHA-256, full worksheet name, counts and calendar quarter end.
- [Observations](observations.csv) gives one row per issue and provincial ID. The source row counts from 1, including the Excel header. The extract preserves source labels apart from whitespace and numeric prefixes on regions. The category filter groups two spellings of Residential/Commercial.
- Estimated costs are nominal CAD millions for the entire project. A blank means missing. Start and finish follow the standardized workbook fields and can be forecasts. The entries need not have been updated during the issue quarter.
- Funding indicators are 1 for yes, 0 for no and blank for unavailable. The four separate government or public organization fields begin in Q2 2018 and can overlap. A flag gives no dollar allocation. A project can have private co-financing.
- The province-wide sheet controls inclusion. The eight regional sheets reproduce its ID list with two exceptions. In Q2 2017 the Cariboo sheet also lists Kelly Road Secondary School Replacement (3784). In Q3 2017 the regional sheets include a second occurrence of 3822. Neither extra row is counted.

## Connecting the financial reports

[Project links](links.csv) connects 235 fiscal entries and 222 inventory IDs. Each row identifies the fiscal project, inventory ID and relationship. Names in this file are the directory labels and last observed inventory names. The crosswalk is an independent editorial judgment. A missing link means the crosswalk makes no identification.

- The 202 project links identify the same named undertaking using names, location, institution, phase, route or the workbook description. A common cost alone is insufficient. The two estimates can still differ in timing, financing or scope.
- The remaining 35 links identify related work and explain the scope difference. Examples include separate procurement contracts for the same hospital, individual schools within a combined project, and successive proposals listed under inventory ID 3060. They appear on both project pages and are excluded from numerical comparisons.
- [Paired observations](comparisons.csv) joins project links to both sources where the calendar quarter ends on the financial table's spending cutoff. The fiscal year and publication date can differ. Each row gives the source page, Excel row, both estimates and fiscal less inventory in CAD millions. There are 2,025 pairs across 201 project links. Of 2,010 pairs with two amounts, 1,682 agree at published precision. Differences do not establish errors or overruns.

[Site C](https://jaysonhoran.github.io/bc-capital-ledger/#mpi-1103?issue=2020Q4) illustrates the timing problem. The Q4 2020 workbook shows $10.7 billion. Budget 2021, published on April 20, gives $16 billion alongside expenditure through December 2020. The next inventory also shows $16 billion.

## Verification

The [combined database](combined.sqlite) retains the original ledger tables and adds three inventory tables and a comparison view. For example, this query shows the differences in the final issue.

```sql
SELECT inventory_name, inventory_m, fiscal_m, difference_m, report, page, source_row
FROM mpi_comparisons
WHERE issue = '2025Q3' AND difference_m <> 0
ORDER BY abs(difference_m) DESC;
```

Run `python -B inventory/verify.py` from the repository root with Python 3.11 or later. It rebuilds the join in memory, checks it independently in Python and compares the published database, CSV and browser records. Add `--build` to regenerate these outputs from the three inventory CSVs and the original ledger database.

The optional `python -B inventory/extract.py` step requires openpyxl 3.1 and downloads the archived provincial workbooks. For offline verification, pass a folder of files named by issue such as `2025q3.xlsx`. It checks each workbook digest and reconciles the full sheet against the regional IDs before comparing all extracted rows byte for byte. The source workbooks contain additional narrative and contact fields omitted here.
