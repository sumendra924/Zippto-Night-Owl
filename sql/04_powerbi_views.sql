-- Day 4: Power BI-ready MySQL 8 views (ZERO PII / no customer_id in public reporting views)
-- Uses the existing Day 2 schema and analytical views (sql/00_create_schema.sql, sql/02_create_views.sql).

USE zippto_night_owl;

-- 1. Hour dimension (supports clean ordering & night/day slicers)
CREATE OR REPLACE VIEW vw_pbi_dim_hour AS
SELECT
  hour AS hour_ist,
  LPAD(hour, 2, '0') AS hour_label,
  CASE
    WHEN hour BETWEEN 0 AND 3 THEN 'night_00_04'
    WHEN hour BETWEEN 4 AND 5 THEN 'early_morning_04_06'
    WHEN hour BETWEEN 6 AND 21 THEN 'day_06_22'
    ELSE 'late_evening_22_24'
  END AS hour_band,
  CASE WHEN hour BETWEEN 0 AND 3 THEN 'Night (00-04)' ELSE 'Day (06-24)' END AS period_label,
  rider_cost_per_order
FROM dim_cost_rider_by_hour;

-- 2. Date dimension (all 56 inclusive post-launch dates: Sep 28 .. Nov 22, 2026 IST)
CREATE OR REPLACE VIEW vw_pbi_dim_date AS
SELECT
  calendar_date AS order_date_ist,
  launch_week,
  CONCAT('W', launch_week) AS week_label,
  DAYNAME(calendar_date) AS day_of_week,
  WEEKDAY(calendar_date) + 1 AS day_num_mon1
FROM dim_night_calendar;

-- 3. Public-safe aggregated post-launch fact (NO customer_id, NO order_id)
CREATE OR REPLACE VIEW vw_pbi_fact_orders_public AS
SELECT
  order_date_ist,
  launch_week,
  city,
  store_id,
  hour_ist,
  hour_band,
  is_night,
  experiment_group,
  COUNT(*) AS orders,
  ROUND(SUM(gmv), 2) AS gross_gmv,
  ROUND(SUM(discount), 2) AS discount,
  ROUND(SUM(delivery_fee), 2) AS delivery_fee,
  ROUND(SUM(refund_amount), 2) AS refund_amount,
  ROUND(SUM(net_gmv), 2) AS net_gmv,
  ROUND(SUM(net_revenue), 2) AS net_revenue,
  ROUND(SUM(rider_cost_per_order), 2) AS rider_cost,
  ROUND(SUM(packaging_cost_per_order), 2) AS packaging_cost,
  ROUND(SUM(variable_contribution), 2) AS variable_contribution,
  SUM(CASE WHEN is_on_time = 1 THEN 1 ELSE 0 END) AS on_time_orders
FROM vw_order_economics
WHERE is_post_launch = 1
GROUP BY
  order_date_ist, launch_week, city, store_id,
  hour_ist, hour_band, is_night, experiment_group;

-- 4. Store-night fixed-cost ledger (896 rows, includes idle nights; prevents cost duplication)
CREATE OR REPLACE VIEW vw_pbi_night_store_ledger AS
SELECT
  order_date_ist,
  launch_week,
  store_id,
  city,
  night_orders,
  is_empty_night,
  fixed_cost_inr,
  allocated_fixed_cost_inr,
  unallocated_empty_cost_inr
FROM vw_night_store_cost_ledger;

-- 5. Experiment denominators preserving zero-order assigned users (42,000 total)
CREATE OR REPLACE VIEW vw_pbi_exp_denominators AS
SELECT
  c.city,
  e.experiment_group,
  COUNT(*) AS assigned_users
FROM dim_experiment_assignment e
INNER JOIN dim_customers c
  ON e.customer_id = c.customer_id
GROUP BY c.city, e.experiment_group;

-- 6. Precomputed exact night repeat rates (supported single-select slices + city x arm + All)
CREATE OR REPLACE VIEW vw_pbi_repeat_exact AS
WITH base AS (
  SELECT customer_id, city, launch_week, experiment_group, COUNT(*) AS n_orders
  FROM vw_order_economics
  WHERE is_post_launch = 1 AND is_night = 1
  GROUP BY customer_id, city, launch_week, experiment_group
)
SELECT 'All' AS city, 'All' AS launch_week, 'All' AS experiment_group,
       COUNT(DISTINCT customer_id) AS customers_1plus,
       COUNT(DISTINCT CASE WHEN tot >= 2 THEN customer_id END) AS customers_2plus,
       ROUND(100.0 * COUNT(DISTINCT CASE WHEN tot >= 2 THEN customer_id END) / NULLIF(COUNT(DISTINCT customer_id), 0), 4) AS repeat_rate_pct
FROM (SELECT customer_id, SUM(n_orders) AS tot FROM base GROUP BY customer_id) t
UNION ALL
SELECT city, 'All', 'All',
       COUNT(*), SUM(CASE WHEN tot >= 2 THEN 1 ELSE 0 END),
       ROUND(100.0 * SUM(CASE WHEN tot >= 2 THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 4)
FROM (SELECT city, customer_id, SUM(n_orders) AS tot FROM base GROUP BY city, customer_id) t
GROUP BY city
UNION ALL
SELECT 'All', CAST(launch_week AS CHAR), 'All',
       COUNT(*), SUM(CASE WHEN tot >= 2 THEN 1 ELSE 0 END),
       ROUND(100.0 * SUM(CASE WHEN tot >= 2 THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 4)
FROM (SELECT launch_week, customer_id, SUM(n_orders) AS tot FROM base GROUP BY launch_week, customer_id) t
GROUP BY launch_week
UNION ALL
SELECT 'All', 'All', experiment_group,
       COUNT(*), SUM(CASE WHEN tot >= 2 THEN 1 ELSE 0 END),
       ROUND(100.0 * SUM(CASE WHEN tot >= 2 THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 4)
FROM (SELECT experiment_group, customer_id, SUM(n_orders) AS tot FROM base GROUP BY experiment_group, customer_id) t
GROUP BY experiment_group;
