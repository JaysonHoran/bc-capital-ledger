# How much does a name change matter?

A literal match on project names misses **$2.097 billion** of net revisions through Budget 2026. One change accounts for $1.925 billion of that difference. BC Hydro dropped “clean energy” from the Site C title in the same report that raised the estimate from $8.775 billion to $10.7 billion. [Budget 2018, PDF p. 55](https://www.bcbudget.gov.bc.ca/2018/bfp/2018_Budget_and_Fiscal_Plan.pdf#page=55)

Both calculations start at Budget 2016 and follow every successive report. They differ only in how they identify continuing entries. Amounts are nominal CAD millions.

| Last report | Exact source names | Ledger identities | Difference |
| --- | ---: | ---: | ---: |
| Budget 2026 | 14,851 | 16,948 | 2,097 |
| Fall 2026 | 19,449 | 21,538 | 2,089 |

A changed name can turn a revision into a removal and an addition. That changes the explanation of the movement. The printed totals stay the same.

## Reading the register

[decisions.csv](data/decisions.csv) lists 187 changes in 103 project histories, including repeated switches between long and short titles. Only 19 coincide with a change in estimated cost. Each row links to both original tables. The evidence column links to a further source where available. A later note may clarify an earlier comparison.

| Basis | Changes | Reason for keeping the identity |
| --- | ---: | --- |
| Format | 89 | The names agree after adjusting case, spacing, punctuation and ampersands. |
| Wording | 56 | The same named site or work remains recognizable despite a change in wording. |
| Explicit | 27 | A provincial source connects the two names or retains the earlier one in the title. |
| Supported | 13 | A separate description or a published revision connects the work or the amounts. |
| Inferred | 2 | A location or route identifier changes. The match requires judgment about the remaining evidence. |

The two inferred matches each contribute zero to net revisions. Rejecting them would increase both additions and removals. The other categories also involve judgment. A continuing name alone cannot establish constant scope.

## Four decisions worth checking

- **Stanley New Fountain.** The affordable rental housing qualifier disappears as the estimate rises from $69 million to $78 million. [Budget 2023](https://www.bcbudget.gov.bc.ca/2023/pdf/2023_Budget_and_Fiscal_Plan.pdf#page=62) and the [housing ministry’s year-end report](https://www.bcbudget.gov.bc.ca/Annual_Reports/2022_2023/pdf/ministry/hous.pdf#page=17) identify the same 142 units on West Cordova Street. The ministry attributes the $9 million increase to construction inflation and rising interest rates.
- **Angela Drive.** The [ministry’s annual report](https://www.bcbudget.gov.bc.ca/Annual_Reports/2024_2025/pdf/ministry/hous.pdf#page=36) uses 296 in the heading and 300 in the description of the same 328 homes. [Budget 2025](https://www.bcbudget.gov.bc.ca/2025/pdf/2025_Budget_and_Fiscal_Plan.pdf#page=52) confirms the change from $204 million to $221 million.
- **Goldstream and North Langford.** [BC Hydro’s service plan](https://www.bchydro.com/content/dam/BCHydro/customer-portal/documents/corporate/regulatory-planning-documents/service-plans/bchydro-service-plan-2026-27-2028-29.pdf#page=27) identifies the $61 million Goldstream purchase as land for a Langford substation. The March and June 2026 rows agree on the 2026 target, $54 million incurred, $7 million remaining and all four financing amounts. I infer that the same land purchase continues. Construction of the substation is a separate question.
- **Williams Lake to Lexington Road.** [Budget 2019](https://www.bcbudget.gov.bc.ca/2019/pdf/2019_Budget_and_Fiscal_Plan.pdf#page=54) prints Highway 7. The [year-end report](https://www2.gov.bc.ca/assets/gov/british-columbians-our-governments/government-finances/financial-economic-review/financial-economic-review-2019.pdf#page=41) prints Highway 97. The named endpoints, $57 million estimate and 2019 completion year agree. I kept both source labels.

## Reproduce the comparison

Run `python -B decisions.py` in the repository root with Python 3.11 or later. The script checks the register against [observations.csv](data/observations.csv), using the identities assigned in [matches.csv](data/matches.csv). It compares consecutive observations within each identity and verifies that every name change here spans adjacent reports. At each step the sum of the signed revisions in the register must equal the ledger result less the exact-name result. Use `--write` to regenerate the CSV.

The register covers changes within an identity. It cannot detect mistaken matches under an unchanged name or missed links across identities. The [separate sensitivity analysis](sensitivity/README.md) tests four decisions about splits and changes in scope.

## A second classification of seven cases

A separate AI session classified the two sets of source rows in each case without seeing the ledger labels, classifications or results. The sample included four provincial explanations alongside the tables. The cases were selected to test different kinds of judgment. Agreement on them cannot estimate the error rate in the rest of the ledger.

| Comparison | Second classification | Effect on revisions, CAD millions |
| --- | --- | ---: |
| Stanley New Fountain, B2023 to Y2023 | Probable continuation | +9 |
| Burnaby Hospital, Q2026 to Q2026B | Retain phase 1. Remove the earlier phase 2 and add the renewal separately. | 0 |
| Penticton, Y2016 to Q2016 | Group the two contracts and follow the tower | −13 |
| Angela Drive, Q2024B to B2025 | Continue through the change in street number | +17 |
| Goldstream, Y2026 to Q2026 | Probable continuation, verify the location | 0 |
| Mount Lehman, B2024 to Y2024 | Separate site preparation from construction | 0 |
| New Surrey Hospital, B2022 to Y2022 | Continue through the name change | 0 |

The second pass grouped Penticton. This gives $13 million of net revisions across the sample, compared with $26 million under the published-line convention. Both treatments reconcile the $959 million sum of the seven changes in listed value. The grouping agrees with the project-level alternative in the [sensitivity analysis](sensitivity/README.md).

For Burnaby, the [Fall Update](https://www2.gov.bc.ca/assets/gov/british-columbians-our-governments/government-finances/quarterly-reports/fall-2026-economic-fiscal-update.pdf#page=15) lists the $1,815 million removal and $210 million addition separately. Matching them would move a $1,605 million decrease into revisions. That would describe a difference in the work covered by the two estimates.
