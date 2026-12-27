# Answer table

## Q1 Delivered orders after cleaning
```
 delivered_orders
           316981
```
```sql
SELECT COUNT(*) AS delivered_orders FROM orders;
```

## Q2 Net GMV by city since launch
```
     city     net_gmv
Bengaluru 32123771.74
   Mumbai 29164027.49
 Gurugram 17017372.66
Hyderabad 16815852.52
```
```sql
SELECT city, ROUND(SUM(gmv)-SUM(refund),2) AS net_gmv FROM orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
```

## Q3 Night share of orders since launch
```
 night_share_pct
           16.89
```
```sql
SELECT ROUND(100.0*SUM(period='night')/COUNT(*),2) AS night_share_pct FROM orders WHERE since_launch;
```

## Q4 AOV (GMV)
```
period    aov
   day 575.30
 night 475.08
```
```sql
SELECT period, ROUND(AVG(gmv),2) AS aov FROM orders WHERE since_launch GROUP BY period;
```

## Q5 On-time %
```
period  on_time_pct
   day        66.58
 night        80.31
```
```sql
SELECT period, ROUND(100.0*AVG(on_time),2) AS on_time_pct FROM orders WHERE since_launch GROUP BY period;
```

## Q6 Contribution margin per order
```
period  cm_per_order
   day         97.17
 night        -21.52
```
```sql
WITH o AS (SELECT period, COUNT(*) AS n, SUM(net_revenue-rider_cost-packaging) AS cm FROM orders WHERE since_launch GROUP BY period),
     s AS (SELECT SUM(store_cost) AS c FROM store_nights)
SELECT period, ROUND((cm - CASE WHEN period='night' THEN c ELSE 0 END)/n,2) AS cm_per_order FROM o, s;
```

## Q7 Night contribution margin per order by city (most negative first)
```
     city  night_cm_per_order
Hyderabad              -52.14
 Gurugram              -50.65
   Mumbai               -9.41
Bengaluru               -1.77
```
```sql
WITH o AS (SELECT city, COUNT(*) AS n, SUM(net_revenue-rider_cost-packaging) AS cm FROM orders WHERE since_launch AND period='night' GROUP BY city),
     s AS (SELECT city, SUM(store_cost) AS c FROM store_nights GROUP BY city)
SELECT city, ROUND((cm-c)/n,2) AS night_cm_per_order FROM o JOIN s USING(city) ORDER BY night_cm_per_order;
```

## Q8 Night repeat rate
```
 repeat_pct
      85.72
```
```sql
SELECT ROUND(100.0*SUM(n>=2)/COUNT(*),2) AS repeat_pct FROM
 (SELECT customer_id, COUNT(*) AS n FROM orders WHERE since_launch AND period='night' GROUP BY customer_id);
```

## Q9 Refund rate
```
period  refund_rate_pct
   day            1.810
 night            2.719
```
```sql
SELECT period, ROUND(100.0*SUM(refund)/SUM(gmv),3) AS refund_rate_pct FROM orders WHERE since_launch GROUP BY period;
```

## Q10 Duplicate rows removed
```
 duplicate_rows
           3702
```
```sql
SELECT (SELECT COUNT(*) FROM std)-(SELECT COUNT(*) FROM dedup) AS duplicate_rows;
```

## Q11 Raw rows stamped in UTC
```
 utc_rows
   102224
```
```sql
SELECT COUNT(*) AS utc_rows FROM raw_orders WHERE created_at LIKE '%Z';
```

## Q12 Night orders per assigned user, and lift
```
          grp  users  night_orders  per_user  lift_pct
      control  20902         13589    0.6501      0.00
free_delivery  21098         15754    0.7467     14.85
```
```sql
WITH g AS (SELECT e.experiment_group AS grp, COUNT(DISTINCT e.customer_id) AS users, COUNT(o.order_id) AS night_orders
  FROM experiment e LEFT JOIN orders o ON o.customer_id=e.customer_id AND o.since_launch AND o.period='night' GROUP BY 1)
SELECT grp, users, night_orders, ROUND(1.0*night_orders/users,4) AS per_user,
  ROUND(100.0*((1.0*night_orders/users)/(SELECT 1.0*night_orders/users FROM g WHERE grp='control')-1),2) AS lift_pct FROM g;
```
