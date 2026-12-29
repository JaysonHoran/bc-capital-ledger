# Did the province spend what it planned?

The capital spending table in each Financial and Economic Review compares one year’s budget with actual spending. Across the 11 fiscal years ending in March 2016 through March 2026, the actual amount was below the budget in every review. In 2025/26 the gap reached $4.527 billion. Of that, $4.018 billion was taxpayer-supported and $509 million was self-supported.

B.C. describes how project timing shifted spending into later years. [2026 review, PDF pages 52–53](https://www2.gov.bc.ca/assets/gov/british-columbians-our-governments/government-finances/financial-economic-review/financial-economic-review-2026.pdf#page=52)

The province’s annual capital plan and the major project schedule have different coverage. This table cannot show how much of the gap belongs to any particular project. Adding annual shortfalls together could count the same deferred work repeatedly.

## Reading [annual.csv](annual.csv)

Use the rows with `support=both` for provincial totals. Within each group, sum the detail lines **or** use its subtotal. Dollar amounts are nominal CAD millions. A printed dash in this schedule contributes zero. The budget is the one shown in each year-end comparison, including the September 2017 update for 2017/18. Year end 2016 covers 2015/16.

Keep the original actual and the next review’s comparative figure separate. The [2023 review](https://www2.gov.bc.ca/assets/gov/british-columbians-our-governments/government-finances/financial-economic-review/financial-economic-review-2023.pdf#page=49) reports $10,920 million. The [2024 review](https://www2.gov.bc.ca/assets/gov/british-columbians-our-governments/government-finances/financial-economic-review/financial-economic-review-2024.pdf#page=48) shows $10,921 million for the same year. The $1 million difference is in the taxpayer-supported subtotal.

Run `python -B spending/verify.py` from the repository root. It checks all 22 subtotals, 11 totals, variances and comparative totals. To regenerate the extract, first follow the [year-end instructions](../source/yearend/notes.md), then run `python -B spending/verify.py --pdf-dir source/yearend`. That step checks every file digest before parsing its table. Add `--out new.csv` to save a separate copy.
