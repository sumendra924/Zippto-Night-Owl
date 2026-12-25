-- Q9: Refund rate (refunded GMV as % of GMV) for night and for day orders since launch.
-- Scope: Post-launch, cleaned, DELIVERED orders. Refunds attributed to parent order IST time & city.
SELECT
  CASE WHEN is_night = 1 THEN 'night' ELSE 'day' END AS period,
  COUNT(*) AS orders,
  ROUND(SUM(gmv), 2) AS gross_gmv_inr,
  ROUND(SUM(refund_amount), 2) AS refunded_gmv_inr,
  ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 4) AS refund_rate_pct
FROM fact_delivered_orders
WHERE is_post_launch = 1
GROUP BY CASE WHEN is_night = 1 THEN 'night' ELSE 'day' END
ORDER BY period DESC;
