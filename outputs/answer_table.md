## Q1
```sql
SELECT count(*) AS delivered_orders FROM orders;
```
```
 delivered_orders
           316981
```

## Q2
```sql
SELECT city, round(sum(gmv-refund),2) AS net_gmv FROM orders WHERE post_launch GROUP BY 1 ORDER BY 2 DESC;
```
```
     city     net_gmv
Bengaluru 32123771.74
   Mumbai 29164027.49
 Gurugram 17017372.66
Hyderabad 16815852.52
```

## Q3
```sql
SELECT round(100.0*avg((period='night')::INT),2) AS night_share_pct FROM orders WHERE post_launch;
```
```
 night_share_pct
           16.89
```

## Q4
```sql
SELECT period, round(avg(gmv),2) AS aov FROM orders WHERE post_launch GROUP BY 1;
```
```
period    aov
   day 575.30
 night 475.08
```

## Q5
```sql
SELECT period, round(100.0*avg((delivered_minutes<=promised_minutes)::INT),2) AS on_time_pct FROM orders WHERE post_launch GROUP BY 1;
```
```
period  on_time_pct
   day        66.58
 night        80.31
```

## Q6
```sql
WITH o AS (SELECT period, count(*) n, sum(net_revenue-rider_cost-packaging) c FROM orders WHERE post_launch GROUP BY 1)
SELECT period, round((c - CASE WHEN period='night' THEN (SELECT sum(store_cost) FROM store_nights) ELSE 0 END)/n,2) AS cm_per_order FROM o;
```
```
period  cm_per_order
   day         97.17
 night        -21.52
```

## Q7
```sql
WITH o AS (SELECT city, count(*) n, sum(net_revenue-rider_cost-packaging) c FROM orders WHERE post_launch AND period='night' GROUP BY 1),
s AS (SELECT city, sum(store_cost) sc FROM store_nights GROUP BY 1)
SELECT city, round((c-sc)/n,2) AS night_cm_per_order FROM o JOIN s USING(city) ORDER BY 2;
```
```
     city  night_cm_per_order
Hyderabad              -52.14
 Gurugram              -50.65
   Mumbai               -9.41
Bengaluru               -1.77
```

## Q8
```sql
SELECT round(100.0*avg((n>=2)::INT),2) AS night_repeat_pct FROM
 (SELECT customer_id, count(*) n FROM orders WHERE post_launch AND period='night' GROUP BY 1);
```
```
 night_repeat_pct
            85.72
```

## Q9
```sql
SELECT period, round(100.0*sum(refund)/sum(gmv),3) AS refund_rate_pct FROM orders WHERE post_launch GROUP BY 1;
```
```
period  refund_rate_pct
   day            1.810
 night            2.719
```

## Q10
```sql
SELECT (SELECT count(*) FROM std)-(SELECT count(*) FROM dedup) AS duplicate_rows_removed;
```
```
 duplicate_rows_removed
                   3702
```

## Q11
```sql
SELECT count(*) AS raw_utc_rows FROM raw WHERE created_at LIKE '%Z';
```
```
 raw_utc_rows
       102224
```

## Q12
```sql
WITH u AS (SELECT a.experiment_group g, a.customer_id, count(o.order_id) n FROM assignment a
  LEFT JOIN orders o ON o.customer_id=a.customer_id AND o.post_launch AND o.period='night' GROUP BY 1,2),
m AS (SELECT g, count(*) users, sum(n) night_orders, avg(n) per_user FROM u GROUP BY 1)
SELECT *, round(100*(per_user/(SELECT per_user FROM m WHERE g='control')-1),2) AS lift_pct FROM m;
```
```
            g  users  night_orders  per_user  lift_pct
free_delivery  21098       15754.0  0.746706     14.85
      control  20902       13589.0  0.650129      0.00
```
