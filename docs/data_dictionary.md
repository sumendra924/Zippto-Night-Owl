# Data Dictionary — Zippto Night Owl (Day 1 Clean Layer)

All raw input files in `DATA_DIR` are treated as **read-only**. Cleaned tables are written locally under `data/clean/` (gitignored).

## `fact_delivered_orders.csv`
**Grain:** One row per cleaned, non-test, **delivered** order (`order_id` unique).

| Column | Type | Description |
|---|---|---|
| `order_id` | string (PK) | Unique order identifier (prefix `O`; test prefix `T` excluded). |
| `customer_id` | string (FK) | References `dim_customers.customer_id` and `dim_experiment_assignment.customer_id`. |
| `store_id` | string (FK) | References `dim_stores.store_id`. |
| `rider_id` | string (FK) | References `dim_riders.rider_id`. |
| `city` | string | Canonical city matching `dim_stores.city` (`Bengaluru`, `Gurugram`, `Hyderabad`, `Mumbai`). |
| `city_raw` | string | Original uncleaned city spelling from `orders.csv` (for auditability). |
| `store_night_enabled` | bool | Whether the fulfilling store is enabled for 00:00–04:00 IST delivery (`dim_stores.night_enabled`). |
| `created_at_ist_str` | datetime string | Order timestamp in `Asia/Kolkata` (`YYYY-MM-DD HH:MM:SS`, naive IST for MySQL `DATETIME` load). |
| `created_at_ist_iso` | ISO-8601 string | Order timestamp in `Asia/Kolkata` with explicit `+05:30` offset. |
| `created_at_raw` | string | Original timestamp string from kept raw row. |
| `source_system_kept` | string | `app` (naive IST) or `legacy_pos` (UTC `...Z`). On cross-source duplicates, `app` is retained deterministically. |
| `is_utc_z` | bool | Whether the kept raw row's `created_at` ended with `Z`. |
| `order_date_ist` | date string | Local calendar date in `Asia/Kolkata` (`YYYY-MM-DD`). |
| `hour_ist` | int (0–23) | Hour of day in `Asia/Kolkata`. |
| `hour_band` | string | `night_00_04` (`[0,4)`), `early_morning_04_06` (`[4,6)`), `day_06_22` (`[6,22)`), `late_evening_22_24` (`[22,24)`). |
| `week_number` | int (1–16) | Project week starting Monday `2026-08-03 IST` (Weeks 1–8 pre-launch; Weeks 9–16 post-launch). |
| `launch_week` | int (1–8, nullable) | `week_number - 8` for post-launch orders; null pre-launch. |
| `is_night` | bool | `True` iff order placed in `[00:00, 04:00)` IST. |
| `is_post_launch` | bool | `True` iff `created_at_ist >= 2026-09-28 00:00:00 IST`. |
| `status` | string | Constant `DELIVERED` in this fact table. |
| `gmv` | decimal(10,2) | Gross Merchandise Value (INR) before discount and refund. |
| `discount` | decimal(10,2) | Promo discount (INR). Guaranteed `0 <= discount <= gmv`. |
| `delivery_fee` | decimal(10,2) | Actual delivery fee charged (INR). `0.0` when waived. |
| `promo_code` | string (nullable) | `NIGHT15`, `SAVE15`, or null. |
| `promised_minutes` | int | Promised delivery SLA (`10` or `15` minutes). |
| `delivered_minutes` | float | Actual delivery time in minutes (`> 0`). |
| `is_on_time` | bool | `True` iff `delivered_minutes <= promised_minutes`. |
| `refund_amount` | decimal(10,2) | Positive sum of valid refunds joined from `orders_refunds.csv` (`0.0` if unrefunded). |
| `refund_count` | int | Number of deduplicated refund events linked to this parent order. |
| `has_refund` | bool | `True` iff `refund_count > 0`. |
| `net_gmv` | decimal(10,2) | `gmv - refund_amount`. |
| `is_test` | bool | Constant `False` in this fact table. |

## Supporting Archived Tables (Separated Before `DELIVERED` Filter)
- `orders_refunds.csv`: Deduplicated valid refund events (`status='REFUNDED'`, terminal `-R` stripped to `parent_order_id`, positive `refund_amount`, both refund and parent IST timestamps retained).
- `orders_cancelled.csv`: Deduplicated non-test cancelled orders (`status='CANCELLED'`, null `delivered_minutes`).
- `orders_test.csv`: Deduplicated test orders (`is_test=True`, prefix `T`, `gmv=1.0`).

## Dimension & Cost Tables
- `dim_customers.csv`: `42,000` unique customers (`customer_id`, `city`, `signup_date`).
- `dim_stores.csv`: `28` unique stores (`store_id`, `city`, `night_enabled`; 4 night-enabled stores per city = 16 total).
- `dim_riders.csv`: `240` unique riders (`rider_id`, `city`; 60 per city).
- `dim_experiment_assignment.csv`: `42,000` unique customer assignments (`customer_id`, `experiment_group` in `{free_delivery, control}`, `assigned_at='2026-09-28'`).
- `dim_cost_rider_by_hour.csv`: 24 rows (`hour` 0–23, `rider_cost_per_order`: `₹58` for 0–3, `₹42` for 4–5 & 22–23, `₹34` for 6–21).

## Audit Outputs (Aggregate Only — Safe for Public Repo)
- `reports/cleaning_audit.csv` (and local `data/audit/cleaning_audit.csv`): Separates `sequential` removals from `overlapping_raw_check` diagnostics.
- `reports/data_profile.json`: Machine-readable profile, regression checks, financial conservation checks, and real walkthrough examples (no customer IDs).
- `reports/day1_data_quality_audit.md`: Narrative audit report.
