# Zippto Night Owl — Answers to the 12 Business Questions (Day 2)

> **Execution & Reconciliation Status:** Pandas independent computation **EXECUTED & VERIFIED**. MySQL 8 scripts (`sql/00_create_schema.sql` .. `sql/q12.sql`) are **written and ready**; live MySQL execution status: **`blocked_missing_credentials`** (MySQL 8 scripts generated and ready (`python -m src.load_mysql`), pending local `.env` credentials.).

## Quick Answer Table

| # | Question | Verified Result | Source SQL |
|---|---|---|---|
| **Q01** | How many delivered orders are there after cleaning (all 16 weeks)? | **316,981** delivered orders | `sql/q01.sql` |
| **Q02** | What is the net GMV (GMV minus refunds) by city since launch? Rank the cities. | #1 Bengaluru: ₹32,123,771.74 | #2 Mumbai: ₹29,164,027.49 | #3 Gurugram: ₹17,017,372.66 | #4 Hyderabad: ₹16,815,852.52 | `sql/q02.sql` |
| **Q03** | What share of orders since launch are night orders (%)? | **16.8904%** (29,343 / 173,726 orders) | `sql/q03.sql` |
| **Q04** | What is the average order value (GMV) of night orders and of day orders since launch? | Night: **₹475.08** (29,343 orders) | Day: **₹575.30** (144,383 orders) | `sql/q04.sql` |
| **Q05** | What is the on-time % (delivered within the promised minutes) for night and for day orders since launch? | Night: **80.3122%** (23,566/29,343) | Day: **66.5840%** (96,136/144,383) | `sql/q05.sql` |
| **Q06** | What is the contribution margin per order for night and for day orders since launch (net revenue after discounts, minus rider cost, packaging and night store cost, including store-nights with no orders)? | Night: **₹-21.52/order** (var: ₹48.71, fixed: ₹2,060,800.00) | Day: **₹97.17/order** (var: ₹97.17, fixed: ₹0.00) | `sql/q06.sql` |
| **Q07** | Which city has the most negative contribution margin per night order? | **Hyderabad** at **₹-52.14 / night order** (incl. empty store-nights) | `sql/q07.sql` |
| **Q08** | Night repeat rate: of customers with at least one night order since launch, what % placed 2 or more? | **85.7159%** (7,687 / 8,968 night customers) | `sql/q08.sql` |
| **Q09** | Refund rate (refunded GMV as % of GMV) for night and for day orders since launch. | Night: **2.7188%** (₹378,998.28 / ₹13,940,154.26) | Day: **1.8104%** (₹1,503,782.75 / ₹83,063,651.18) | `sql/q09.sql` |
| **Q10** | How many duplicate order rows did you remove? | **3,702** total canonical duplicate rows removed (**1,133** exact raw + **2,569** representation copies with 0 business conflicts) | `sql/q10.sql` |
| **Q11** | How many raw rows have timestamps stamped in UTC? | **102,224** raw rows stamped in UTC (`...Z`, 100% `legacy_pos`) | `sql/q11.sql` |
| **Q12** | Experiment: how many night orders per assigned user did the free-delivery group and the control group place since launch, and what is the % lift? | Free delivery: **0.746706** (15,754 / 21,098) | Control: **0.650129** (13,589 / 20,902) | Lift: **+14.8550%** | `sql/q12.sql` |

---

## Full Question-by-Question Details & Executable SQL

### Q01 — How many delivered orders are there after cleaning (all 16 weeks)?
- **Scope:** Cleaned, non-test, DELIVERED orders across all 16 weeks (2026-08-03 to 2026-11-22 IST).
- **Result:** **316,981** delivered orders
- **Source Path:** `sql/q01.sql` (cross-checked in `src/day2_analysis.py` → `reports/day2_results.json`)
- **Table Used:** `fact_delivered_orders` / `audit_metrics`

```sql
-- Q1: How many delivered orders are there after cleaning (all 16 weeks)?
-- Scope: Cleaned, non-test, DELIVERED orders across all 16 weeks (2026-08-03 to 2026-11-22 IST).
SELECT
  COUNT(*) AS delivered_orders_all_16_weeks
FROM fact_delivered_orders;
```

### Q02 — What is the net GMV (GMV minus refunds) by city since launch? Rank the cities.
- **Scope:** Post-launch (>= 2026-09-28 00:00 IST), cleaned, DELIVERED orders.
- **Result:** #1 Bengaluru: ₹32,123,771.74 | #2 Mumbai: ₹29,164,027.49 | #3 Gurugram: ₹17,017,372.66 | #4 Hyderabad: ₹16,815,852.52
- **Source Path:** `sql/q02.sql` (cross-checked in `src/day2_analysis.py` → `reports/day2_results.json`)
- **Table Used:** `fact_delivered_orders` / `audit_metrics`

```sql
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
```

### Q03 — What share of orders since launch are night orders (%)?
- **Scope:** Post-launch (>= 2026-09-28 00:00 IST), cleaned, DELIVERED orders. Night = [00:00, 04:00) IST.
- **Result:** **16.8904%** (29,343 / 173,726 orders)
- **Source Path:** `sql/q03.sql` (cross-checked in `src/day2_analysis.py` → `reports/day2_results.json`)
- **Table Used:** `fact_delivered_orders` / `audit_metrics`

```sql
-- Q3: What share of orders since launch are night orders (%)?
-- Scope: Post-launch (>= 2026-09-28 00:00 IST), cleaned, DELIVERED orders.
-- Night = [00:00, 04:00) IST.
SELECT
  SUM(CASE WHEN is_night = 1 THEN 1 ELSE 0 END) AS night_orders,
  COUNT(*) AS total_post_launch_orders,
  ROUND(100.0 * SUM(CASE WHEN is_night = 1 THEN 1 ELSE 0 END) / COUNT(*), 4) AS night_share_pct
FROM fact_delivered_orders
WHERE is_post_launch = 1;
```

### Q04 — What is the average order value (GMV) of night orders and of day orders since launch?
- **Scope:** Post-launch, cleaned, DELIVERED orders. Gross GMV AOV (before discounts and refunds).
- **Result:** Night: **₹475.08** (29,343 orders) | Day: **₹575.30** (144,383 orders)
- **Source Path:** `sql/q04.sql` (cross-checked in `src/day2_analysis.py` → `reports/day2_results.json`)
- **Table Used:** `fact_delivered_orders` / `audit_metrics`

```sql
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
```

### Q05 — What is the on-time % (delivered within the promised minutes) for night and for day orders since launch?
- **Scope:** Post-launch, cleaned, DELIVERED orders. On-time = delivered_minutes <= promised_minutes.
- **Result:** Night: **80.3122%** (23,566/29,343) | Day: **66.5840%** (96,136/144,383)
- **Source Path:** `sql/q05.sql` (cross-checked in `src/day2_analysis.py` → `reports/day2_results.json`)
- **Table Used:** `fact_delivered_orders` / `audit_metrics`

```sql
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
```

### Q06 — What is the contribution margin per order for night and for day orders since launch (net revenue after discounts, minus rider cost, packaging and night store cost, including store-nights with no orders)?
- **Scope:** Post-launch, cleaned, DELIVERED orders. Literal cost_sheet.json revenue = 0.22*(GMV - discount) + delivery_fee. Full 896 enabled store-night ledger charged to night only (day = INR 0).
- **Result:** Night: **₹-21.52/order** (var: ₹48.71, fixed: ₹2,060,800.00) | Day: **₹97.17/order** (var: ₹97.17, fixed: ₹0.00)
- **Source Path:** `sql/q06.sql` (cross-checked in `src/day2_analysis.py` → `reports/day2_results.json`)
- **Shared Views Used:** `sql/02_create_views.sql`

```sql
-- Q6: What is the contribution margin per order for night and for day orders since launch
--     (net revenue after discounts, minus rider cost, packaging and night store cost,
--      including store-nights with no orders)?
-- Scope: Post-launch, cleaned, DELIVERED orders.
-- Revenue = 0.22 * (GMV - discount) + actual delivery_fee (cost_sheet.json literal).
-- Night fixed cost = full 896 enabled store-night ledger (INR 2,060,800.00), including empty nights.
-- Day orders NEVER receive night store fixed cost.
WITH night_ledger AS (
  SELECT
    SUM(fixed_cost_inr) AS total_night_fixed_cost_inr,
    SUM(is_empty_night) AS empty_store_nights,
    SUM(unallocated_empty_cost_inr) AS empty_night_cost_inr
  FROM vw_night_store_cost_ledger
),
order_agg AS (
  SELECT
    is_night,
    COUNT(*) AS orders,
    SUM(net_revenue) AS net_revenue_inr,
    SUM(rider_cost_per_order) AS rider_cost_inr,
    SUM(packaging_cost_per_order) AS packaging_cost_inr,
    SUM(variable_contribution) AS variable_contribution_inr
  FROM vw_order_economics
  WHERE is_post_launch = 1
  GROUP BY is_night
)
SELECT
  CASE WHEN oa.is_night = 1 THEN 'night' ELSE 'day' END AS period,
  oa.orders,
  ROUND(oa.net_revenue_inr, 2) AS net_revenue_inr,
  ROUND(oa.rider_cost_inr, 2) AS rider_cost_inr,
  ROUND(oa.packaging_cost_inr, 2) AS packaging_cost_inr,
  ROUND(oa.variable_contribution_inr, 2) AS variable_contribution_inr,
  ROUND(oa.variable_contribution_inr / oa.orders, 2) AS var_cm_per_order_inr,
  ROUND(CASE WHEN oa.is_night = 1 THEN nl.total_night_fixed_cost_inr ELSE 0 END, 2) AS night_store_fixed_cost_inr,
  ROUND(oa.variable_contribution_inr - CASE WHEN oa.is_night = 1 THEN nl.total_night_fixed_cost_inr ELSE 0 END, 2) AS total_contribution_inr,
  ROUND((oa.variable_contribution_inr - CASE WHEN oa.is_night = 1 THEN nl.total_night_fixed_cost_inr ELSE 0 END) / oa.orders, 2) AS cm_per_order_inr
FROM order_agg oa
CROSS JOIN night_ledger nl
ORDER BY period DESC;
```

### Q07 — Which city has the most negative contribution margin per night order?
- **Scope:** Post-launch, cleaned, DELIVERED night orders, including ALL enabled store-nights (empty nights included).
- **Result:** **Hyderabad** at **₹-52.14 / night order** (incl. empty store-nights)
- **Source Path:** `sql/q07.sql` (cross-checked in `src/day2_analysis.py` → `reports/day2_results.json`)
- **Shared Views Used:** `sql/02_create_views.sql`

```sql
-- Q7: Which city has the most negative contribution margin per night order?
-- Scope: Post-launch, cleaned, DELIVERED night orders, including ALL enabled store-nights
--        (empty store-nights included in each city's fixed cost ledger).
SELECT
  city,
  enabled_store_nights,
  empty_store_nights,
  night_orders,
  ROUND(orders_per_enabled_store_night, 2) AS orders_per_store_night,
  ROUND(var_cm_per_order, 2) AS var_cm_per_order_inr,
  ROUND(total_fixed_cost_inr, 2) AS total_fixed_cost_inr,
  ROUND(total_contribution_incl_empty_inr, 2) AS total_contribution_inr,
  ROUND(cm_per_order_incl_empty_inr, 2) AS cm_per_order_inr
FROM vw_city_night_breakeven
ORDER BY cm_per_order_incl_empty_inr ASC;
```

### Q08 — Night repeat rate: of customers with at least one night order since launch, what % placed 2 or more?
- **Scope:** Post-launch, cleaned, DELIVERED night orders.
- **Result:** **85.7159%** (7,687 / 8,968 night customers)
- **Source Path:** `sql/q08.sql` (cross-checked in `src/day2_analysis.py` → `reports/day2_results.json`)
- **Table Used:** `fact_delivered_orders` / `audit_metrics`

```sql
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
```

### Q09 — Refund rate (refunded GMV as % of GMV) for night and for day orders since launch.
- **Scope:** Post-launch, cleaned, DELIVERED orders. Refunds attributed to parent order IST timestamp and city.
- **Result:** Night: **2.7188%** (₹378,998.28 / ₹13,940,154.26) | Day: **1.8104%** (₹1,503,782.75 / ₹83,063,651.18)
- **Source Path:** `sql/q09.sql` (cross-checked in `src/day2_analysis.py` → `reports/day2_results.json`)
- **Table Used:** `fact_delivered_orders` / `audit_metrics`

```sql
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
```

### Q10 — How many duplicate order rows did you remove?
- **Scope:** Raw orders.csv cleaning audit (reports/data_profile.json -> audit_metrics). Reports total canonical duplicates (3,702) alongside exact raw copies (1,133) and representation copies (2,569).
- **Result:** **3,702** total canonical duplicate rows removed (**1,133** exact raw + **2,569** representation copies with 0 business conflicts)
- **Source Path:** `sql/q10.sql` (cross-checked in `src/day2_analysis.py` → `reports/day2_results.json`)
- **Table Used:** `fact_delivered_orders` / `audit_metrics`

```sql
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
```

### Q11 — How many raw rows have timestamps stamped in UTC?
- **Scope:** Full raw orders.csv BEFORE any exclusions or deduplication (created_at ending in 'Z').
- **Result:** **102,224** raw rows stamped in UTC (`...Z`, 100% `legacy_pos`)
- **Source Path:** `sql/q11.sql` (cross-checked in `src/day2_analysis.py` → `reports/day2_results.json`)
- **Table Used:** `fact_delivered_orders` / `audit_metrics`

```sql
-- Q11: How many raw rows have timestamps stamped in UTC?
-- Scope: Full raw orders.csv BEFORE any exclusions or deduplication (created_at ending in 'Z').
SELECT
  metric_key,
  metric_value,
  metric_note
FROM audit_metrics
WHERE metric_key = 'raw_utc_z_rows';
```

### Q12 — Experiment: how many night orders per assigned user did the free-delivery group and the control group place since launch, and what is the % lift?
- **Scope:** ALL 42,000 assigned users (LEFT JOIN post-launch delivered night counts, zeros included).
- **Result:** Free delivery: **0.746706** (15,754 / 21,098) | Control: **0.650129** (13,589 / 20,902) | Lift: **+14.8550%**
- **Source Path:** `sql/q12.sql` (cross-checked in `src/day2_analysis.py` → `reports/day2_results.json`)
- **Shared Views Used:** `sql/02_create_views.sql`

```sql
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
```
