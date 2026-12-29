# B.C. Major Projects Inventory & Unified Directory

[Unified directory](https://jaysonhoran.github.io/bc-capital-ledger/#projects) · [Public funding](https://jaysonhoran.github.io/bc-capital-ledger/#projects?funding=public) · [Final inventory quarter](https://jaysonhoran.github.io/bc-capital-ledger/#inventory?issue=2025Q3) · [Compare estimates](https://jaysonhoran.github.io/bc-capital-ledger/#overlap)

The Province of British Columbia's [Major Projects Inventory](issues.csv) covered private and public construction. Its reporting thresholds were $15 million across B.C. and $20 million in the Lower Mainland–Vancouver area. The [last issue](https://web.archive.org/web/20260609062852/https://www2.gov.bc.ca/gov/content/employment-business/economic-development/industry/bc-major-projects-inventory) was Q3 2025.

## Coverage

The combined database includes [financial reports from 2006–2015](../history/README.md). The two provincial share fields in the unified view are in CAD millions. They remain separate from full project costs. The inventory coverage below is unchanged.

This extract covers 36 of the 39 quarters from Q1 2016 through Q3 2025. The Q2 2024, Q3 2024 and Q1 2025 workbooks are missing. The inventory contains proposals, suspended work, construction and completions. A project can disappear between releases. No estimates or statuses are carried forward.

The 34,729 raw records represent 2,188 distinct provincial inventory IDs. Of those, 805 carried a public funding flag in at least one issue.

- [Issues](issues.csv) identifies each Province of British Columbia workbook by archived URL, SHA-256, full worksheet name, counts and calendar quarter end.
- [Observations](observations.csv) gives one row per issue and provincial ID. The source row counts from 1, including the Excel header. The extract preserves source labels apart from whitespace and numeric prefixes on regions.
- Estimated costs are nominal CAD millions for the entire project. A blank means missing (often when a project is proposed or placed on hold). Start and finish follow the standardized workbook fields and can be forecasts. Entries need not have been updated during the issue quarter.
- Funding indicators are 1 for yes, 0 for no and blank for unavailable. The four separate government or public organization fields begin in Q2 2018 and can overlap. A flag gives no dollar allocation. A project can have private co-financing.
- The province-wide sheet controls inclusion. The eight regional sheets reproduce its ID list with two exceptions: Q2 2017 Cariboo adds 3784 (Kelly Road Secondary School Replacement), and Q3 2017 regional sheets duplicate 3822. Neither extra row is counted.

## Cross-references and unified directory

[Project links](links.csv) records **262 editorial cross-references** touching **245 financial histories** and **245 inventory IDs**:

- **207 `project` links:** 1-to-1 primary matches identifying the same named undertaking across both sources using names, location, institution, phase, route and cost history.
- **14 `duplicate_id` links:** Earlier or overlapping provincial MPI IDs assigned to the same physical project as a primary `project` link (covering 12 projects where the province duplicated or reassigned IDs — for example, Kootenay Lake Ferry `4078`/`4937`, Abbotsford LTC `4612`/`4789`, Delta LTC `4614`/`4790`, Richmond LTC `4613`/`4796`, École La Vallée `4627`/`4650`/`4861`, Red Fish `3706`/`4236`, BC Children's Complex Care `4475`/`4645`, George Pringle/Westside `4281`/`4544`, Pexsisen/West Langford `4111`/`4227`, New East Side `4648`/`4658`, VGH OR Phase 1 `3762`/`4238`, and UBCO ICI / x̌əl sic snpax̌nwixʷtn `4101`/`4199`/`4608`).
- **41 `related` links:** Related contracts, phases, site acquisitions or sequential proposals (such as P3 and direct-procurement contracts for the same hospital, Burnaby Hospital phases, Smith Middle/Secondary, and the George Massey / Fraser River Tunnel proposals). Each row carries an explanatory note.

[Paired observations](comparisons.csv) joins only the 207 primary `project` links where an inventory quarter ends on a financial report's spending cutoff. There are **2,059 pairs** across **206 projects** (one linked project, Tsay Keh Dene, had no overlapping quarter). Of 2,044 pairs with both amounts present, 1,699 agree at published precision and 345 differ (18 in `2025Q3`). Differences reflect timing, scope or data-entry discrepancies and do not establish overruns.

## Unified database schema (`combined.sqlite`)

[combined.sqlite](combined.sqlite) retains every original financial ledger table unchanged, adds the three raw inventory tables (`mpi_issues`, `mpi_observations`, `mpi_links`) and `mpi_comparisons`, and adds a unified directory layer:

| Object | Type | Rows | Purpose |
| --- | --- | ---: | --- |
| `directory_entries` | Table | 2,339 | One row per unified directory entry (connected components of `mpi_links`, plus unlinked financial entries and unlinked MPI IDs). Also exported as [directory.csv](directory.csv). |
| `directory_members` | Table | 2,601 | Complete 1-to-1 partition mapping all 413 financial histories and all 2,188 MPI IDs to their `entry_id` and role (`primary`, `duplicate_id`, `related`). |
| `unified_observations` | View | 41,813 | All 7,084 financial rows and 34,729 inventory rows under uniform columns with explicit `source` (`financial` or `inventory`), `entry_id` and direct source URLs. |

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

The optional `python -B inventory/extract.py` step requires openpyxl 3.1 and re-verifies the 36 archived provincial workbooks against their SHA-256 digests and `observations.csv`.
