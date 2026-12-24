# Day 1 Data Quality & Cleaning Audit

## 1. Executive Summary

- **Raw order rows ingested:** `340,249`
- **Final delivered fact rows (all 16 weeks):** `316,981` (one row per delivered `order_id`)
- **Post-launch delivered orders (≥ 2026-09-28 00:00 IST):** `173,726` (`29,343` night `[00:00, 04:00)` IST + `144,383` day)
- **Pre-launch delivered orders:** `143,255` (`0` night orders)
- **Night deliveries in non-night-enabled stores:** `0`
- **Gross GMV (all 16 weeks, delivered):** ₹`179,631,206.20` | **Refunds joined:** ₹`3,374,553.45` | **Net GMV:** ₹`176,256,652.75`
- **Date coverage (IST, delivered):** `2026-08-03T06:00:31+05:30` to `2026-11-22T23:59:33+05:30`

## 2. Raw Regression Checks

| Check | Expected | Actual | Match |
|---|---:|---:|:---:|
| `raw_rows` | 340,249 | 340,249 | PASS |
| `raw_utc_z_rows` | 102,224 | 102,224 | PASS |
| `raw_test_flag_rows` | 917 | 917 | PASS |
| `raw_refund_rows` | 10,128 | 10,128 | PASS |
| `raw_exact_duplicate_rows` | 1,133 | 1,133 | PASS |

## 3. Critical Discovery: Exact Duplicates (1,133) vs Canonical Duplicates (3,702)

A naive `df.drop_duplicates()` removes only **`1,133`** rows. Checking `order_id` uniqueness revealed **`2,569` additional repeated `order_id` rows** (total **`3,702`** duplicate rows across raw `orders.csv`).

- **Root cause:** Duplicates were injected *before* city-spelling aliases and UTC/IST `source_system` representation varied. Across all 2,569 non-exact repeated `order_id` pairs, **only raw `city`, `created_at` string format, and `source_system` differed**; **0 conflicts** existed on any business field (`customer_id`, `store_id`, `rider_id`, canonical city, IST timestamp, `status`, `gmv`, `discount`, `delivery_fee`, `promo_code`, `promised_minutes`, `delivered_minutes`, `is_test`).
- **Why this matters critically:** Leaving the 2,569 representation duplicates in would inflate delivered orders by **2,413** and leave **81 duplicate refund rows** — creating **51 false over-refunds** where refunded rupees exceed parent GMV!
- **Exact breakdown of removed duplicates:**
  - Exact raw duplicates (step 4): `{'CANCELLED/test=False': 37, 'CANCELLED/test=True': 1, 'DELIVERED/test=False': 1048, 'DELIVERED/test=True': 5, 'REFUNDED/test=False': 42}`
  - Representation duplicates (step 5): `{'CANCELLED/test=False': 64, 'DELIVERED/test=False': 2413, 'DELIVERED/test=True': 11, 'REFUNDED/test=False': 81}`

## 4. Sequential Cleaning Waterfall (Non-Overlapping Removals)

| Step | Issue | Rows Before | Affected | Removed | Rows After | Fix Applied |
|---:|---|---:|---:|---:|---:|---|
| 1 | Raw ingestion | 340,249 | 340,249 | 0 | 340,249 | Loaded with explicit string/float dtypes; no raw rows altered. |
| 2 | Mixed UTC/IST timestamps | 340,249 | 102,224 | 0 | 340,249 | Converted Z timestamps from UTC to Asia/Kolkata; localized naive app timestamps as Asia/Kolkata. |
| 3 | Non-canonical city spellings & whitespace | 340,249 | 102,359 | 0 | 340,249 | Trimmed spaces, lowercased, mapped aliases (BLR/Bangalore, Bombay, Gurgaon, Hyd) -> canonical store cities. |
| 4 | Exact duplicate raw rows | 340,249 | 1,133 | 1,133 | 339,116 | Dropped exact redundant copies while preserving first occurrence. |
| 5 | Representation duplicate order_ids (post-normalization) | 339,116 | 2,569 | 2,569 | 336,547 | Kept 1 row per order_id (preferring source_system='app', then earliest raw row). |
| 6 | Test orders (is_test=True) | 336,547 | 900 | 900 | 335,647 | Removed from analytical fact and archived separately to data/clean/orders_test.csv. |
| 7 | Refund event rows (status='REFUNDED') | 335,647 | 10,005 | 10,005 | 325,642 | Preserved in data/clean/orders_refunds.csv, stripped terminal '-R', aggregated positive amounts by parent, left-joined once onto parent DELIVERED orders using parent IST timestamp and city. |
| 8 | Cancelled orders (status='CANCELLED') | 325,642 | 8,661 | 8,661 | 316,981 | Separated and archived to data/clean/orders_cancelled.csv before building delivered-order fact. |
| 9 | Left-join aggregated refunds to delivered fact | 316,981 | 10,005 | 0 | 316,981 | Added refund_amount (>=0), refund_count, has_refund. Verified 0 row inflation, 0 GMV drift, exact refund conservation. |

## 5. Overlapping Raw Diagnostic Checks (Do Not Sum)

| # | Check | Affected Raw Rows | Notes |
|---:|---|---:|---|
| 1 | Raw UTC ('Z') timestamps | 102,224 | 100% legacy_pos; flips 10,423 dates, 17,710 night flags, 201 launch flags on raw rows vs naive parsing. |
| 2 | Non-canonical city spellings | 102,359 | Includes 20,665 leading/trailing whitespace variants; mapped BLR/Bangalore, Bombay, Gurgaon, Hyd. |
| 3 | Exact duplicate raw rows | 1,133 | Matches expected regression check of 1,133 excess exact copies. |
| 4 | All repeated order_ids (raw) | 3,702 | 1,133 exact + 2,569 representation duplicates (post-normalization conflicts=0). |
| 5 | Test orders (is_test=True) | 917 | Exact match to 917 rows absent from customers.csv & experiment_assignment.csv. |
| 6 | Refund rows (status='REFUNDED') | 10,128 | Unique after dedup: 10,005 (81 representation + 42 exact dups removed before aggregation to avoid 51 bogus over-refunds!). |
| 7 | Cancelled orders (status='CANCELLED') | 8,793 | Unique non-test after dedup: 8,661. |
| 8 | Raw discount > gmv (non-refund) | 171 | 100% are test orders (171 test, 0 non-test). |
| 9 | Raw gmv <= 10 (non-refund) | 917 | 100% correspond to is_test=True (gmv=1.0). |
| 10 | Raw gmv >= 3,000 | 14 | Retained as plausible large grocery baskets; inspect in Day 2 sensitivity if desired. |
| 11 | Missing customer_id join (raw) | 917 | 100% test orders (0 non-test missing). |
| 12 | Order vs customer city mismatch (raw, non-test) | 0 | 0 mismatches after canonicalization. |
| 13 | Order vs store city mismatch (raw) | 0 | 0 mismatches after canonicalization. |
| 14 | Order vs rider city mismatch (raw) | 0 | 0 mismatches after canonicalization. |
| 15 | Null delivered_minutes on DELIVERED | 0 | 0 missing delivery times on delivered orders. |
| 16 | Impossible delivered_minutes <= 0 | 0 | 0 impossible delivery durations. |
| 17 | Impossible promised_minutes <= 0 | 0 | 0 impossible promised durations. |
| 18 | Over-refunds after canonical dedup | 0 | 0 over-refunds once the 123 duplicate refund rows are removed (naive exact-dedup leaves 81 dup refunds -> 51 false over-refunds). |

## 6. Timezone Conversion Audit (UTC vs IST)

- Raw timestamps stamped in UTC (`...Z`): **`102,224`** (100% `legacy_pos`)
- Raw naive IST timestamps: **`238,025`** (100% `app`)
- **Impact of naive parsing (ignoring `Z`) vs proper UTC → `Asia/Kolkata` conversion:**
  - All raw rows: **10,423** calendar dates changed, **17,710** night `[00:00, 04:00)` flags flipped, **201** launch-eligibility flags flipped.
  - Final delivered fact: **8,769** dates changed, **15,484** night flags flipped, **171** launch-eligibility flags flipped.

## 7. City Normalization Audit

| Raw City | Canonical City | Raw Rows |
|---|---|---:|
| `Bengaluru` | `Bengaluru` | 80,300 |
| `bengaluru ` | `Bengaluru` | 11,624 |
| `Bangalore` | `Bengaluru` | 11,578 |
| `BLR` | `Bengaluru` | 11,501 |
| `Gurugram` | `Gurugram` | 42,640 |
| `Gurgaon` | `Gurugram` | 9,228 |
| `gurugram` | `Gurugram` | 9,088 |
| `Hyderabad` | `Hyderabad` | 42,111 |
| `hyderabad ` | `Hyderabad` | 9,041 |
| `Hyd` | `Hyderabad` | 9,035 |
| `Mumbai` | `Mumbai` | 72,839 |
| `Bombay` | `Mumbai` | 15,687 |
| `mumbai` | `Mumbai` | 15,577 |

## 8. Refund Linkage Audit

- Raw refund rows: `10,128` → after exact + canonical dedup: **`10,005`**
- Unique parent orders refunded: **`10,005`**
- Unmatched refunds: `0` | Excluded (non-delivered/test) parents: `0`
- Multi-refund parents (after dedup): `0` | Over-refunds: `0`
- City mismatches (refund vs parent): `0`
- Refund timestamp lag vs parent: **360 minutes (+6 hours)**
- If refund's own timestamp were used instead of parent's: **3,845** dates and **4,303** night classifications would be wrong.
- Conservation check: GMV drift = `₹0.000000`, refund drift = `₹0.000000`.

## 9. Worked Walkthroughs (Real Dataset Rows)

### A. Midnight UTC → IST Conversion (Crosses Launch & City Alias)
- **Order ID:** `O0165462` (`legacy_pos`)
- **City:** `Bangalore` → `Bengaluru`
- **Raw timestamp:** `2026-09-27T21:24:16Z` (UTC)
- **Converted IST:** `2026-09-28T02:54:16+05:30` (+05:30)
- **Effect:** Under naive parsing it looks like **pre-launch day** (`is_night=False`, `is_post_launch=False`). After converting to IST it is **post-launch night** (`is_night=True`, `is_post_launch=True`).
- **Order value:** GMV ₹563.62, discount ₹0.00, delivery fee ₹25.00.

### B. Refund Event Linkage (Night → Day Flip Prevented)
- **Refund row ID:** `O0165463-R` → stripped terminal `-R` → parent **`O0165463`** (Hyderabad)
- **Refund row timestamp:** `2026-09-30 07:05:34+05:30` (daytime, +360 min after order)
- **Parent order timestamp:** `2026-09-30 01:05:34+05:30` (**night** `[00:00, 04:00)` IST)
- **Amounts:** Refund row GMV = ₹-87.50 → positive refund = ₹87.50; parent GMV = ₹273.44 → net GMV = **₹185.94**.
- **Why it matters:** Attributing the refund to the refund row's own timestamp would misclassify a **night** refund as a **day** refund.

## 10. Dimension & Cost File Readiness

- `customers.csv`: `42,000` rows, unique PK, 0 nulls, signups `2025-06-30` to `2026-08-03`.
- `stores.csv`: `28` stores (`16` night-enabled = 4 per city).
- `riders.csv`: `240` riders (60 per city), unique PK, 0 nulls.
- `experiment_assignment.csv`: `42,000` rows (`{'free_delivery': 21098, 'control': 20902}`), all assigned `2026-09-28`, 1:1 with `customers.csv`.
- `cost_rider_by_hour.csv`: 24 complete hours (0–23), rates `[34.0, 42.0, 58.0]`.
- `cost_sheet.json`: gross margin `22%`, packaging `₹7.0/order`, night store cost `₹2,300/store-night`.
