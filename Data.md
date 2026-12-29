# Reading and rebuilding the ledger

All money columns are in millions of nominal Canadian dollars. The input files describe the provincial tables. The project identifiers, joins, reconciliations and watchlists are my calculations.

## Directory conventions

Each record shows the last estimate in the selected scope. Change compares that figure with the first available estimate for the entry. The directory groups the two transportation headings together and combines the two residual categories under Other. When a project appears under adjusted timelines, the sector filter follows its most recent specific heading. The project record and export retain the original classification.

For example, [Site C in Budget 2018](https://jaysonhoran.github.io/bc-capital-ledger/#bc-4f98c47fd1?at=B2018) opens at a particular observation. The report slider changes the permanent link as it moves. Filters are reflected in the directory URL. Exporting a filtered list includes all its pages.

## What the source records preserve

The [source register](data/reports.csv) records the title, URL, publication date, cost cutoff, PDF pages, notes, SHA-256 digest and total estimate for every edition used. A month-only publication date reflects the precision of the source. PDF pages start with the cover as page 1. Follow the links in [chronology](data/ledger.sqlite) to see the original typography and footnotes.

- **B** denotes an annual budget. **U** is the September 2017 budget update. **Y** identifies the annual review by March year end. **Q** is an interim report, with a final B for the second quarter or fall update.
- The 44 cutoffs run from December 2015 through September 2026. The 2017 update occupies the June 2017 position. In 2020 the July economic update lacks this table. The September quarterly report covers June. For 2020, 2024 and 2026 the fall update occupies the second-quarter position. The register identifies the exact copies used. It cannot reconstruct earlier versions of a PDF replaced at the same URL.
- Each source directory includes a report list, a CSV of project and control rows, extraction notes and a separate parser. They normalize wrapped lines, typography, footnote markers and numeric cells. The original PDFs remain with the publishers. Use the extractors and the recorded hashes to check a copy.
- The table title and sector determine coverage. Power and the other self-supported entries are included alongside taxpayer-supported entries. The threshold for new approvals changed in 2026. A project can continue to appear under an earlier threshold.

## Tables and keys

[ledger.sqlite](data/ledger.sqlite) can be queried without an extension. The CSV files use UTF-8 with a header. See [examples.sql](examples.sql) for complete queries.

| Table | One row represents | Fields to use |
| --- | --- | --- |
| [reports](data/reports.csv) | One published document | Unique `report`, `published` and `through`. Order by `through`. |
| [observations](data/observations.csv) | One project line in one report | Unique pair `report, project`. `label` follows the ledger, `raw` the cleaned source. `sector` can change. `page` links to the original table. |
| chronology | One observation with report metadata | SQLite view. Includes both dates and the full PDF link in `evidence`. |
| [revisions](data/revisions.csv) | One nonzero change in estimated total across adjacent tables | `earlier, later, project`, the two estimates, signed movement, finish fields and page URLs. |
| [bridges](data/bridges.csv) | One pair of adjacent reports for one measure | `opening + revisions + added + removed + residual = closing`. Removals and decreases have a minus sign. Count of numeric pairs in `matches`. |
| [comparisons](data/comparisons.csv) | One path through the reports | Sum of movements over the selected intervals. Annual budgets exclude the 2017 update. |
| [watchlist](data/watchlist.csv) | One ranked place | `rule, position`, project and the ranking score in millions. |
| [backtest](data/backtest.csv) | One rule and one historical interval | `movement` and `captured` sum absolute revisions. `delays` and `flagged` count changes to a later year. [Scoring protocol](forecast/README.md) |
| [spending](spending/annual.csv) | One line of the separate annual capital spending table | `year_end, support, line`. [How to avoid double counting](spending/README.md) |

An observation’s `finish` is text. Use a single four-digit year for schedule comparisons. Check the source for phased dates. The seven money fields are cost to date (`spent`), estimated cost remaining (`remaining`), anticipated cost (`total`), internal sources or borrowing (`internal`), public-private partnership liabilities (`p3`), federal funding (`federal`) and other contributions (`other`). An explicit undetermined contribution stays null. A dash in a fully allocated financing row contributes zero. See the notes for [annual](source/annual/notes.md), [year-end](source/yearend/notes.md) and [interim](source/interim/notes.md) tables.

The [100 explanatory notes](data/evidence.csv) are selected paraphrases linked by report, project and PDF page. The note may appear after the first table to show a change. Where a report gives no cause, the arithmetic alone cannot establish one. Project histories also cannot establish a first public announcement, actual opening, cancellation or final settlement from the last entry. A separate date for each such event would require a different source series.

## How the controls work

For each observation and control row compare cost to date plus remaining cost with total cost, then the sum of financing columns with that same total. Recalculate the sector, taxpayer-supported, self-supported and provincial controls. The [exceptions](exceptions.csv) retain discrepancies and unresolved funding. One discrepancy can appear at multiple levels, so do not sum the exception amounts.

For each measure a matched row needs a number on both sides. If a contribution becomes known it enters that measure, even if the project was already present. The residual is the change in the gap between the printed total and the sum of disclosed project amounts. A zero residual cannot validate an identity.

An absence from a table breaks the run. For instance, Waneta Dam appears in the March and September 2016 tables but is absent from the intervening June table. The ledger records a $345 million exit and re-entry. It assigns no revision across that gap. This gives 329 uninterrupted runs for 328 identities. Project charts place the reported observations in sequence at equal spacing.

## Change a match without changing the edition

The [crosswalk](data/matches.csv) maps report, physical page and cleaned name to a ledger label. Project IDs use the first ten hexadecimal characters of the SHA-256 digest of that label, prefixed with `bc-`. The builder rejects duplicate labels in one report and checks for ID collisions. Retain the label to preserve the ID across new reports.

1. Make a working copy. Change only the last field in the crosswalk for the reports in question. To test a split, give one side a different label. Keep the original observation intact.
2. Run the following from that copy. It reads the edited crosswalk and prints the summary without overwriting any files.

```sh
python -B -c "import ledger as l; seq,s,h,t=l.inputs(); print(*l.summary(seq,h,t),sep=chr(10))"
```

3. For one-to-many choices use the [grouping code](sensitivity/run.py) instead. It checks that no amount is reused. The [matching guide](Matching.md) explains the historical judgments and a second classification exercise.

To rebuild the original derived files, use `python -B ledger.py --build` in a copy, then `python -B verify.py`. Rebuilding replaces generated files. Tests for the released edition intentionally check its original figures and selections. The [HTML paper](Capital-Ledger.html) prints on letter paper. [brief.py](brief.py) generates the separate brief with ReportLab, Georgia and Segoe UI.
