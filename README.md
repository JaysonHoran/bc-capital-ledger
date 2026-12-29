# B.C. Capital Ledger

**[Offline edition](https://github.com/JaysonHoran/bc-capital-ledger/releases/tag/v3.1.0) · [Explore the ledger](https://jaysonhoran.github.io/bc-capital-ledger/) · [Paper](Capital-Ledger.pdf) · [One-page brief](Brief.pdf) · [Unified database](inventory/combined.sqlite) · [Directory CSV](inventory/directory.csv)**

Independent research by [Jayson M.S. Horan](https://jaysonhoran.github.io/)

The [unified project directory](https://jaysonhoran.github.io/bc-capital-ledger/#projects) searches **3,760 entries** across both Province of British Columbia primary series from 2006 through 2026, with filters for source, funding level, sector, region, construction status, cost band and reporting period. Underlying figures from both sources are preserved unchanged and labelled by source.

- **Financial reports:** 413 histories and 7,084 observations across 85 provincial publications from 2006 through 2026 ([2006–2015](history/README.md) and [2016–2026](Data.md)). The first seven reports (Budget 2006 – Q1 2007/08) list B.C.’s provincial share only and remain separate from full project costs.
- **Major Projects Inventory:** 3,709 raw inventory IDs and 71,674 observations of public and private construction across 76 quarterly workbooks from Q1 2006 through Q3 2025 (all 40 quarters from 2006–2015 and 36 of 39 quarters from 2016–2025; Q2 2024, Q3 2024 and Q1 2025 are missing from this collection, and Q3 2025 was the final issue). Earlier spreadsheets omit project categories (before Q3 2011) and funding flags (`Public` begins Q2 2012; separate government levels begin Q2 2018).
- **Crosswalk & unified layer:** [links.csv](inventory/links.csv) records 362 cross-references touching 342 financial histories and 309 inventory IDs (253 direct `project` matches, 15 `duplicate_id` matches where B.C. assigned multiple MPI IDs to one project, and 94 `related` links for split contracts, phases and sequential proposals). Connected records share one unified entry in [combined.sqlite](inventory/combined.sqlite) (`directory_entries`, `directory_members` and the 78,758-row `unified_observations` view) and open in a single side-by-side project view without artificially summing raw figures.

- [Download the unified database](inventory/combined.sqlite) or [directory CSV](inventory/directory.csv).
- [Browse publications](https://jaysonhoran.github.io/bc-capital-ledger/#reports) (85 financial reports and 76 inventory workbooks).
- [Compare two financial reports from 2016–2026](https://jaysonhoran.github.io/bc-capital-ledger/#compare) by cost or financing source.
- [Read the research](https://jaysonhoran.github.io/bc-capital-ledger/#analysis) or [inspect coverage and methods](inventory/README.md).

## Research findings

Between Budget 2016 and Budget 2026, the total on the province’s financial list rose from $26.854 billion to $84.725 billion. I matched the entries in each successive report. Revisions to continuing estimates explain **$16.948 billion** of the $57.871 billion increase. Additions less removals explain the other $40.923 billion.

Compare just the two budgets and only six entries match. Follow every report and a project can enter the list, go up in cost and leave again, all before the second budget.

| Starting at Budget 2016 | Reports | Net revisions | Entries less exits | Closing total |
| --- | ---: | ---: | ---: | ---: |
| Two endpoints only | 2 | 8,361 | 49,510 | 84,725 |
| Annual budgets through 2026 | 11 | 17,039 | 40,832 | 84,725 |
| All reports through Budget 2026 | 41 | 16,948 | 40,923 | 84,725 |
| Through September’s first quarterly report | 43 | 21,490 | 43,269 | 91,613 |
| Through the December 2026 update | 44 | 21,538 | 40,891 | 89,283 |

Nominal CAD millions. [Underlying calculations](data/comparisons.csv) · [44 provincial reports and source pages](data/reports.csv)

The September calculation rounds to the Greater Vancouver Board of Trade’s [$21.5 billion](https://www.boardoftrade.com/news/article/right-the-ship-b-c-s-capital-budget). I couldn’t reproduce both of its endpoint totals. Page 4 of the [paper](Capital-Ledger.pdf) sets out the difference. The amounts here measure revisions to published estimates. Scope, financing, thresholds and the work included in each estimate can change. Final overruns require other evidence.

## Check a finding

- **[Why the name matters](Matching.md)**. Matching identical titles misses $2.097 billion of net revisions through Budget 2026. Site C accounts for $1.925 billion. The [register](data/decisions.csv) links both sides of each name change.
- **[What counts as one project?](sensitivity/README.md)** Following three procurement splits reduces the estimate to $16.930 billion. Treating site preparation as the predecessor of a much wider highway project would add $2.551 billion. Try [all 16 combinations](https://jaysonhoran.github.io/bc-capital-ledger/#sensitivity).
- **[Royal Columbian Hospital](https://jaysonhoran.github.io/bc-capital-ledger/#hospital)**. The previous table and the budget explanation differ by $36 million. The figures in the two tables reconcile. [Inspect all 59 exceptions](exceptions.csv), including repeated effects at different levels.
- **[Annual spending](spending/README.md)**. B.C. spent $4.527 billion less than budgeted in 2025/26. I reconcile annual spending separately from project estimates.
- **[Which five projects would you review?](forecast/README.md)** The remaining-cost rule captured 60.92% of historical movement by dollars but nothing in 31 of 41 active intervals. The [three lists](data/watchlist.csv) for the next eligible report are fixed. The outcome is open.

## Reproduce the work

Open `index.html` to use the unified directory offline (source links need an internet connection). To verify the raw extracts, financial reconciliations, unified SQLite database, CSV exports and browser data, run:

```sh
python -B verify.py
```

This uses only the Python 3.11+ standard library. To rebuild the unified database (`inventory/combined.sqlite`), `inventory/directory.csv`, `inventory/comparisons.csv` and `inventory/series.js` after editing `inventory/links.csv`, run:

```sh
python -B inventory/verify.py --build
```

The original [fiscal database](data/ledger.sqlite) and v1 research outputs remain completely unchanged. See [Data.md](Data.md) for the fiscal tables and [inventory/README.md](inventory/README.md) for the unified schema and Major Projects Inventory methods.

## Citation and corrections

Jayson M.S. Horan. *B.C. Capital Ledger*. Version 3.1.0, December 2026. [Edition, paper, code and data](https://github.com/JaysonHoran/bc-capital-ledger/releases/tag/v3.1.0).

The provincial tables and reports are the work of the Province of British Columbia. The links identify the original publishers. This independent analysis is unaffiliated with the Province and the Board of Trade.

[Corrections and release history](Changes.md) · [Report a correction](https://github.com/JaysonHoran/bc-capital-ledger/issues) · [Accounting and information systems portfolio](https://jaysonhoran.github.io/)
