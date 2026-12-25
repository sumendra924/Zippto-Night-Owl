-- Q1: How many delivered orders are there after cleaning (all 16 weeks)?
-- Scope: Cleaned, non-test, DELIVERED orders across all 16 weeks (2026-08-03 to 2026-11-22 IST).
SELECT
  COUNT(*) AS delivered_orders_all_16_weeks
FROM fact_delivered_orders;
