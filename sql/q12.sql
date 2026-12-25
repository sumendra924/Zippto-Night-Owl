-- Q12: Experiment: night orders per assigned user in free_delivery vs control since launch, and % lift.
-- Scope: ALL 42,000 assigned users (LEFT JOIN post-launch delivered night counts, zeros preserved).
WITH arm_stats AS (
  SELECT
    experiment_group,
    COUNT(*) AS assigned_users,
    SUM(post_launch_night_orders) AS total_night_orders,
    SUM(post_launch_night_orders) / COUNT(*) AS night_orders_per_user
  FROM vw_experiment_user_panel
  GROUP BY experiment_group
)
SELECT
  f.assigned_users AS free_delivery_users,
  f.total_night_orders AS free_delivery_night_orders,
  ROUND(f.night_orders_per_user, 6) AS free_delivery_orders_per_user,
  c.assigned_users AS control_users,
  c.total_night_orders AS control_night_orders,
  ROUND(c.night_orders_per_user, 6) AS control_orders_per_user,
  ROUND(100.0 * (f.night_orders_per_user / c.night_orders_per_user - 1), 4) AS lift_pct
FROM arm_stats f
CROSS JOIN arm_stats c
WHERE f.experiment_group = 'free_delivery'
  AND c.experiment_group = 'control';
