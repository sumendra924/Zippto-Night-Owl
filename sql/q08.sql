-- Q8: Night repeat rate: of customers with at least one night order since launch, what % placed 2 or more?
-- Scope: Post-launch, cleaned, DELIVERED night orders.
WITH cust_night AS (
  SELECT
    customer_id,
    COUNT(*) AS night_orders
  FROM fact_delivered_orders
  WHERE is_post_launch = 1
    AND is_night = 1
  GROUP BY customer_id
)
SELECT
  COUNT(*) AS customers_with_1plus_night_orders,
  SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) AS customers_with_2plus_night_orders,
  ROUND(100.0 * SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) / COUNT(*), 4) AS night_repeat_rate_pct
FROM cust_night;
