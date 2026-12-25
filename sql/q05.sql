-- Q5: What is the on-time % (delivered within the promised minutes) for night and for day orders since launch?
-- Scope: Post-launch, cleaned, DELIVERED orders. On-time = delivered_minutes <= promised_minutes.
SELECT
  CASE WHEN is_night = 1 THEN 'night' ELSE 'day' END AS period,
  SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) AS on_time_orders,
  COUNT(*) AS total_orders,
  ROUND(100.0 * SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) / COUNT(*), 4) AS on_time_pct
FROM fact_delivered_orders
WHERE is_post_launch = 1
GROUP BY CASE WHEN is_night = 1 THEN 'night' ELSE 'day' END
ORDER BY period DESC;
