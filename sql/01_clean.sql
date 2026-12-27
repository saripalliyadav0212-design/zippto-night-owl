-- 1. Exact/cross-system duplicates: one row per (order_id, status), after converting UTC -> IST.
CREATE TABLE std AS
SELECT order_id, customer_id, store_id, status, gmv, discount, delivery_fee,
       promised_minutes, delivered_minutes, is_test,
       CASE lower(trim(city))
            WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
            WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai'
            WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
            WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city,
       CASE WHEN created_at LIKE '%Z'
            THEN datetime(replace(replace(created_at,'T',' '),'Z',''), '+330 minutes')
            ELSE created_at END AS ts
FROM raw_orders;
CREATE TABLE dedup AS SELECT * FROM std GROUP BY order_id, status;

-- 2. Delivered, non-test orders, with their refunds attached (refund belongs to the parent order).
CREATE TABLE orders AS
WITH r AS (SELECT replace(order_id,'-R','') AS order_id, SUM(-gmv) AS refund
           FROM dedup WHERE status='REFUNDED' GROUP BY 1)
SELECT d.order_id, d.customer_id, d.store_id, d.city, d.ts, date(d.ts) AS order_date,
       CAST(strftime('%H', d.ts) AS INT) AS hour,
       CASE WHEN CAST(strftime('%H', d.ts) AS INT) < 4 THEN 'night' ELSE 'day' END AS period,
       d.ts >= '2026-09-28 00:00:00' AS since_launch,
       d.gmv, d.discount, d.delivery_fee, COALESCE(r.refund,0) AS refund,
       d.delivered_minutes <= d.promised_minutes AS on_time,
       0.22*(d.gmv-d.discount) + d.delivery_fee AS net_revenue,
       c.rider_cost_per_order AS rider_cost, 7.0 AS packaging
FROM dedup d
JOIN cost_rider c ON c.hour = CAST(strftime('%H', d.ts) AS INT)
LEFT JOIN r USING (order_id)
WHERE d.status='DELIVERED' AND d.is_test IN (0,'False');

-- 3. Night store cost: every night-enabled store, every night since launch, orders or not.
CREATE TABLE store_nights AS
WITH RECURSIVE n(d) AS (SELECT '2026-09-28' UNION ALL SELECT date(d,'+1 day') FROM n
                        WHERE d < (SELECT MAX(order_date) FROM orders WHERE period='night'))
SELECT s.store_id, s.city, n.d AS order_date, 2300.0 AS store_cost
FROM stores s CROSS JOIN n WHERE s.night_enabled IN (1,'True');
