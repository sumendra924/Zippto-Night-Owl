-- Q3: What share of orders since launch are night orders (%)?
-- Scope: Post-launch (>= 2026-09-28 00:00 IST), cleaned, DELIVERED orders.
-- Night = [00:00, 04:00) IST.
SELECT
  SUM(CASE WHEN is_night = 1 THEN 1 ELSE 0 END) AS night_orders,
  COUNT(*) AS total_post_launch_orders,
  ROUND(100.0 * SUM(CASE WHEN is_night = 1 THEN 1 ELSE 0 END) / COUNT(*), 4) AS night_share_pct
FROM fact_delivered_orders
WHERE is_post_launch = 1;
