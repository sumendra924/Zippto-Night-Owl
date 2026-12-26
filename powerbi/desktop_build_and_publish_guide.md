# Power BI Desktop Build & Publishing Guide (Manual Steps Clearly Marked)

> **Honest status:** Power BI Desktop was **not installed** in this environment, so **no `.pbix` file or Power BI live URL was generated or faked**. Every view, theme JSON, star schema, DAX measure, and QA matrix is ready below — AND our live interactive **Streamlit fallback (`app.py`)** implements the exact same 4 pages, visuals, filters, and verified figures.

## Exact Manual Steps in Power BI Desktop
1. **Canvas & Theme:** Set every page to **16:9 (1280×720)**. Import `powerbi/zippto_theme.json` (*View → Themes → Browse for themes*).
2. **Import Data:** Use `powerbi/power_query_steps.m` (Option A: MySQL 8 `vw_pbi_*` views; Option B: `dashboard_data/*.csv`). Also import `repeat_exact.csv`, `weekly_experiment.csv`, `outcomes_experiment.csv`, `cleaning_audit.csv`.
3. **Relationships (Model view):** Configure **single-direction (`1:*`)** relationships exactly as shown in `powerbi/star_schema.md`. Leave `repeat_exact`, `weekly_experiment`, `outcomes_experiment`, and `cleaning_audit` unconnected.
4. **Add Measures:** Paste all measures from `powerbi/dax_measures.md` into a dedicated `_Measures` table. Format currencies as `₹#,##0.00` (per order) / `₹#,##0` (totals).
5. **Synced Slicers (Top Bar on Pages 1–3):**
   - `dim_city[city]` (Single-select or All)
   - `dim_hour[hour_band]` (All / `night_00_04` / `day_06_22` / `late_evening_22_24` / `early_morning_04_06`)
   - `dim_date[launch_week]` (All / W1–W8)
   - `dim_experiment_arm[experiment_group]` (All / `free_delivery` / `control`)
   - Add a **Reset Filters** bookmark button clearing all 4 slicers to default (`All`).
6. **Page Layouts:**
   - **Page 1 — Executive Overview ("Do nights pay for themselves?"):** 6 KPI cards (`Total Orders`, `Gross GMV`, `Gross AOV`, `CM per Order`, `Night Repeat Rate %`, `On-Time %`), Day vs Night comparison matrix, Waterfall chart (`Goods Margin → Delivery Fees → Rider → Packaging → Fixed Cost → Total CM`).
   - **Page 2 — City Economics & Drill-Through:** Matrix heatmap (`dim_city[city]` × `dim_hour[hour_ist]`, value `[Variable CM per Order]`), Clustered bar (`Obs Orders per Store-Night` vs `Req Orders per Store-Night`), **Drill-through target page**: `City → Store → Date` (`fact_store_night_ledger`) showing **all 896 store-nights including idle nights** (`night_orders = 0`).
   - **Page 3 — Free-Delivery Experiment:** KPI callouts (`+14.85%` lift, `₹−12.48/user` night var CM, `p < 0.0001`), outcomes table with 95% CIs (`outcomes_experiment`), line + error-bar chart (`weekly_experiment`, W1–W8 novelty decay!).
   - **Page 4 — Audit & Definitions:** Sequential row waterfall (`cleaning_audit`), KPI glossary tooltip table, SQL query IDs (`q01`–`q12`), fixed-cost filter rules.
7. **Publish to Web (Check Tenant Permission First!):**
   - Follow `docs/powerbi_access_checklist.md`. Only works with a **work/school Microsoft 365 account** where tenant admins allow **Publish to web (public)**.
   - Never publish raw/customer-level tables — only this zero-PII public model.
   - If blocked → deploy `app.py` to **Streamlit Community Cloud** (free, public GitHub repo, zero login required!).
