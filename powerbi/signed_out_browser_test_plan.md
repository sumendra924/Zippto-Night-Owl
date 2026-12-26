# Signed-Out Browser Test Plan (Incognito QA)

Run this exact checklist on **whichever public URL you submit** (Power BI Publish to web **or** Streamlit Community Cloud).

## Pre-flight
- [ ] Open a **fresh Incognito / Private browser window** (not logged in to GitHub, Microsoft, or Streamlit).
- [ ] Confirm **zero login prompt** appears — dashboard loads directly to Page 1 (`All Cities`, `Weeks 1–8 post-launch`).

## Visual & Filter Checks (Match Against `reports/tables/dashboard_qa_matrix.csv`)
- [ ] **Default (All):** `173,726` orders | Gross GMV `₹97,003,805.44` | Fixed cost `₹2,060,800` | CM/order matches QA matrix.
- [ ] **Filter `hour_band = night_00_04`:** `29,343` orders | Gross AOV `₹475.08` | CM/order **`₹−21.52`** | Repeat **`85.72%`** | On-Time **`80.31%`**.
- [ ] **Filter `city = Hyderabad` + `night_00_04`:** `5,061` orders | CM/order **`₹−52.14`**.
- [ ] **Filter `city = Bengaluru` + `night_00_04`:** `10,070` orders | CM/order **`₹−1.77`**.
- [ ] **Filter `experiment_group = free_delivery` + `night_00_04`:** Fixed cost shows **`₹0` (shared unallocated across arms)**, `15,754` orders.
- [ ] **Zero-order slice (`hour_band = early_morning_04_06`):** Shows **`0` orders** and clean blank/empty message — **no division-by-zero errors or crashes!**
- [ ] **Reset Filters button:** Restores `All` defaults cleanly.
- [ ] **Page 2 drill-through:** City → Store → Date table shows all 16 enabled stores across 56 dates (`896` rows).
- [ ] **Page 3 experiment:** `+14.85%` lift, `₹−12.48/user` night var CM, weekly novelty decay W1 (`+36.6%`) → W8 (`−0.0%`).
- [ ] **Page 4 audit:** Shows `340,249 → 316,981` row reconciliation and zero customer IDs anywhere.
- [ ] **Mobile / narrow viewport check:** No clipped numbers or overlapping legends.
