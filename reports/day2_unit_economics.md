# Day 2 Unit Economics, Store-Night Ledger & Break-Even Analysis

## 1. Executive Takeaway

- **Night orders (post-launch):** `29,343` delivered orders.
- **Literal `cost_sheet.json` economics:** Revenue = `0.22 × (GMV − discount) + delivery_fee`, minus IST-hour rider cost and `₹7` packaging.
- **Night variable CM / order:** **₹48.71** | **Day variable CM / order:** **₹97.17**
- **Night fully loaded CM / order (incl. all 896 store-nights = ₹2,060,800.00):** **₹-21.52** (total night contribution: **₹-631,513.43**).
- **Day CM / order (₹0 night store cost allocated):** **₹97.17**.
- **Net-GMV sensitivity (replacing GMV with `gmv − refund_amount` in revenue):** Night fully loaded CM/order = **₹-24.36** (total: ₹-714,893.05); orders where `net_gmv < discount`: `275` (literal vs floored-at-0 difference across all weeks: `₹1,863.74`).

## 2. Night Store Fixed-Cost Ledger (896 Store-Nights Verified)

- **Calendar:** `56` inclusive dates (`2026-09-28` to `2026-11-22` IST) × `16` night-enabled stores = **`896` store-nights**.
- **Fixed cost rate:** ₹`2,300.00` per enabled store-night → **`₹2,060,800.00`** total.
- **Active store-nights (≥1 delivery):** `896` → ₹`2,060,800.00` allocated across night deliveries.
- **Empty store-nights (0 deliveries):** **`0`** → ₹`0.00` preserved in the cost ledger (NEVER dropped, NEVER assigned to day orders).

## 3. Post-Launch Night Contribution Waterfall

| Step | Total (₹) | Per Order (₹) | Type |
|---|---:|---:|---|
| 1. Gross GMV (reference) | ₹13,940,154.26 | ₹475.08 | reference |
| 2. Promo discounts (reference) | ₹-318,078.94 | ₹-10.84 | reference |
| 3. Goods margin (22% of GMV-discount) | ₹2,996,856.57 | ₹102.13 | component |
| 4. Delivery fees collected | ₹339,725.00 | ₹11.58 | component |
| 5. Net revenue | ₹3,336,581.57 | ₹113.71 | subtotal |
| 6. Rider cost (IST hour rate) | ₹-1,701,894.00 | ₹-58.00 | component |
| 7. Packaging cost (INR 7/order) | ₹-205,401.00 | ₹-7.00 | component |
| 8. Variable contribution | ₹1,429,286.57 | ₹48.71 | subtotal |
| 9. Active store-night fixed cost | ₹-2,060,800.00 | ₹-70.23 | component |
| 10. Empty store-night fixed cost | ₹0.00 | ₹0.00 | component |
| 11. Total night contribution | ₹-631,513.43 | ₹-21.52 | total |

![Night Contribution Waterfall](figures/day2_contribution_waterfall.png)

## 4. Break-Even Table by City (All Enabled Store-Nights)

| City | Store-Nights | Empty Nights | Night Orders | Obs Orders/Night | Var CM/Order (₹) | Req Orders/Night | Gap | Total CM incl. Empty (₹) | CM/Order incl. Empty (₹) | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Hyderabad | 224 | 0 | 5,061 | 22.59 | ₹49.65 | 46.32 | -23.73 | ₹-263,896.17 | ₹-52.14 | Below break-even |
| Gurugram | 224 | 0 | 5,239 | 23.39 | ₹47.68 | 48.23 | -24.85 | ₹-265,379.95 | ₹-50.65 | Below break-even |
| Mumbai | 224 | 0 | 8,973 | 40.06 | ₹48.01 | 47.91 | -7.85 | ₹-84,421.58 | ₹-9.41 | Below break-even |
| Bengaluru | 224 | 0 | 10,070 | 44.96 | ₹49.39 | 46.57 | -1.61 | ₹-17,815.72 | ₹-1.77 | Below break-even |

![Break-Even Gap by City](figures/day2_breakeven_gap.png)

## 5. City × IST Hour Heatmap & Hour Breakdown Bridge

![City x IST Hour Heatmap](figures/day2_city_hour_heatmap.png)

### Night Hour Breakdown (Bridging to Exact Total Contribution)

| IST Hour | Orders | Net Revenue (₹) | Rider Cost (₹) | Packaging (₹) | Var CM (₹) | Var CM/Order (₹) | Active Fixed Allocated (₹) | CM After Active Fixed (₹) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 00:00 | 12,281 | ₹1,398,222.61 | ₹712,298.00 | ₹85,967.00 | ₹599,957.61 | ₹48.85 | ₹860,804.01 | ₹-260,846.40 |
| 01:00 | 8,796 | ₹995,672.93 | ₹510,168.00 | ₹61,572.00 | ₹423,932.93 | ₹48.20 | ₹616,061.38 | ₹-192,128.45 |
| 02:00 | 5,303 | ₹604,185.41 | ₹307,574.00 | ₹37,121.00 | ₹259,490.41 | ₹48.93 | ₹373,785.71 | ₹-114,295.30 |
| 03:00 | 2,963 | ₹338,500.62 | ₹171,854.00 | ₹20,741.00 | ₹145,905.62 | ₹49.24 | ₹210,148.90 | ₹-64,243.27 |

- **Exact reconciliation bridge:** `Sum(CM after active fixed) − Empty store-night cost (₹0.00) = ₹-631,513.43` (exact match to Q6).
- **Why closing a single slow hour (e.g., 03:00–04:00) may save NO fixed cost:** The ₹2,300/store-night cost is a **step-fixed shift/store-opening commitment** for keeping the dark store open overnight. Closing only 03:00–04:00 removes that hour's orders and rider/packaging variable costs, *not* the ₹2,300 store-night fee — unless store lease/shift staffing is redesigned into partial-night shifts.

## 6. Experiment Arm Breakdown (Night Orders — Descriptive Bridge)

| Arm | Night Orders | Avg Fee (₹) | Net Revenue (₹) | Var CM (₹) | Var CM/Order (₹) | Active Fixed Allocated (₹) | CM After Active Fixed (₹) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `control` | 13,589 | ₹25.00 | ₹1,725,602.99 | ₹842,317.99 | ₹61.99 | ₹955,309.47 | ₹-112,991.48 |
| `free_delivery` | 15,754 | ₹0.00 | ₹1,610,978.58 | ₹586,968.58 | ₹37.26 | ₹1,105,490.53 | ₹-518,521.94 |

- *Note:* Empty store-nights (`₹0.00`) are unallocated to individual experiment arms and subtracted at total level. For **causal** experiment economics, Day 3 compares **per assigned user** (including zeros) and separates incremental variable contribution from shared fixed costs.

## 7. What Would Change the CFO Decision? (Levers)

- Current overall night variable CM / order: **₹48.71** vs fixed cost burden of **₹70.23/order** (gap: **₹21.52/order**).
- To break even on volume alone across all 896 store-nights at current variable CM: need **`47.22`** orders/store-night vs observed **`32.75`**.
- Equivalent unit-economic shift per order (at current volume): **+₹97.83** higher basket GMV (at 22% goods margin), OR **₹21.52** combined fee increase / rider cost reduction per order.
- Eliminating all empty store-nights saves only **₹0.00** (`0` store-nights) — **not** enough on its own if variable/active-store deficits dominate.
