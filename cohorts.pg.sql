-- PostgreSQL. Temporary tables live only in this connection.
CREATE TEMP TABLE milestones AS
WITH visits AS (
    SELECT DISTINCT buyer, day FROM lines
    WHERE buyer IS NOT NULL AND qty > 0 AND price > 0
      AND invoice NOT LIKE 'C%' AND day < DATE '2011-12-01'
), ordered AS (
    SELECT buyer, day, lead(day) OVER w AS next_day,
           row_number() OVER w AS visit_no
    FROM visits WINDOW w AS (PARTITION BY buyer ORDER BY day)
)
SELECT buyer, to_char(day, 'YYYY-MM') AS cohort, day AS first_day,
       next_day - day AS gap
FROM ordered WHERE visit_no = 1;
CREATE UNIQUE INDEX ON milestones(buyer);
ANALYZE milestones;

-- Each horizon can use all eligible customers or the same 90-day panel.
CREATE TEMP VIEW comparison AS
WITH eligible AS (
    SELECT cohort, days, gap, panel
    FROM milestones CROSS JOIN generate_series(30,90,30) AS t(days)
    CROSS JOIN (VALUES ('fixed'),('available')) AS samples(panel)
    WHERE first_day + CASE WHEN panel='fixed' THEN 90 ELSE days END <= DATE '2011-11-30'
)
SELECT panel, coalesce(cohort,'All') AS cohort, days, count(*) AS n,
       count(*) FILTER (WHERE gap <= days) AS returns,
       count(*) FILTER (WHERE gap > days-30 AND gap <= days) AS incremental,
       count(*) FILTER (WHERE gap BETWEEN 1 AND 30) AS bin1,
       count(*) FILTER (WHERE days>=60 AND gap BETWEEN 31 AND 60) AS bin2,
       count(*) FILTER (WHERE days>=90 AND gap BETWEEN 61 AND 90) AS bin3,
       round(100.0 * count(*) FILTER (WHERE gap <= days) / count(*),2) AS pct
FROM eligible GROUP BY GROUPING SETS ((panel,cohort,days),(panel,days));

DO $$
BEGIN
 IF (SELECT count(*) FROM milestones) <> 4297 OR
    NOT EXISTS (SELECT FROM comparison WHERE panel='fixed' AND cohort='All'
                AND days=90 AND n=3324 AND returns=1506) OR
    EXISTS (SELECT FROM (SELECT *,sum(incremental) OVER
             (PARTITION BY cohort ORDER BY days) AS running
             FROM comparison WHERE panel='fixed') t WHERE running <> returns)
 THEN RAISE EXCEPTION 'Unexpected customer coverage or inconsistent intervals';
 END IF;
END $$;

