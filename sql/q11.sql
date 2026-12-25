-- Q11: How many raw rows have timestamps stamped in UTC?
-- Scope: Full raw orders.csv BEFORE any exclusions or deduplication (created_at ending in 'Z').
SELECT
  metric_key,
  metric_value,
  metric_note
FROM audit_metrics
WHERE metric_key = 'raw_utc_z_rows';
