-- Q6: What is the contribution margin per order for night and for day orders since launch
--     (net revenue after discounts, minus rider cost, packaging and night store cost,
--      including store-nights with no orders)?
-- Scope: Post-launch, cleaned, DELIVERED orders.
-- Revenue = 0.22 * (GMV - discount) + actual delivery_fee (cost_sheet.json literal).
-- Night fixed cost = full 896 enabled store-night ledger (INR 2,060,800.00), including empty nights.
-- Day orders NEVER receive night store fixed cost.
WITH night_ledger AS (
  SELECT
    SUM(fixed_cost_inr) AS total_night_fixed_cost_inr,
    SUM(is_empty_night) AS empty_store_nights,
    SUM(unallocated_empty_cost_inr) AS empty_night_cost_inr
  FROM vw_night_store_cost_ledger
),
order_agg AS (
  SELECT
    is_night,
    COUNT(*) AS orders,
    SUM(net_revenue) AS net_revenue_inr,
    SUM(rider_cost_per_order) AS rider_cost_inr,
    SUM(packaging_cost_per_order) AS packaging_cost_inr,
    SUM(variable_contribution) AS variable_contribution_inr
  FROM vw_order_economics
  WHERE is_post_launch = 1
  GROUP BY is_night
)
SELECT
  CASE WHEN oa.is_night = 1 THEN 'night' ELSE 'day' END AS period,
  oa.orders,
  ROUND(oa.net_revenue_inr, 2) AS net_revenue_inr,
  ROUND(oa.rider_cost_inr, 2) AS rider_cost_inr,
  ROUND(oa.packaging_cost_inr, 2) AS packaging_cost_inr,
  ROUND(oa.variable_contribution_inr, 2) AS variable_contribution_inr,
  ROUND(oa.variable_contribution_inr / oa.orders, 2) AS var_cm_per_order_inr,
  ROUND(CASE WHEN oa.is_night = 1 THEN nl.total_night_fixed_cost_inr ELSE 0 END, 2) AS night_store_fixed_cost_inr,
  ROUND(oa.variable_contribution_inr - CASE WHEN oa.is_night = 1 THEN nl.total_night_fixed_cost_inr ELSE 0 END, 2) AS total_contribution_inr,
  ROUND((oa.variable_contribution_inr - CASE WHEN oa.is_night = 1 THEN nl.total_night_fixed_cost_inr ELSE 0 END) / oa.orders, 2) AS cm_per_order_inr
FROM order_agg oa
CROSS JOIN night_ledger nl
ORDER BY period DESC;
