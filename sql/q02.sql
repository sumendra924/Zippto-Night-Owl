-- Q2: What is the net GMV (GMV minus refunds) by city since launch? Rank the cities.
-- Scope: Post-launch (>= 2026-09-28 00:00 IST), cleaned, DELIVERED orders.
SELECT
  RANK() OVER (ORDER BY SUM(gmv - refund_amount) DESC) AS city_rank,
  city,
  COUNT(*) AS delivered_orders,
  ROUND(SUM(gmv), 2) AS gross_gmv_inr,
  ROUND(SUM(refund_amount), 2) AS refunds_inr,
  ROUND(SUM(gmv - refund_amount), 2) AS net_gmv_inr
FROM fact_delivered_orders
WHERE is_post_launch = 1
GROUP BY city
ORDER BY city_rank;
