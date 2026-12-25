-- Day 2: Reusable analytical views implementing cost_sheet.json literally
-- IMPORTANT:
--   1. Net revenue (literal) = 0.22 * (GMV - discount) + actual delivery_fee
--   2. Refunds are kept in Q2 (net GMV) and Q9 (refund rate); sensitivity column
--      replaces GMV with net_gmv = (gmv - refund_amount) without double-deducting.
--   3. Night store cost (INR 2,300/store-night) applies ONLY to enabled stores
--      across all 56 post-launch dates (896 store-nights = INR 2,060,800.00),
--      NEVER to day orders.

USE zippto_night_owl;

-- 1. Order-level variable economics (no fixed store cost yet)
CREATE OR REPLACE VIEW vw_order_economics AS
SELECT
  f.order_id,
  f.customer_id,
  f.store_id,
  f.rider_id,
  f.city,
  f.store_night_enabled,
  f.created_at_ist,
  f.order_date_ist,
  f.hour_ist,
  f.hour_band,
  f.week_number,
  f.launch_week,
  f.is_night,
  f.is_post_launch,
  e.experiment_group,
  f.gmv,
  f.discount,
  f.delivery_fee,
  f.refund_amount,
  f.net_gmv,
  f.promised_minutes,
  f.delivered_minutes,
  f.is_on_time,
  r.rider_cost_per_order,
  p.packaging_cost_per_order,
  p.gross_margin_on_goods,
  p.night_store_cost_per_night,
  (p.gross_margin_on_goods * (f.gmv - f.discount)) + f.delivery_fee AS net_revenue,
  (p.gross_margin_on_goods * (f.net_gmv - f.discount)) + f.delivery_fee AS net_revenue_net_gmv_sens,
  r.rider_cost_per_order + p.packaging_cost_per_order AS variable_cost,
  ((p.gross_margin_on_goods * (f.gmv - f.discount)) + f.delivery_fee)
    - (r.rider_cost_per_order + p.packaging_cost_per_order) AS variable_contribution,
  ((p.gross_margin_on_goods * (f.net_gmv - f.discount)) + f.delivery_fee)
    - (r.rider_cost_per_order + p.packaging_cost_per_order) AS variable_contribution_sens
FROM fact_delivered_orders f
INNER JOIN dim_cost_rider_by_hour r
  ON f.hour_ist = r.hour
CROSS JOIN dim_cost_params p
INNER JOIN dim_experiment_assignment e
  ON f.customer_id = e.customer_id;

-- 2. Complete 896 enabled store-night ledger (56 dates x 16 enabled stores), including EMPTY nights
CREATE OR REPLACE VIEW vw_night_store_cost_ledger AS
SELECT
  c.calendar_date AS order_date_ist,
  c.launch_week,
  s.store_id,
  s.city,
  p.night_store_cost_per_night AS fixed_cost_inr,
  COALESCE(o.night_orders, 0) AS night_orders,
  CASE WHEN COALESCE(o.night_orders, 0) = 0 THEN 1 ELSE 0 END AS is_empty_night,
  CASE
    WHEN COALESCE(o.night_orders, 0) > 0
      THEN p.night_store_cost_per_night / o.night_orders
    ELSE NULL
  END AS allocated_cost_per_order,
  CASE
    WHEN COALESCE(o.night_orders, 0) > 0
      THEN p.night_store_cost_per_night
    ELSE CAST(0.00 AS DECIMAL(10,2))
  END AS allocated_fixed_cost_inr,
  CASE
    WHEN COALESCE(o.night_orders, 0) = 0
      THEN p.night_store_cost_per_night
    ELSE CAST(0.00 AS DECIMAL(10,2))
  END AS unallocated_empty_cost_inr
FROM dim_night_calendar c
CROSS JOIN dim_stores s
CROSS JOIN dim_cost_params p
LEFT JOIN (
  SELECT
    store_id,
    order_date_ist,
    COUNT(*) AS night_orders
  FROM fact_delivered_orders
  WHERE is_post_launch = 1
    AND is_night = 1
  GROUP BY store_id, order_date_ist
) o
  ON s.store_id = o.store_id
  AND c.calendar_date = o.order_date_ist
WHERE s.night_enabled = 1;

-- 3. Order-level full economics (allocates store-night fixed cost ONLY to active post-launch night orders;
--    empty store-night costs remain tracked in vw_night_store_cost_ledger and MUST be subtracted at aggregate level)
CREATE OR REPLACE VIEW vw_delivered_orders_full_econ AS
SELECT
  oe.*,
  CASE
    WHEN oe.is_post_launch = 1 AND oe.is_night = 1
      THEN l.allocated_cost_per_order
    ELSE CAST(0.000000 AS DECIMAL(12,6))
  END AS allocated_night_store_cost,
  oe.variable_contribution - (
    CASE
      WHEN oe.is_post_launch = 1 AND oe.is_night = 1
        THEN l.allocated_cost_per_order
      ELSE CAST(0.000000 AS DECIMAL(12,6))
    END
  ) AS contribution_after_active_fixed
FROM vw_order_economics oe
LEFT JOIN vw_night_store_cost_ledger l
  ON oe.store_id = l.store_id
  AND oe.order_date_ist = l.order_date_ist
  AND oe.is_post_launch = 1
  AND oe.is_night = 1;

-- 4. City-level night unit economics & break-even view (includes empty store-nights!)
CREATE OR REPLACE VIEW vw_city_night_breakeven AS
SELECT
  l.city,
  COUNT(*) AS enabled_store_nights,
  SUM(l.is_empty_night) AS empty_store_nights,
  SUM(l.fixed_cost_inr) AS total_fixed_cost_inr,
  SUM(l.unallocated_empty_cost_inr) AS empty_night_cost_inr,
  COALESCE(o.night_orders, 0) AS night_orders,
  COALESCE(o.night_orders, 0) / COUNT(*) AS orders_per_enabled_store_night,
  COALESCE(o.total_var_cm, 0) AS total_var_contribution_inr,
  COALESCE(o.total_var_cm, 0) / NULLIF(o.night_orders, 0) AS var_cm_per_order,
  CASE
    WHEN (COALESCE(o.total_var_cm, 0) / NULLIF(o.night_orders, 0)) > 0
      THEN MAX(l.fixed_cost_inr) / (o.total_var_cm / o.night_orders)
    ELSE NULL
  END AS required_orders_per_store_night,
  (COALESCE(o.total_var_cm, 0) - SUM(l.fixed_cost_inr)) AS total_contribution_incl_empty_inr,
  (COALESCE(o.total_var_cm, 0) - SUM(l.fixed_cost_inr)) / NULLIF(o.night_orders, 0) AS cm_per_order_incl_empty_inr
FROM vw_night_store_cost_ledger l
LEFT JOIN (
  SELECT
    city,
    COUNT(*) AS night_orders,
    SUM(variable_contribution) AS total_var_cm
  FROM vw_order_economics
  WHERE is_post_launch = 1
    AND is_night = 1
  GROUP BY city
) o
  ON l.city = o.city
GROUP BY l.city, o.night_orders, o.total_var_cm;

-- 5. Experiment user-level panel (every assigned user preserved, zero-order users included!)
CREATE OR REPLACE VIEW vw_experiment_user_panel AS
SELECT
  e.customer_id,
  e.experiment_group,
  c.city AS customer_city,
  COALESCE(o.night_orders, 0) AS post_launch_night_orders,
  COALESCE(o.day_orders, 0) AS post_launch_day_orders,
  COALESCE(o.night_gmv, 0) AS post_launch_night_gmv,
  COALESCE(o.night_var_cm, 0) AS post_launch_night_var_cm
FROM dim_experiment_assignment e
INNER JOIN dim_customers c
  ON e.customer_id = c.customer_id
LEFT JOIN (
  SELECT
    customer_id,
    SUM(CASE WHEN is_night = 1 THEN 1 ELSE 0 END) AS night_orders,
    SUM(CASE WHEN is_night = 0 THEN 1 ELSE 0 END) AS day_orders,
    SUM(CASE WHEN is_night = 1 THEN gmv ELSE 0 END) AS night_gmv,
    SUM(CASE WHEN is_night = 1 THEN variable_contribution ELSE 0 END) AS night_var_cm
  FROM vw_order_economics
  WHERE is_post_launch = 1
  GROUP BY customer_id
) o
  ON e.customer_id = o.customer_id;
