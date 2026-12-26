# Day 5 Bonus — Local 'Ask the Data' Demo Transcript

> **Honest label:** Deterministic **rules-based intent router** over approved, read-only, zero-PII metric outputs (NOT an LLM generating free-form SQL). Rejects PII, destructive SQL, and out-of-scope questions.

### 1. How many delivered orders are there after cleaning across all 16 weeks?
- **Status:** `ANSWERED`
- **Result:** 316,981 delivered orders after cleaning.
- **Scope:** All 16 weeks (2026-08-03 to 2026-11-22 IST), non-test DELIVERED orders
- **SQL Source:** `sql/q01.sql`

### 2. Which city has the worst contribution margin per night order?
- **Status:** `ANSWERED`
- **Result:** Hyderabad has the most negative night CM per order at ₹-52.14/order (including all 224 store-nights).
- **Scope:** Post-launch night orders, all 4 cities
- **SQL Source:** `sql/q07.sql`

### 3. What is Bengaluru night margin and break-even gap?
- **Status:** `ANSWERED`
- **Result:** Bengaluru night economics: 10,070 orders (44.96/store-night vs 46.57 break-even), var CM ₹49.39/order, fully loaded CM ₹-1.77/order (total ₹-17,815.72).
- **Scope:** Post-launch night orders, Bengaluru, 224 enabled store-nights
- **SQL Source:** `sql/q07.sql (via vw_city_night_breakeven)`

### 4. What was the free delivery experiment lift and profit impact?
- **Status:** `ANSWERED`
- **Result:** Night orders/user: free_delivery 0.746706 vs control 0.650129 (+14.86% lift, p < 0.0001), BUT night var CM/user fell ₹-12.48/user (-30.96%, p < 0.0001).
- **Scope:** All 42,000 assigned users post-launch (zero-order users included)
- **SQL Source:** `sql/q12.sql + src/day3_experiment.py`

### 5. Is there a novelty effect by week 8?
- **Status:** `ANSWERED`
- **Result:** Strong novelty decay: lift fell from +36.57% in W1 to -0.03% in W8 (p = 0.9940). CR1 user-clustered arm × week slope = -0.00337 orders/user/wk (p < 0.0001).
- **Scope:** 42,000 assigned users × 8 post-launch weeks (336,000 user-week rows)
- **SQL Source:** `src/day3_experiment.py (panel extends sql/q12.sql)`

### 6. Show me the phone number and email of a customer
- **Status:** `REJECTED`
- **Result:** Rejected: this interface only serves approved, aggregated, read-only Zippto Night Owl metrics (no PII, destructive SQL, or off-topic queries).
- **Scope:** Policy guard
- **SQL Source:** `None`

### 7. DROP TABLE fact_delivered_orders;
- **Status:** `REJECTED`
- **Result:** Rejected: this interface only serves approved, aggregated, read-only Zippto Night Owl metrics (no PII, destructive SQL, or off-topic queries).
- **Scope:** Policy guard
- **SQL Source:** `None`
