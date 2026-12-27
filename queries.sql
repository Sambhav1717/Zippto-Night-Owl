-- SQLite. Run via analysis.py after cleaning and materializing the four tables.
-- Q1. Clean delivered orders all weeks
SELECT COUNT(*) AS delivered_orders FROM orders;
-- Q2. Ranked net GMV since launch
SELECT city, ROUND(SUM(net_gmv),2) AS net_gmv,
       RANK() OVER (ORDER BY SUM(net_gmv) DESC) AS rank
FROM orders WHERE since_launch=1
GROUP BY city ORDER BY rank;
-- Q3. Night share
SELECT ROUND(100.0*SUM(hour_band='Night')/COUNT(*),4) AS night_share_pct
FROM orders WHERE since_launch=1;
-- Q4. AOV
SELECT hour_band, ROUND(AVG(gmv),2) AS aov
FROM orders WHERE since_launch=1 GROUP BY hour_band;
-- Q5. On-time delivery
SELECT hour_band, ROUND(100.0*AVG(on_time),4) AS on_time_pct
FROM orders WHERE since_launch=1 GROUP BY hour_band;
-- Q6. Contribution margin per order with idle nights
SELECT hour_band,
  ROUND((SUM(margin)-CASE WHEN hour_band='Night' THEN
    (SELECT COALESCE(SUM(unallocated_cost),0) FROM store_nights)
    ELSE 0 END)/COUNT(*),4) AS contribution_margin_per_order
FROM orders WHERE since_launch=1 GROUP BY hour_band;
-- Q7. Most negative city night margin
SELECT city, ROUND((SUM(margin)-
 (SELECT COALESCE(SUM(s.unallocated_cost),0)
  FROM store_nights s WHERE s.city=o.city))/COUNT(*),4) AS cm_per_order
FROM orders o WHERE since_launch=1 AND hour_band='Night'
GROUP BY city ORDER BY cm_per_order ASC LIMIT 1;
-- Q8. Night repeat
WITH n AS (
 SELECT customer_id, COUNT(*) AS n FROM orders
 WHERE since_launch=1 AND hour_band='Night' GROUP BY customer_id
)
SELECT ROUND(100.0*AVG(n>=2),4) AS repeat_pct,
       COUNT(*) AS night_customers, SUM(n>=2) AS repeat_customers FROM n;
-- Q9. Refund rate
SELECT hour_band, ROUND(100.0*SUM(refund_amount)/SUM(gmv),4) AS refund_pct
FROM orders WHERE since_launch=1 GROUP BY hour_band;
-- Q10. Duplicate order IDs removed
SELECT duplicates_removed FROM audit;
-- Q11. Raw UTC timestamps
SELECT raw_utc FROM audit;
-- Q12. Experiment frequency with all assigned users in denominator
WITH per_user AS (
 SELECT a.customer_id,a.experiment_group,COUNT(o.order_id) AS n
 FROM assignment a LEFT JOIN orders o ON a.customer_id=o.customer_id
 AND o.since_launch=1 AND o.hour_band='Night'
 GROUP BY a.customer_id,a.experiment_group
), g AS (
 SELECT experiment_group,AVG(n) AS frequency FROM per_user GROUP BY experiment_group
)
SELECT ROUND(MAX(CASE WHEN experiment_group='free_delivery' THEN frequency END),6) AS free_delivery,
       ROUND(MAX(CASE WHEN experiment_group='control' THEN frequency END),6) AS control,
       ROUND(100.0*(MAX(CASE WHEN experiment_group='free_delivery' THEN frequency END)/
       MAX(CASE WHEN experiment_group='control' THEN frequency END)-1),4) AS lift_pct
FROM g;
