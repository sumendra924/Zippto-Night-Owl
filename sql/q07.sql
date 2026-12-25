-- Q7: Which city has the most negative contribution margin per night order?
-- Scope: Post-launch, cleaned, DELIVERED night orders, including ALL enabled store-nights
--        (empty store-nights included in each city's fixed cost ledger).
SELECT
  city,
  enabled_store_nights,
  empty_store_nights,
  night_orders,
  ROUND(orders_per_enabled_store_night, 2) AS orders_per_store_night,
  ROUND(var_cm_per_order, 2) AS var_cm_per_order_inr,
  ROUND(total_fixed_cost_inr, 2) AS total_fixed_cost_inr,
  ROUND(total_contribution_incl_empty_inr, 2) AS total_contribution_inr,
  ROUND(cm_per_order_incl_empty_inr, 2) AS cm_per_order_inr
FROM vw_city_night_breakeven
ORDER BY cm_per_order_incl_empty_inr ASC;
