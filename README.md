# B.C. Capital Ledger

**[Explore the ledger](https://jaysonhoran.github.io/bc-capital-ledger/) · [Paper](Capital-Ledger.pdf) · [One-page brief](Brief.pdf) · [Download the archive](https://github.com/JaysonHoran/bc-capital-ledger/releases/tag/v2.1.0)**

Independent research by [Jayson M.S. Horan](https://jaysonhoran.github.io/)

The [project directory](https://jaysonhoran.github.io/bc-capital-ledger/#projects) searches 2,314 entries across both sources. Each of 202 direct matches appears once with links to both histories. Related phases, programs and contracts remain separate. The 39,971 records count appearances in individual publications.

The [financial reports](https://jaysonhoran.github.io/bc-capital-ledger/#fiscal) cover 328 entries in 44 publications from 2016 through 2026.

The [Major Projects Inventory](https://jaysonhoran.github.io/bc-capital-ledger/#inventory) adds 34,729 observations of public and private construction across 36 quarterly workbooks. Search 2,188 inventory IDs by name or location, filter by [public funding](https://jaysonhoran.github.io/bc-capital-ledger/#inventory?fund=public) and follow links to 235 fiscal entries. [Coverage and matching](inventory/README.md) documents three missing quarters and identifies contracts and phases separately.

- [Compare the sources](https://jaysonhoran.github.io/bc-capital-ledger/#overlap) or [download the combined database](inventory/combined.sqlite).
- [Browse the latest report](https://jaysonhoran.github.io/bc-capital-ledger/#projects?report=Q2026B) or [choose a publication](https://jaysonhoran.github.io/bc-capital-ledger/#reports).
- [Compare two reports](https://jaysonhoran.github.io/bc-capital-ledger/#compare) by cost or financing source.
- [Download the data](https://jaysonhoran.github.io/bc-capital-ledger/#data) or [read the research](https://jaysonhoran.github.io/bc-capital-ledger/#analysis).

## Research findings

Between Budget 2016 and Budget 2026, the total on the province’s list rose from $26.854 billion to $84.725 billion. I matched the entries in each successive report. Revisions to continuing estimates explain **$16.948 billion** of the $57.871 billion increase. Additions less removals explain the other $40.923 billion.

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

Extract the [current release](https://github.com/JaysonHoran/bc-capital-ledger/releases/tag/v2.1.0) and open `index.html` to use the ledger offline. Source links need an internet connection. To check the data and calculations, run this command from the extracted directory with Python 3.11 or later.

```sh
python -B verify.py
```

This uses only the standard library. It rebuilds the six core data tables, the revision register and browser data, compares SQLite records, checks financial identities and subtotals, tests the matching alternatives and scoring rules, and runs [seven SQL examples](examples.sql). A second calculation replaces the intermediate revisions in each uninterrupted project history with the difference between its first and last estimates.

The [database](data/ledger.sqlite) includes a `chronology` view with links to original pages. To inspect [the 5,242 observations](data/observations.csv) or change a match, see the [data guide](Data.md). The [annual](source/annual/notes.md), [interim](source/interim/notes.md) and [year-end](source/yearend/notes.md) instructions cover retrieving and re-extracting the PDFs. The offline checks start with the saved extracts. They cannot establish the accuracy of every transcription or identity decision.

## Citation and corrections

Jayson M.S. Horan. *B.C. Capital Ledger*. Version 1.0.0, December 2026. [Edition, paper, code and data](https://github.com/JaysonHoran/bc-capital-ledger/releases/tag/v1.0.0).

The provincial tables and reports are the work of the Province of British Columbia. The links identify the original publishers. This independent analysis is unaffiliated with the Province and the Board of Trade.

[Corrections and release history](Changes.md) · [Report a correction](https://github.com/JaysonHoran/bc-capital-ledger/issues) · [Accounting and information systems portfolio](https://jaysonhoran.github.io/)
