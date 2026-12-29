-- Run against data/ledger.sqlite. All money columns are nominal CAD millions.
-- 1. Rebuild the revisions directly from the observed rows, without the matches count
-- in bridges or the summary in comparisons. Only adjacent reports can contribute.
WITH ordered AS (
    SELECT report, lag(report) OVER (ORDER BY through) AS prior
    FROM reports
    WHERE through <= (SELECT through FROM reports WHERE report = 'B2026')
), delta AS (
    SELECT b.total - a.total AS d
    FROM ordered o
    JOIN observations b ON b.report = o.report
    JOIN observations a ON a.report = o.prior AND a.project = b.project
)
SELECT sum(max(d,0)) AS increases, sum(min(d,0)) AS decreases, sum(d) AS net
FROM delta;

-- 2. Which continuing lines contributed the most through Budget 2026?
SELECT v.project, v.label, sum(movement) AS revision
FROM revisions v JOIN reports r ON r.report = v.later
WHERE r.through <= (SELECT through FROM reports WHERE report = 'B2026')
GROUP BY v.project, v.label
ORDER BY revision DESC, v.project LIMIT 5;

-- 3. Compare the financing mix with estimated cost for two transportation projects.
SELECT report, sum(internal) AS internal, sum(p3) AS p3,
       sum(federal) AS federal, sum(other) AS other, sum(total) AS total
FROM chronology
WHERE project IN ('bc-5183eabe82','bc-912749686b')
  AND report IN ('B2024','Q2024','Q2024B')
GROUP BY report, through
ORDER BY through;

-- 4. Follow one hospital through the two reports with a disputed prior amount.
SELECT report, raw, internal, other, total, evidence
FROM chronology WHERE project = 'bc-f5791d8c83' AND report IN ('Q2025B','B2026')
ORDER BY through;

-- 5. Check that all seven measures close each period after retaining any residual.
-- Both inputs and the residual are signed. A successful test returns no rows.
SELECT earlier, later, measure, opening, closing
FROM bridges
WHERE closing IS NOT (opening + revisions + added + removed + residual)
   OR revisions IS NOT (increases + decreases);

-- 6. Compare dollar coverage and frequency of a miss. Exclude zero-movement intervals.
SELECT rule, count(*) AS active, sum(captured=0) AS missed,
       round(100.0*sum(captured)/sum(movement),2) AS dollar_pct,
       round(avg(100.0*captured/movement),2) AS mean_pct
FROM backtest WHERE movement>0 GROUP BY rule ORDER BY dollar_pct DESC;

-- 7. Compare recorded annual capital spending with the budget in the same review.
-- Use one aggregate per year and exclude the lines that compose it.
SELECT year_end, budget, actual, variance, round(100.0*actual/budget,1) AS spent_pct
FROM spending WHERE support='both' ORDER BY year_end;
