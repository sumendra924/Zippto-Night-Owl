-- Q4: What is the average order value (GMV) of night orders and of day orders since launch?
-- Scope: Post-launch, cleaned, DELIVERED orders. Gross GMV AOV (before discounts and refunds).
SELECT
  CASE WHEN is_night = 1 THEN 'night' ELSE 'day' END AS period,
  COUNT(*) AS orders,
  ROUND(SUM(gmv), 2) AS gross_gmv_inr,
  ROUND(SUM(gmv) / COUNT(*), 2) AS gross_aov_inr
FROM fact_delivered_orders
WHERE is_post_launch = 1
GROUP BY CASE WHEN is_night = 1 THEN 'night' ELSE 'day' END
ORDER BY period DESC;
