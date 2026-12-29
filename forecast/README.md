# Which five projects would you review?

Suppose you have time to review five projects before the next provincial report. Would you see more of the change in reported costs by looking at the projects with the most money left to spend, the largest budgets, or the biggest recent revisions?

The [Fall 2026 lists](../data/watchlist.csv) are fixed. **The forward result is pending.** The primary comparison is Remaining against Largest. Last change provides a third benchmark. Each rule gets five places, including any that later become unscorable.

## What happened in the historical replay?

Across 42 transitions, the sum of absolute changes in comparable project estimates was **$25,197 million**. A $10 million increase and a $10 million decrease contribute $20 million together. A project can contribute in multiple periods.

| Rule | Captured ($ millions) | Share of all dollars | Average share per active interval | Later completion years caught | Unscorable picks |
| --- | ---: | ---: | ---: | ---: | ---: |
| Remaining | 15,351 | 60.92% | 15.06% | 8 of 209 | 1 of 210 |
| Largest | 14,711 | 58.38% | 14.02% | 8 of 209 | 2 of 210 |
| Last change | 370 | 1.47% | 8.04% | 10 of 209 | 20 of 210 |

Remaining beat Largest twice, tied 37 times and lost three times. It caught **nothing in 31 of the 41 intervals with movement**. Two intervals alone accounted for $10,459 million of movement, from the second quarterly report of 2020/21 to Budget 2021 and from the March to June 2026 tables. Large revisions explain why the pooled result looks so much better than the result for an average interval. One interval had zero movement and drops out of the average.

The [replay](../data/backtest.csv) orders 44 reports by the **costs incurred through** date. The first supplies a prior observation. March 31 year-end tables can appear months later. For example, both the March and June 2026 tables have September publication dates and the [source register](../data/reports.csv) gives only a month for the March table. The ordering cannot establish what a reviewer knew on any particular day. Project identities have also been reviewed retrospectively. This history motivates the comparison and supplies no independent test of the rules.

## Forward protocol

1. **Start with the [Fall 2026 Economic & Fiscal Update](https://www2.gov.bc.ca/assets/gov/british-columbians-our-governments/government-finances/quarterly-reports/fall-2026-economic-fiscal-update.pdf#page=26)**, published December 16, 2026 with costs through September 30. Use rows with numeric total and remaining costs. Rank by remaining costs, total costs or absolute change in total from the preceding June table, respectively. For Last change, an exact source-label match with a numeric prior total is required for a nonzero score. Break ties by source label and then ledger label in ascending order. The lists cover 13 distinct projects. The scorer checks the original list against its SHA-256 digest after normalizing line endings and removing any UTF-8 byte order mark.
2. **Use the first subsequent eligible release in publication order.** It must be an official B.C. province-wide major capital projects table covering both taxpayer-supported and self-supported projects, with a later cost cutoff and comparable project-level total estimates. Use the first published version. Keep a dated record of any intervening reports and the reason each fails the criteria. Document later corrections separately.
3. **Reconcile the complete new table before scoring.** Retain all project rows, including new projects and rows with undisclosed costs. Exclude headers and subtotals. Count the rows independently and reconcile to printed totals, disclosing any residual. Match to the [baseline](../data/observations.csv) by project identity. Record source pages and evidence for changed names. Give new IDs to unresolved identities and to new units after splits or mergers without a comparable predecessor. Keep the original PDF, its digest, the crosswalk and the reconciliation with the result.
4. **Score every rule on the same set of comparable pairs.** A pair needs a single project identity and numeric totals on both sides. The primary score sums absolute changes in estimated total cost on selected pairs in nominal Canadian dollars, measured in whole millions. The largest sum wins, with ties retained. Divide by movement across all pairs for the coverage share. Report every addition, disappearance and missing total. An unavailable selection gets no replacement. A project leaving the table gives no evidence of a zero cost or a completion date.
5. **Report schedule changes separately.** Among comparable pairs with two single four-digit years, count projects where the new year is later and how many each list caught. Show counts of eligible year pairs too. Neither schedule results nor rounded percentages break dollar ties. Shares with zero denominators are undefined. A revised estimate can reflect scope, financing or reporting changes. These measures cannot establish waste, a final overrun or an actual delay.

## Reproduce or score

From the repository root, use Python 3.10 or newer with the standard library.

```sh
python -B forecast/tests.py
```

This independently ranks each historical list, checks all 126 scores and 15 frozen positions, and exercises exits, missing values, offsets, unknown years, duplicates and zero denominators.

Keep the original release data unchanged. Prepare a separate UTF-8 CSV with the following columns. Additional columns are allowed.

| Column | Contents |
| --- | --- |
| `report` | One new report code for the whole file |
| `project` | Unique ledger ID, reused only for the same project |
| `raw` | Project label in the new table |
| `total` | Whole millions without separators, blank if unavailable |
| `finish` | Completion year or the source's unresolved wording |
| `page` | One-based physical PDF page |

Supply the two dates in YYYY-MM-DD format. Substitute the official PDF URL and independently counted number of project rows.

```sh
python -B forecast/score.py next.csv --through YYYY-MM-DD --published YYYY-MM-DD --url "https://..." --count N > result.json
```

The output includes the source, input digests, each rule's score, every project pair and every exclusion. The program checks dates, counts, IDs and data formats. Source eligibility, comparability and the reconciliation require inspection of the report.
