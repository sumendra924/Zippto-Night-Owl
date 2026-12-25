-- Day 2: Reusable reconciliation, ledger, city x hour, waterfall, and break-even checks
USE zippto_night_owl;

-- 1. Key uniqueness & row-count validation
SELECT 'fact_delivered_orders' AS tbl, COUNT(*) AS row_cnt, COUNT(DISTINCT order_id) AS pk_cnt FROM fact_delivered_orders
UNION ALL SELECT 'dim_customers', COUNT(*), COUNT(DISTINCT customer_id) FROM dim_customers
UNION ALL SELECT 'dim_stores', COUNT(*), COUNT(DISTINCT store_id) FROM dim_stores
UNION ALL SELECT 'dim_riders', COUNT(*), COUNT(DISTINCT rider_id) FROM dim_riders
UNION ALL SELECT 'dim_experiment_assignment', COUNT(*), COUNT(DISTINCT customer_id) FROM dim_experiment_assignment
UNION ALL SELECT 'dim_night_calendar', COUNT(*), COUNT(DISTINCT calendar_date) FROM dim_night_calendar
UNION ALL SELECT 'vw_night_store_cost_ledger', COUNT(*), COUNT(DISTINCT CONCAT(store_id, '_', order_date_ist)) FROM vw_night_store_cost_ledger;

-- 2. Verify 896 store-nights and INR 2,060,800.00 fixed cost
SELECT
  COUNT(*) AS enabled_store_nights,
  SUM(is_empty_night) AS empty_store_nights,
  SUM(CASE WHEN is_empty_night = 0 THEN 1 ELSE 0 END) AS active_store_nights,
  ROUND(SUM(fixed_cost_inr), 2) AS total_fixed_cost_inr,
  ROUND(SUM(allocated_fixed_cost_inr), 2) AS active_fixed_cost_inr,
  ROUND(SUM(unallocated_empty_cost_inr), 2) AS empty_fixed_cost_inr
FROM vw_night_store_cost_ledger;

-- 3. Post-launch City x IST Hour economics (variable contribution; fixed cost disclosed separately)
SELECT
  city,
  hour_ist,
  COUNT(*) AS orders,
  ROUND(SUM(gmv), 2) AS gross_gmv_inr,
  ROUND(SUM(net_revenue), 2) AS net_revenue_inr,
  ROUND(SUM(rider_cost_per_order), 2) AS rider_cost_inr,
  ROUND(SUM(packaging_cost_per_order), 2) AS packaging_cost_inr,
  ROUND(SUM(variable_contribution), 2) AS var_cm_inr,
  ROUND(SUM(variable_contribution) / COUNT(*), 2) AS var_cm_per_order_inr
FROM vw_order_economics
WHERE is_post_launch = 1
GROUP BY city, hour_ist
ORDER BY city, hour_ist;

-- 4. Post-launch Night Experiment Arm breakdown (variable contribution + bridge to fixed ledger)
SELECT
  experiment_group,
  COUNT(*) AS night_orders,
  ROUND(SUM(net_revenue), 2) AS net_revenue_inr,
  ROUND(SUM(delivery_fee), 2) AS delivery_fee_inr,
  ROUND(SUM(variable_contribution), 2) AS var_cm_inr,
  ROUND(SUM(variable_contribution) / COUNT(*), 2) AS var_cm_per_order_inr,
  ROUND(SUM(allocated_night_store_cost), 2) AS allocated_active_fixed_inr,
  ROUND(SUM(contribution_after_active_fixed), 2) AS cm_after_active_fixed_inr
FROM vw_delivered_orders_full_econ
WHERE is_post_launch = 1
  AND is_night = 1
GROUP BY experiment_group
ORDER BY experiment_group;

-- 5. Break-even table by city (all enabled store-nights)
SELECT
  city,
  enabled_store_nights,
  empty_store_nights,
  night_orders,
  ROUND(orders_per_enabled_store_night, 2) AS obs_orders_per_store_night,
  ROUND(var_cm_per_order, 2) AS var_cm_per_order_inr,
  ROUND(required_orders_per_store_night, 2) AS req_orders_per_store_night,
  ROUND(orders_per_enabled_store_night - required_orders_per_store_night, 2) AS gap_orders_per_store_night,
  ROUND(total_contribution_incl_empty_inr, 2) AS total_cm_incl_empty_inr
FROM vw_city_night_breakeven
ORDER BY cm_per_order_incl_empty_inr ASC;
