# B.C. Major Projects Inventory & Unified Directory

[Unified directory](https://jaysonhoran.github.io/bc-capital-ledger/#projects) · [Public funding](https://jaysonhoran.github.io/bc-capital-ledger/#projects?funding=public) · [Final inventory quarter](https://jaysonhoran.github.io/bc-capital-ledger/#inventory?issue=2025Q3) · [Compare estimates](https://jaysonhoran.github.io/bc-capital-ledger/#overlap)

The Province of British Columbia's [Major Projects Inventory](issues.csv) covered private and public construction. Its reporting thresholds were $15 million across B.C. and $20 million in the Lower Mainland–Vancouver area. The [last issue](https://web.archive.org/web/20260629190322/https://www2.gov.bc.ca/gov/content/employment-business/economic-development/industry/bc-major-projects-inventory) was Q3 2025.

## Coverage

The combined database spans 2006 through 2026 across both primary series: 85 provincial financial reports ([2006–2015](../history/README.md) and [2016–2026](../Data.md)) and 76 quarterly Major Projects Inventory workbooks (Q1 2006 through Q3 2025). The two provincial share fields in the unified view (`approved_share_m`, `forecast_share_m`) cover the first seven financial reports (Budget 2006 – Q1 2007/08) in CAD millions and remain separate from full project costs.

This inventory extract covers **76 of the 79 quarters** from Q1 2006 through Q3 2025: all 40 quarters from 2006–2015 plus 36 of 39 quarters from 2016–2025. The Q2 2024, Q3 2024 and Q1 2025 Excel workbooks are missing from this collection, and Q3 2025 was the final published issue. The inventory contains proposals, suspended work, construction and completions. A project can disappear between releases. No estimates or statuses are carried forward.

The **71,674 raw records** represent **3,709 distinct provincial inventory IDs** (36,945 rows across 2,406 IDs in 2006–2015; 34,729 rows across 2,188 IDs in 2016–2025). Of those 3,709 IDs, 988 carried a public funding flag in at least one issue (805 in 2016–2025).

- [Issues](issues.csv) identifies each Province of British Columbia workbook (18 XLS and 58 XLSX files) by archived URL, SHA-256, full worksheet name, counts and calendar quarter end.
- [Observations](observations.csv) gives one row per issue and provincial ID. The source row counts from 1, including the Excel header. The extract preserves source labels apart from whitespace, numeric prefixes on regions and harmonizing `Thompson/Okanagan` to `Thompson-Okanagan`. One raw provincial cell (`2008Q4`, row 532, MPI `2111`) contained a bare comma and is preserved as blank rather than imputed.
- **Categories:** Q1 2006 – Q2 2011 workbooks (22 issues, 19,593 rows) had no category column; unlinked entries ending in that period appear under `Not classified`. Granular `Project Type` labels began in Q3 2011 and the seven broad `PROJECT_CATEGORY_NAME` groups began in Q1 2016.
- **Estimated costs** are nominal CAD millions for the entire project. A blank means missing (often when a project is proposed or placed on hold). Start and finish follow raw free-text dates through Q3 2015 and standardized `YYYY-Q#` fields from Q4 2015 onward; dates can be forecasts. Entries need not have been updated during the issue quarter.
- **Funding indicators** are 1 for yes, 0 for no and blank for unavailable. The general `Public` flag began in Q2 2012 (the 25 earlier workbooks leave funding blank, never assumed to be 0). The four separate government or public organization fields begin in Q2 2018 and can overlap. A flag gives no dollar allocation. A project can have private co-financing.
- The province-wide sheet (`qryProjects` in early `.xls` workbooks, `MPI_Dataset` / `Table` in later issues) controls inclusion. Where available in the 2016–2025 workbooks, the eight regional sheets reproduce its ID list with two known 2017 exceptions (`2017Q2` Cariboo adds 3784; `2017Q3` regional sheets duplicate 3822). Neither extra row is counted.

## Cross-references and unified directory

[Project links](links.csv) records **362 editorial cross-references** touching **342 financial histories** and **309 inventory IDs**:

- **253 `project` links:** 1-to-1 primary matches identifying the same named undertaking across both sources using names, location, institution, phase, route and cost history.
- **15 `duplicate_id` links:** Earlier or overlapping provincial MPI IDs assigned to the same physical project as a primary `project` link (covering 13 projects where the province duplicated or reassigned IDs — including Emily Carr Great Northern Way `2217`/`2939` alongside 2016–2025 duplicates such as Kootenay Lake Ferry `4078`/`4937`, Abbotsford LTC `4612`/`4789`, Delta LTC `4614`/`4790`, Richmond LTC `4613`/`4796`, École La Vallée `4627`/`4650`/`4861`, Red Fish `3706`/`4236`, BC Children's Complex Care `4475`/`4645`, George Pringle/Westside `4281`/`4544`, Pexsisen/West Langford `4111`/`4227`, New East Side `4648`/`4658`, VGH OR Phase 1 `3762`/`4238`, and UBCO ICI / x̌əl sic snpax̌nwixʷtn `4101`/`4199`/`4608`).
- **94 `related` links:** Related contracts, phases, site acquisitions or sequential proposals (such as P3 and direct-procurement contracts for the same hospital, university, bridge or highway, Burnaby Hospital phases, Smith Middle/Secondary, and the George Massey / Fraser River Tunnel proposals). Each row carries an explanatory note.

[Paired observations](comparisons.csv) joins only the 253 primary `project` links where an inventory quarter ends on a financial report's spending cutoff with a full project cost (excluding the duplicate `2013-03-31` cutoff in `U2013` and provincial-share-only 2006–2007 financial rows). There are **2,799 pairs** across **249 projects** (`740` pairs across `63` projects in 2006–2015; `2,059` pairs across `206` projects in 2016–2025). Of 2,781 pairs with both amounts present, 2,153 agree at published precision and 628 differ (18 in `2025Q3`). Differences reflect timing, scope or data-entry discrepancies and do not establish overruns.

## Unified database schema (`combined.sqlite`)

[combined.sqlite](combined.sqlite) includes the original financial study and earlier financial records, adds the 2006–2015 financial tables, adds the three raw inventory tables (`mpi_issues`, `mpi_observations`, `mpi_links`) and `mpi_comparisons`, and adds a unified directory layer:

| Object | Type | Rows | Purpose |
| --- | --- | ---: | --- |
| `directory_entries` | Table | 3,760 | One row per unified directory entry (connected components of `mpi_links`, plus unlinked financial entries and unlinked MPI IDs). Also exported as [directory.csv](directory.csv). |
| `directory_members` | Table | 4,122 | Complete 1-to-1 partition mapping all 413 financial histories and all 3,709 MPI IDs to their `entry_id` and role (`primary`, `duplicate_id`, `related`). |
| `unified_observations` | View | 78,758 | All 7,084 financial rows and 71,674 inventory rows under uniform columns with explicit `source` (`financial` or `inventory`), `entry_id` and direct source URLs. |

The grouping logic never sums separate raw contracts or alters published figures. For concurrent split procurement contracts or multi-phase renewals (e.g., Evergreen Line or Burnaby Hospital), the whole-project inventory listing supplies the headline `display_cost_m` tagged `inventory`, while all individual financial contracts remain accessible inside `directory_members` and `unified_observations`.

### Example SQL queries

```sql
-- 1. All records for one undertaking across both primary sources (Site C)
SELECT through, source, publication, reported_name, status, cost_m, source_location
FROM unified_observations
WHERE entry_id = 'bc-4f98c47fd1'
ORDER BY through DESC, source;

-- 2. Publicly funded entries active in 2024–2026, ranked by latest estimate
SELECT entry_id, name, sources, sector, municipality, mpi_status,
       display_cost_m, display_cost_source, latest_through
FROM directory_entries
WHERE is_public = 1 AND latest_through >= '2024-01-01'
ORDER BY display_cost_m DESC
LIMIT 20;

-- 3. Same-quarter differences in the final inventory issue (2025Q3)
SELECT inventory_name, inventory_m, fiscal_m, difference_m, report, page, source_row
FROM mpi_comparisons
WHERE issue = '2025Q3' AND difference_m <> 0
ORDER BY abs(difference_m) DESC;
```

## Verification

Run `python -B inventory/verify.py` (or `python -B verify.py`) from the repository root with Python 3.11 or later. It rebuilds the database and unified directory in memory, checks all partitions and counts independently in Python, and compares `combined.sqlite`, `directory.csv`, `comparisons.csv` and `series.js` byte for byte. Pass `--build` to regenerate those outputs after editing `links.csv`.

The optional `python -B inventory/extract.py <workbook-dir>` step uses only the Python 3.11+ standard library (pure-Python `.xls` BIFF8 and `.xlsx` OOXML readers) and re-verifies archived provincial workbooks against their SHA-256 digests and `observations.csv`. Pass `--subset` to verify only the workbooks present in `<workbook-dir>`.

The extract normalizes embedded Excel line breaks to spaces and prints the date-formatted completion cell for project 4629 in Q3 2025 as 2027-02-01. For inventory-only entries, a zero in the directory’s is_public field means no positive flag was observed. Check the observation-level public field to distinguish an explicit zero from missing data.
