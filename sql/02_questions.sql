-- Q1 Delivered orders after cleaning
SELECT COUNT(*) AS delivered_orders FROM orders;
-- Q2 Net GMV by city since launch
SELECT city, ROUND(SUM(gmv)-SUM(refund),2) AS net_gmv FROM orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
-- Q3 Night share of orders since launch
SELECT ROUND(100.0*SUM(period='night')/COUNT(*),2) AS night_share_pct FROM orders WHERE since_launch;
-- Q4 AOV (GMV)
SELECT period, ROUND(AVG(gmv),2) AS aov FROM orders WHERE since_launch GROUP BY period;
-- Q5 On-time %
SELECT period, ROUND(100.0*AVG(on_time),2) AS on_time_pct FROM orders WHERE since_launch GROUP BY period;
-- Q6 Contribution margin per order
WITH o AS (SELECT period, COUNT(*) AS n, SUM(net_revenue-rider_cost-packaging) AS cm FROM orders WHERE since_launch GROUP BY period),
     s AS (SELECT SUM(store_cost) AS c FROM store_nights)
SELECT period, ROUND((cm - CASE WHEN period='night' THEN c ELSE 0 END)/n,2) AS cm_per_order FROM o, s;
-- Q7 Night contribution margin per order by city (most negative first)
WITH o AS (SELECT city, COUNT(*) AS n, SUM(net_revenue-rider_cost-packaging) AS cm FROM orders WHERE since_launch AND period='night' GROUP BY city),
     s AS (SELECT city, SUM(store_cost) AS c FROM store_nights GROUP BY city)
SELECT city, ROUND((cm-c)/n,2) AS night_cm_per_order FROM o JOIN s USING(city) ORDER BY night_cm_per_order;
-- Q8 Night repeat rate
SELECT ROUND(100.0*SUM(n>=2)/COUNT(*),2) AS repeat_pct FROM
 (SELECT customer_id, COUNT(*) AS n FROM orders WHERE since_launch AND period='night' GROUP BY customer_id);
-- Q9 Refund rate
SELECT period, ROUND(100.0*SUM(refund)/SUM(gmv),3) AS refund_rate_pct FROM orders WHERE since_launch GROUP BY period;
-- Q10 Duplicate rows removed
SELECT (SELECT COUNT(*) FROM std)-(SELECT COUNT(*) FROM dedup) AS duplicate_rows;
-- Q11 Raw rows stamped in UTC
SELECT COUNT(*) AS utc_rows FROM raw_orders WHERE created_at LIKE '%Z';
-- Q12 Night orders per assigned user, and lift
WITH g AS (SELECT e.experiment_group AS grp, COUNT(DISTINCT e.customer_id) AS users, COUNT(o.order_id) AS night_orders
  FROM experiment e LEFT JOIN orders o ON o.customer_id=e.customer_id AND o.since_launch AND o.period='night' GROUP BY 1)
SELECT grp, users, night_orders, ROUND(1.0*night_orders/users,4) AS per_user,
  ROUND(100.0*((1.0*night_orders/users)/(SELECT 1.0*night_orders/users FROM g WHERE grp='control')-1),2) AS lift_pct FROM g;
