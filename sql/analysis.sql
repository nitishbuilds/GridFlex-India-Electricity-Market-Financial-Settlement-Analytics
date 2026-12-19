-- How did each partial publication change the preceding amount?
CREATE TEMP VIEW history AS
SELECT *, net_inr-lag(net_inr) OVER seq AS step_inr,
       lead(posted) OVER seq AS next_posted,
       row_number() OVER (PARTITION BY state,week ORDER BY vintage DESC) AS recency
FROM versions WINDOW seq AS (PARTITION BY state,week ORDER BY vintage);

-- Do daily legs roll up to the original? Compute the latest position independently.
CREATE TEMP VIEW audit AS
WITH totals AS (
 SELECT state,week,count(*) AS days,sum(net_p)/100 AS daily_inr,
 sum(debit_p)/100 AS payable,sum(credit_p)/100 AS receivable,sum(adjustment_p)/100 AS adjustment
 FROM operations GROUP BY state,week
), bridge AS (
 SELECT state,week,max(net_inr) FILTER(WHERE vintage=0) AS original,
 max(net_inr) FILTER(WHERE recency=1) AS latest,count(*)-1 AS revisions,
 max(posted)-min(posted) AS lag_days,sum(coalesce(step_inr,0)) AS steps
 FROM history GROUP BY state,week
)
SELECT state,week,days,payable,receivable,adjustment,daily_inr,original,latest,
 daily_inr-original AS difference, latest-original AS change_inr,revisions,lag_days,steps,
 -- A zero is neither payable nor receivable. Count strict sign changes only.
 CASE WHEN original>0 AND latest<0 THEN 'To receivable'
      WHEN original<0 AND latest>0 THEN 'To payable'
      WHEN revisions>0 THEN 'Revised without reversal'
      ELSE 'Unrevised' END AS revision_status,
 state || '  /  ' || to_char(week,'DD Mon YYYY') AS balance,
 CASE WHEN abs(daily_inr-original)>1.605 THEN 'Review'
      WHEN daily_inr=original THEN 'Exact' ELSE 'Rounding' END AS control
FROM totals FULL JOIN bridge USING(state,week);

-- Separate missing matches and component failures from expected display rounding.
CREATE TEMP VIEW exceptions AS
SELECT state,week AS period,'Settlement control' AS issue,'hold' AS disposition
FROM audit WHERE days IS DISTINCT FROM 7 OR original IS NULL OR latest IS NULL
 OR abs(difference)>1.605 OR steps<>change_inr
UNION ALL
SELECT state,month,kind||' '||version||' residual '||residual,
 CASE WHEN abs(residual)<=1 THEN 'retain reported gap' ELSE 'hold' END
FROM supply WHERE residual<>0
UNION ALL
SELECT state,month,'Duplicate latest metric','hold' FROM supply WHERE version='revised'
GROUP BY state,month,kind HAVING count(*)>1;

-- Which operational dates drive each buyer's gross payable?
CREATE TEMP VIEW dispatch AS
SELECT o.state,o.day,o.week,d.month,d.weekend,schedule_mwh,actual_mwh,error_mwh,
 abs(error_mwh) AS absolute_mwh,debit_p/100.0 AS payable,credit_p/100.0 AS receivable,
 adjustment_p/100.0 AS adjustment,net_p/100.0 AS net,
 (debit_p+credit_p)/100.0 AS exposure,
 row_number() OVER cost AS cost_rank,
 -- Include a whole number of dates covering at least a fifth of each buyer's days.
 ceil(count(*) OVER (PARTITION BY state)*0.2)::int AS tail_days,
 sum(debit_p) OVER cost/nullif(sum(debit_p) OVER(PARTITION BY state),0) AS cumulative_share,
 avg(net_p/100.0) OVER(PARTITION BY state ORDER BY o.day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) AS rolling_net
FROM operations o JOIN dim_date d USING(day)
WINDOW cost AS (PARTITION BY state ORDER BY debit_p DESC,o.day);

-- Compare scale-adjusted risk at state grain, including daily dispersion.
CREATE TEMP VIEW comparison AS
WITH metrics AS (
 SELECT state,count(*) AS days,sum(schedule_mwh) AS scheduled,sum(actual_mwh) AS actual,
 sum(absolute_mwh)/sum(abs(schedule_mwh)) AS wape,avg(error_mwh) AS bias,
 avg((error_mwh>0)::int) AS over_share,avg((error_mwh<0)::int) AS under_share,
 max(absolute_mwh) AS worst_mwh,stddev_samp(error_mwh/schedule_mwh) AS dispersion,
 sum(exposure)/nullif(sum(actual_mwh),0) AS inr_mwh,sum(payable) AS payable,sum(receivable) AS receivable,
 sum(net) AS net,avg(net) AS mean_net,max(exposure) AS peak_exposure,stddev_samp(net) AS volatility,
 percentile_cont(0.95) WITHIN GROUP(ORDER BY payable) AS p95,
 sum(payable) FILTER(WHERE cost_rank<=tail_days)/nullif(sum(payable),0) AS top_share
 FROM dispatch GROUP BY state
)
SELECT *,dense_rank() OVER(ORDER BY wape) AS accuracy_rank FROM metrics;

-- Expose incomplete boundary months and avoid MoM differences against partial months.
CREATE TEMP VIEW monthly AS
WITH m AS (
 SELECT state,month,count(*) AS days,sum(net) AS net,sum(absolute_mwh)/sum(schedule_mwh) AS wape,
 count(*)=extract(day FROM month+interval '1 month - 1 day') AS complete FROM dispatch GROUP BY state,month
)
SELECT *,CASE WHEN complete AND lag(complete) OVER seq THEN net-lag(net) OVER seq END AS mom_inr
FROM m WINDOW seq AS (PARTITION BY state ORDER BY month);

-- Compare CEA revisions first. Join CERC once, after pivoting energy and peak to one row.
CREATE TEMP VIEW western AS
WITH ranked AS (
 SELECT *,row_number() OVER(PARTITION BY state,month,kind ORDER BY (version='revised') DESC) AS position,
 lag(gap) OVER(PARTITION BY state,month,kind ORDER BY version) AS prior_gap
 FROM supply
), panel AS (
 SELECT state,month,max(version) FILTER(WHERE kind='energy') AS status,
 max(need) FILTER(WHERE kind='energy') AS required_mu,max(met) FILTER(WHERE kind='energy') AS supplied_mu,
 max(gap) FILTER(WHERE kind='energy') AS shortage_mu,max(gap-prior_gap) FILTER(WHERE kind='energy') AS revision_mu,
 max(need) FILTER(WHERE kind='peak') AS peak_mw,max(met) FILTER(WHERE kind='peak') AS served_mw,
 max(gap) FILTER(WHERE kind='peak') AS unmet_mw
 FROM ranked WHERE position=1 GROUP BY state,month
)
SELECT p.*,m.import_mu,m.export_mu,m.net_import_mu,m.gross_mu,
 gross_mu/nullif(supplied_mu,0) AS intensity,
 -- Require the exact prior month and like-for-like revised energy publications.
 CASE WHEN status='revised' AND lag(status,12) OVER w='revised'
       AND lag(month,12) OVER w=(month - interval '1 year')::date
 THEN required_mu::numeric/nullif(lag(required_mu,12) OVER w,0)-1 END AS growth
FROM panel p LEFT JOIN market m USING(state,month)
WINDOW w AS (PARTITION BY state ORDER BY month);

-- The grid rate is a national observation. Expose its month for a time-only filter.
CREATE TEMP VIEW grid AS
SELECT n.*, d.month
FROM national n JOIN dim_date d USING(day);
