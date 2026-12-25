-- Q10: How many duplicate order rows did you remove?
-- Scope: Raw orders.csv cleaning audit (loaded into audit_metrics from reports/data_profile.json).
-- Reports BOTH exact raw copies (1,133) AND total canonical duplicates (3,702 = 1,133 + 2,569 representation copies).
SELECT
  metric_key,
  metric_value,
  metric_note
FROM audit_metrics
WHERE metric_key IN (
  'exact_duplicates_removed',
  'canonical_duplicates_removed',
  'total_duplicates_removed'
)
ORDER BY FIELD(
  metric_key,
  'total_duplicates_removed',
  'exact_duplicates_removed',
  'canonical_duplicates_removed'
);
