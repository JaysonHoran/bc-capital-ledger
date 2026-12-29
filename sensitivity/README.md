# What counts as the same project?

The ledger tracks published lines. A hospital can move from one line to two when contracts are awarded. What happens if we follow the hospital through that split? What if we also group site preparation and construction on the same road?

The table gives cumulative signed revisions since Budget 2016, in nominal CAD millions. Each comparison uses all successive reports in order of the cost cutoff.

| Last report | Reports | Published lines | Lowest | Highest | Distinct results |
| --- | ---: | ---: | ---: | ---: | ---: |
| Budget 2026 | 41 | 16,948 | 16,930 | 19,499 | 8 |
| Fall 2026 | 44 | 21,538 | 21,520 | 24,089 | 8 |

These are the exact extremes **for four classification choices**. The amounts measure changes in published estimates. They cannot establish the change in price for fixed work or the final cost overrun. The set is discrete. Most values between the extremes are impossible under these four choices.

## Four decisions

A letter in the map joins the lines for that case throughout the study. A dash preserves the ledger identities. Each link in [the evidence register](links.csv) includes the original report, wording, page, estimated total and explanatory note.

| Key | Reporting change | Earlier | Later | Effect on net revisions |
| --- | --- | ---: | ---: | ---: |
| P | [Penticton Regional Hospital tower](https://www2.gov.bc.ca/assets/gov/british-columbians-our-governments/government-finances/quarterly-reports/2016-17-q1-report.pdf#page=17), Y2016 to Q2016 | 325 | 80 + 232 | −13 |
| A | [Abbotsford courthouse](https://www2.gov.bc.ca/assets/gov/british-columbians-our-governments/government-finances/quarterly-reports/2018-19-q1-report.pdf#page=18), Y2018 to Q2018 | 157 | 18 + 134 | −5 |
| R | [Royal Inland Hospital tower](https://www.bcbudget.gov.bc.ca/2019/pdf/2019_Budget_and_Fiscal_Plan.pdf#page=56), Q2018B to B2019 | 417 | 129 + 288 | 0 |
| H | [Highway 1 site preparation](https://www.bcbudget.gov.bc.ca/2024/pdf/2024_Budget_and_Fiscal_Plan.pdf#page=61) and [Mount Lehman Road to Highway 11](https://www2.gov.bc.ca/assets/gov/british-columbians-our-governments/government-finances/financial-economic-review/financial-economic-review-2024.pdf#page=56), B2024 to Y2024 | 100 | 2,651 | +2,551 |

**I would use `PAR-` for project-level analysis.** The first two provincial notes expressly describe the reductions. The third describes a direct procurement and public-private partnership split. Its combined total stayed at $417 million. Keeping both components together preserves that history without assigning the whole earlier amount to either contract.

The highway comparison is different. The earlier figure covers only site preparation. B.C. includes the wider work among the [additions to the table](https://www2.gov.bc.ca/assets/gov/british-columbians-our-governments/government-finances/quarterly-reports/2024-25-q1-report.pdf#page=22). Grouping the corridor is useful for measuring the change in commitments on the same stretch of road. It would be misleading to describe $2,551 million as an increase in the cost of site preparation.

## Why the bounds are attainable

For each pair of consecutive reports, take the sum of later estimates less earlier estimates over identities present with an amount in both. Add the signed differences across all pairs. Denote the ledger result by R.

Each of the four choices uses a disjoint set of identities. Before a split there is one parent. After it there are two contracts, always listed together when present. The check in [run.py](run.py) verifies this condition in the data. On later comparisons the change in the sum of both contracts equals the sum of their changes. When both enter or leave together, neither method records a revision on that step. Only the transition from parent to contracts changes R. The highway choice has the same property with one successor.

Consequently the result is R − 13P − 5A + 0Rₛ + 2,551H, where the four indicators are zero or one and Rₛ denotes the Royal Inland choice. For a shorter history, omit any term whose transition has yet to occur.

Every indicator can be set independently. Taking the negative terms and dropping the positive term yields the minimum, witnessed by `PAR-`. Taking the positive term and dropping the negative terms yields the maximum, witnessed by `--RH`. The Royal Inland choice leaves both endpoints unchanged. The three nonzero choices produce eight distinct sums. This argument would need revision if two choices competed for the same amounts.

## Reproduce the result

Run `python -B run.py` from this folder with Python 3.11 or later. The script reads the two public tables in the adjacent data folder. It builds all 16 assignments, recomputes every transition, checks the formula for every prefix of the history and verifies both witnesses. It also checks the published CSV outputs byte for byte. Use `--write` to regenerate them after a source review.

[All 688 comparisons](maps.csv) give signed net revisions, additions, signed removals and the change in the gap between printed totals and row sums. Together these reconcile the change in the published aggregate. [Ranges by endpoint](ranges.csv) gives both attaining maps for each of 43 ending dates. Earlier prefixes may have identical results because some decisions have yet to arise.
