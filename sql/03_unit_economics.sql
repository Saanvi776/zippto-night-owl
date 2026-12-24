WITH o AS (
  SELECT city,
    CASE WHEN hr<4 THEN '00-04' WHEN hr<12 THEN '06-12' WHEN hr<18 THEN '12-18' WHEN hr<22 THEN '18-22' ELSE '22-24' END AS hour_band,
    count(*) AS orders, sum(net_revenue-rider_cost-packaging) AS cm
  FROM orders WHERE post_launch GROUP BY 1,2),
s AS (SELECT city, sum(store_cost) AS store_cost FROM store_nights GROUP BY 1)
SELECT city, hour_band, orders,
  round((cm - CASE WHEN hour_band='00-04' THEN s.store_cost ELSE 0 END)/orders, 2) AS cm_per_order
FROM o JOIN s USING(city) ORDER BY city, hour_band;
