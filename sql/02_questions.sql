-- Q1
SELECT count(*) AS delivered_orders FROM orders;
-- Q2
SELECT city, round(sum(gmv-refund),2) AS net_gmv FROM orders WHERE post_launch GROUP BY 1 ORDER BY 2 DESC;
-- Q3
SELECT round(100.0*avg((period='night')::INT),2) AS night_share_pct FROM orders WHERE post_launch;
-- Q4
SELECT period, round(avg(gmv),2) AS aov FROM orders WHERE post_launch GROUP BY 1;
-- Q5
SELECT period, round(100.0*avg((delivered_minutes<=promised_minutes)::INT),2) AS on_time_pct FROM orders WHERE post_launch GROUP BY 1;
-- Q6
WITH o AS (SELECT period, count(*) n, sum(net_revenue-rider_cost-packaging) c FROM orders WHERE post_launch GROUP BY 1)
SELECT period, round((c - CASE WHEN period='night' THEN (SELECT sum(store_cost) FROM store_nights) ELSE 0 END)/n,2) AS cm_per_order FROM o;
-- Q7
WITH o AS (SELECT city, count(*) n, sum(net_revenue-rider_cost-packaging) c FROM orders WHERE post_launch AND period='night' GROUP BY 1),
s AS (SELECT city, sum(store_cost) sc FROM store_nights GROUP BY 1)
SELECT city, round((c-sc)/n,2) AS night_cm_per_order FROM o JOIN s USING(city) ORDER BY 2;
-- Q8
SELECT round(100.0*avg((n>=2)::INT),2) AS night_repeat_pct FROM
 (SELECT customer_id, count(*) n FROM orders WHERE post_launch AND period='night' GROUP BY 1);
-- Q9
SELECT period, round(100.0*sum(refund)/sum(gmv),3) AS refund_rate_pct FROM orders WHERE post_launch GROUP BY 1;
-- Q10
SELECT (SELECT count(*) FROM std)-(SELECT count(*) FROM dedup) AS duplicate_rows_removed;
-- Q11
SELECT count(*) AS raw_utc_rows FROM raw WHERE created_at LIKE '%Z';
-- Q12
WITH u AS (SELECT a.experiment_group g, a.customer_id, count(o.order_id) n FROM assignment a
  LEFT JOIN orders o ON o.customer_id=a.customer_id AND o.post_launch AND o.period='night' GROUP BY 1,2),
m AS (SELECT g, count(*) users, sum(n) night_orders, avg(n) per_user FROM u GROUP BY 1)
SELECT *, round(100*(per_user/(SELECT per_user FROM m WHERE g='control')-1),2) AS lift_pct FROM m;
