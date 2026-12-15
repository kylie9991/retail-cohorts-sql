-- Count one shopping day per customer. Multiple invoices on one day can be split orders.
CREATE TABLE visits AS
SELECT DISTINCT buyer,day FROM lines
WHERE buyer IS NOT NULL AND qty>0 AND price>0 AND invoice NOT LIKE 'C%'
AND day < '2011-12-01';
CREATE UNIQUE INDEX visits_by_buyer ON visits(buyer,day);
CREATE VIEW history AS
SELECT *,min(day) OVER(PARTITION BY buyer) AS first_day,
 lead(day) OVER(PARTITION BY buyer ORDER BY day) AS next_day
FROM visits;

-- Return within fixed cumulative windows. Denominators include only fully observed users.
CREATE VIEW repeat_rates AS
WITH windows(days) AS (VALUES(30),(60),(90)),
eligible AS (
 SELECT buyer,substr(first_day,1,7) AS cohort,days,
 CASE WHEN julianday(next_day)-julianday(first_day)<=days THEN 1 ELSE 0 END AS back
 FROM history CROSS JOIN windows
 WHERE day=first_day AND date(first_day,'+'||days||' days')<='2011-11-30'
)
SELECT cohort,days,count(*) n,sum(back) returns,round(avg(back)*100,2) pct
FROM eligible GROUP BY cohort,days
UNION ALL SELECT 'All',days,count(*),sum(back),round(avg(back)*100,2)
FROM eligible GROUP BY days;

-- A missing cell after the observation boundary is not zero retention.
CREATE VIEW retention AS
WITH RECURSIVE ages(k) AS (VALUES(0) UNION ALL SELECT k+1 FROM ages WHERE k<11),
activity AS (
 SELECT DISTINCT buyer,date(first_day,'start of month') cohort,date(day,'start of month') m
 FROM history
), sizes AS (SELECT cohort,count(*) n FROM activity WHERE cohort=m GROUP BY cohort),
counts AS (SELECT cohort,m,count(*) active FROM activity GROUP BY cohort,m)
SELECT substr(s.cohort,1,7) cohort,k,s.n,coalesce(active,0) active,
 round(100.0*coalesce(active,0)/s.n,2) pct
FROM sizes s CROSS JOIN ages
LEFT JOIN counts c ON c.cohort=s.cohort AND c.m=date(s.cohort,'+'||k||' months')
WHERE date(s.cohort,'+'||k||' months')<'2011-12-01'
ORDER BY cohort,k;
