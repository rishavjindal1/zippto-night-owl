-- Zippto Night Owl SQL answer pack (DuckDB syntax)
-- Run from the project root. Tables are loaded from the cleaned/raw CSV exports.
CREATE OR REPLACE TABLE clean_delivered_orders AS SELECT * FROM read_csv_auto('data/clean_delivered_orders.csv');
CREATE OR REPLACE TABLE clean_refunds AS SELECT * FROM read_csv_auto('data/clean_refunds.csv');
CREATE OR REPLACE TABLE raw_orders AS SELECT * FROM read_csv_auto('data/raw_orders.csv');
CREATE OR REPLACE TABLE stores AS SELECT * FROM read_csv_auto('data/stores.csv');
CREATE OR REPLACE TABLE cost_rider_by_hour AS SELECT * FROM read_csv_auto('data/cost_rider_by_hour.csv');
CREATE OR REPLACE TABLE experiment_assignment AS SELECT * FROM read_csv_auto('data/experiment_assignment.csv');


-- Q1: Delivered orders after cleaning (all 16 weeks)
-- Answer: 316,981
SELECT COUNT(*) FROM clean_delivered_orders;

-- Q2: Net GMV by city since launch (ranked)
-- Answer: Bengaluru ₹32,123,771.74; Mumbai ₹29,164,027.49; Gurugram ₹17,017,372.66; Hyderabad ₹16,815,852.52
WITH refunds AS (
  SELECT regexp_replace(order_id, '-R$', '') AS original_order_id,
         SUM(-gmv) AS refunded_gmv
  FROM clean_refunds GROUP BY 1
)
SELECT d.city, SUM(d.gmv)-SUM(COALESCE(r.refunded_gmv,0)) AS net_gmv
FROM clean_delivered_orders d
LEFT JOIN refunds r ON d.order_id=r.original_order_id
WHERE d.created_ist >= TIMESTAMP '2026-09-28 00:00:00'
GROUP BY d.city ORDER BY net_gmv DESC;

-- Q3: Night orders as % of all orders since launch
-- Answer: 16.89%
SELECT 100.0*SUM(CASE WHEN hour BETWEEN 0 AND 3 THEN 1 ELSE 0 END)/COUNT(*)
FROM clean_delivered_orders
WHERE created_ist >= TIMESTAMP '2026-09-28 00:00:00';

-- Q4: Average order value since launch
-- Answer: Night ₹475.08; Day ₹575.30
SELECT CASE WHEN hour BETWEEN 0 AND 3 THEN 'Night' ELSE 'Day' END AS period,
       AVG(gmv) AS average_order_value
FROM clean_delivered_orders
WHERE created_ist >= TIMESTAMP '2026-09-28 00:00:00'
GROUP BY 1;

-- Q5: On-time delivery % since launch
-- Answer: Night 80.31%; Day 66.58%
SELECT CASE WHEN hour BETWEEN 0 AND 3 THEN 'Night' ELSE 'Day' END AS period,
       100.0*AVG(CASE WHEN delivered_minutes <= promised_minutes THEN 1.0 ELSE 0.0 END) AS on_time_pct
FROM clean_delivered_orders
WHERE created_ist >= TIMESTAMP '2026-09-28 00:00:00'
GROUP BY 1;

-- Q6: Contribution margin per order since launch
-- Answer: Night −₹24.36; Day ₹94.88
-- Net revenue = 22% × (GMV - discount - linked refund GMV) + delivery fee.
WITH refund_by_order AS (
 SELECT regexp_replace(order_id, '-R$', '') AS original_order_id, SUM(-gmv) AS refund_gmv
 FROM clean_refunds GROUP BY 1
), order_cm AS (
 SELECT d.*,
        0.22*(d.gmv-d.discount-COALESCE(r.refund_gmv,0))+d.delivery_fee
        - c.rider_cost_per_order - 7 AS cm_before_store_cost
 FROM clean_delivered_orders d
 LEFT JOIN refund_by_order r ON d.order_id=r.original_order_id
 JOIN cost_rider_by_hour c ON d.hour=c.hour
 WHERE d.created_ist >= TIMESTAMP '2026-09-28 00:00:00'
), night_cost AS (
 SELECT COUNT(*)*56*2300 AS total_fixed_cost
 FROM stores WHERE night_enabled=TRUE
)
SELECT CASE WHEN hour BETWEEN 0 AND 3 THEN 'Night' ELSE 'Day' END AS period,
       (SUM(cm_before_store_cost) -
        CASE WHEN hour BETWEEN 0 AND 3 THEN (SELECT total_fixed_cost FROM night_cost) ELSE 0 END)
       / COUNT(*) AS contribution_per_order
FROM order_cm GROUP BY 1;

-- Q7: City with most negative night contribution margin per order
-- Answer: Hyderabad (−₹54.67/order)
WITH refund_by_order AS (
 SELECT regexp_replace(order_id, '-R$', '') AS original_order_id, SUM(-gmv) AS refund_gmv
 FROM clean_refunds GROUP BY 1
), night_variable AS (
 SELECT d.city, COUNT(*) AS night_orders,
        SUM(0.22*(d.gmv-d.discount-COALESCE(r.refund_gmv,0))+d.delivery_fee-c.rider_cost_per_order-7) AS variable_cm
 FROM clean_delivered_orders d
 LEFT JOIN refund_by_order r ON d.order_id=r.original_order_id
 JOIN cost_rider_by_hour c ON d.hour=c.hour
 WHERE d.created_ist >= TIMESTAMP '2026-09-28 00:00:00' AND d.hour BETWEEN 0 AND 3
 GROUP BY d.city
), store_cost AS (
 SELECT city, COUNT(*)*56*2300 AS fixed_cost
 FROM stores WHERE night_enabled=TRUE GROUP BY city
)
SELECT n.city, (n.variable_cm-COALESCE(s.fixed_cost,0))/n.night_orders AS cm_per_night_order
FROM night_variable n LEFT JOIN store_cost s ON n.city=s.city
ORDER BY cm_per_night_order ASC LIMIT 1;

-- Q8: Night repeat rate among customers with a night order
-- Answer: 85.72% (7,687 of 8,968 customers)
WITH night_customers AS (
 SELECT customer_id, COUNT(*) AS night_orders
 FROM clean_delivered_orders
 WHERE created_ist >= TIMESTAMP '2026-09-28 00:00:00' AND hour BETWEEN 0 AND 3
 GROUP BY customer_id
)
SELECT 100.0*SUM(CASE WHEN night_orders>=2 THEN 1 ELSE 0 END)/COUNT(*)
FROM night_customers;

-- Q9: Refunded GMV as % of GMV since launch
-- Answer: Night 2.72%; Day 1.81%
WITH r AS (
 SELECT regexp_replace(order_id, '-R$', '') AS original_order_id, SUM(-gmv) AS refund_gmv
 FROM clean_refunds GROUP BY 1
)
SELECT CASE WHEN d.hour BETWEEN 0 AND 3 THEN 'Night' ELSE 'Day' END AS period,
       100.0*SUM(COALESCE(r.refund_gmv,0))/SUM(d.gmv) AS refund_rate_pct
FROM clean_delivered_orders d
LEFT JOIN r ON d.order_id=r.original_order_id
WHERE d.created_ist >= TIMESTAMP '2026-09-28 00:00:00'
GROUP BY 1;

-- Q10: Duplicate order rows removed
-- Answer: 3,702
SELECT COUNT(*) FROM (
 SELECT ROW_NUMBER() OVER (PARTITION BY order_id, status ORDER BY source_system) AS rn
 FROM raw_orders
) x WHERE rn>1;

-- Q11: Raw rows with UTC-stamped timestamps
-- Answer: 102,224
SELECT COUNT(*) FROM raw_orders WHERE RIGHT(CAST(created_at AS VARCHAR),1)='Z';

-- Q12: Night orders per assigned user; free-delivery lift
-- Answer: Control 0.6501; Free delivery 0.7467; lift +14.85%
SELECT a.experiment_group, COUNT(d.order_id)*1.0/COUNT(DISTINCT a.customer_id) AS night_orders_per_assigned_user
FROM experiment_assignment a
LEFT JOIN clean_delivered_orders d
  ON a.customer_id=d.customer_id
 AND d.created_ist >= TIMESTAMP '2026-09-28 00:00:00'
 AND d.hour BETWEEN 0 AND 3
GROUP BY a.experiment_group;
