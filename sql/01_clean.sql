-- Read raw, standardise city, convert UTC -> IST
CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv_auto('data/orders.csv', types={'created_at':'VARCHAR'});
CREATE OR REPLACE TABLE std AS
SELECT order_id, customer_id, store_id, rider_id,
  CASE lower(trim(city)) WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai'
    WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
    WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
    WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city,
  CASE WHEN created_at LIKE '%Z'
    THEN CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP) + INTERVAL 330 MINUTE
    ELSE CAST(created_at AS TIMESTAMP) END AS ts,
  status, gmv, discount, delivery_fee, promo_code, promised_minutes, delivered_minutes, is_test
FROM raw;
-- one row per order_id (refund rows have their own '-R' id)
CREATE OR REPLACE TABLE dedup AS
SELECT * FROM std QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY ts)=1;
CREATE OR REPLACE TABLE refunds AS
SELECT regexp_replace(order_id,'-R$','') AS order_id, -sum(gmv) AS refund
FROM dedup WHERE status='REFUNDED' AND NOT is_test GROUP BY 1;
-- delivered, non-test orders; refunds take the PARENT order's time (refund rows are stamped 6h later)
CREATE OR REPLACE TABLE orders AS
SELECT d.*, coalesce(r.refund,0) AS refund, hour(ts) AS hr, CAST(ts AS DATE) AS day,
  CASE WHEN hour(ts)<4 THEN 'night' ELSE 'day' END AS period,
  ts >= TIMESTAMP '2026-09-28' AS post_launch,
  0.22*(gmv-discount)+delivery_fee AS net_revenue,
  h.rider_cost_per_order AS rider_cost, 7.0 AS packaging
FROM dedup d LEFT JOIN refunds r USING(order_id)
JOIN read_csv_auto('data/cost_rider_by_hour.csv') h ON h.hour=hour(d.ts)
WHERE d.status='DELIVERED' AND NOT d.is_test;
-- night store cost: every night-enabled store x every night since launch
CREATE OR REPLACE TABLE store_nights AS
SELECT s.store_id, s.city, CAST(g.d AS DATE) AS day, 2300.0 AS store_cost
FROM read_csv_auto('data/stores.csv') s,
  generate_series(TIMESTAMP '2026-09-28', (SELECT CAST(max(day) AS TIMESTAMP) FROM orders), INTERVAL 1 DAY) g(d)
WHERE s.night_enabled;
CREATE OR REPLACE TABLE assignment AS SELECT * FROM read_csv_auto('data/experiment_assignment.csv');
