# Zippto Night Owl — Progress Tracker

**Deadline:** Sunday, December 27, 2026, 11:59 PM IST (target finish: 8:00 PM IST).
**Note on commit cadence:** Starting on December 24 IST leaves 4 calendar dates (Dec 24–27) rather than 5. Preserve genuine commit dates; never backdate.

---

## Day 1 — Make every row accountable ✅ DONE (2026-12-24 IST)

### Environment & Tooling Status
| Tool | Status | Notes |
|---|---|---|
| Python | **Executed / Ready** | `Python 3.13.3` with `pandas 3.1.1`, `numpy 2.3.2`, `scipy 1.18.1`, `matplotlib 3.11.2`, `seaborn 0.13.2`, `python-dotenv 1.2.4`, `tzdata 2025.2`, `streamlit 1.67.0` |
| MySQL 8 | **Installed & Listening** | `mysql Ver 8.0.46` CLI present; `127.0.0.1:3306` TCP open. Auth/credentials not yet tested (needed for Day 2). |
| Git | **Installed** | `git 2.54.0.windows.1`. Repo not yet initialized (left for user to run `git init` + commit). |
| Power BI Desktop | **Not detected / Unverified** | Not found on `PATH` or `C:\Program Files\Microsoft Power BI Desktop`; Microsoft Store apps blocked from sandbox check. See `docs/powerbi_access_checklist.md`. |
| Missing Python pkgs | **Noted for later stages** | `statsmodels`, `pytest`, `SQLAlchemy`, `PyMySQL` (not required for Day 1; tests run via stdlib `unittest`). |

### Outputs Produced
- **Config & Scaffold:** `src/`, `sql/`, `tests/`, `reports/`, `powerbi/`, `docs/`, `.gitignore`, `.env.example`, `requirements.txt`, `run_day1.ps1`.
- **Pipeline code:** `src/config.py`, `src/time_utils.py`, `src/clean_data.py`.
- **Local cleaned data (gitignored under `data/clean/`):** `fact_delivered_orders.csv` (**316,981** rows), `orders_refunds.csv` (**10,005** rows), `orders_cancelled.csv` (**8,661** rows), `orders_test.csv` (**900** rows), and 5 dimension/cost CSVs.
- **Audit & Docs:** `reports/cleaning_audit.csv` (and `data/audit/cleaning_audit.csv`), `reports/data_profile.json`, `reports/day1_data_quality_audit.md`, `docs/data_dictionary.md`, `docs/powerbi_access_checklist.md`, `docs/ai-log.md`.
- **Tests:** `tests/test_day1_cleaning.py` — **12/12 passing** (`python -m unittest discover -s tests -v`).

### Key Verified Numbers (Day 1)
- Raw rows: `340,249` → Delivered fact: **`316,981`** (`173,726` post-launch: `29,343` night + `144,383` day; `143,255` pre-launch: `0` night).
- Raw UTC `Z` rows: `102,224` (100% `legacy_pos`; `238,025` `app` rows are naive IST).
- Exact raw duplicates: `1,133` | Representation duplicates (after city + IST normalization, 0 business-field conflicts): `2,569` | **Total duplicates removed: `3,702`**.
- Gross GMV (all 16 weeks, delivered): ₹`179,631,206.20` | Refunds joined: ₹`3,374,553.45` | Net GMV: ₹`176,256,652.75` (drift = `₹0.00`).
- Regression checks: 5/5 PASS (`340,249`, `102,224`, `917`, `10,128`, `1,133`).

### Commands Run
- `powershell -ExecutionPolicy Bypass -File .\run_day1.ps1` (runs `python -m src.clean_data` + `python -m unittest discover -s tests -v`) — exit 0, 12/12 tests OK.

### Remaining Risks & Open Items
- **Ambiguity to flag in Day 2 (Q10):** Q10 asks *"How many duplicate order rows did you remove?"* — naive exact raw deduplication gives `1,133`, while canonical `order_id` deduplication (after normalizing city aliases and UTC/IST representation) removes **`3,702`**. Document both clearly and explain why `3,702` is required to prevent 2,413 ghost delivered orders and 51 false over-refunds.
- **Power BI access:** Anonymous *Publish to web* has **not yet been tested** on the user's Microsoft account.
- **MySQL credentials:** Connection on `127.0.0.1:3306` needs user credentials in `.env` before Day 2 SQL loading.
- **GitHub repo:** Public repo must be created after Dec 21 00:00 IST (ready whenever user runs `git init` and pushes).

### Next Steps (Day 2)
1. Confirm MySQL 8 credentials in `.env` and install `PyMySQL` (or load via `mysql` CLI).
2. Load cleaned fact, dimensions, experiment assignments, and cost tables into MySQL 8 with `DECIMAL` money columns.
3. Build `sql/q01.sql` through `sql/q12.sql`, shared views, 896 store-night fixed-cost ledger (including idle store-nights), Pandas cross-check, city × hour matrix, waterfall, and break-even table.

---

## Day 2 — Answer all 12 questions and reconcile every rupee ✅ DONE (Pandas) / ⏳ MySQL Pending Creds (2026-12-25 IST)

### Execution Status
- **Independent Pandas Engine (`src/day2_analysis.py`):** **EXECUTED & VERIFIED** — all 12 answers, literal `cost_sheet.json` unit economics, net-GMV sensitivity, complete 896 store-night ledger, city × IST hour matrix, waterfall, break-even table, hour/arm bridges, and 3 publication-quality PNG charts generated.
- **MySQL 8 SQL Suite (`sql/`):** **WRITTEN & READY, live execution blocked pending `.env` credentials** (`mysql 8.0.46` installed and listening on `127.0.0.1:3306`; `.env` not yet created). Run `python -m src.load_mysql` after creating `.env` to load tables and produce `reports/mysql_results.json`.
- **Tests (`tests/test_day2_economics.py` + Day 1 suite):** **20/20 passing**.

### Outputs Produced
- **SQL scripts:** `sql/00_create_schema.sql`, `sql/01_load_data.sql`, `sql/02_create_views.sql`, `sql/03_diagnostics_and_breakdowns.sql`, `sql/q01.sql`–`sql/q12.sql`.
- **Python modules & runner:** `src/load_mysql.py`, `src/day2_analysis.py`, `run_day2.ps1`.
- **Reports:** `reports/answers.md`, `reports/day2_unit_economics.md`, `reports/day2_results.json`.
- **Aggregate CSV tables (`reports/tables/`):** `city_hour_post_launch.csv`, `contribution_waterfall.csv`, `city_night_breakeven.csv`, `night_store_ledger_summary.csv`, `hour_breakdown_bridge.csv`, `arm_breakdown_bridge.csv`.
- **Charts (`reports/figures/`):** `day2_contribution_waterfall.png`, `day2_city_hour_heatmap.png`, `day2_breakeven_gap.png`.

### Key Verified Numbers (Day 2)
- **Q1 (All 16 weeks delivered):** `316,981`
- **Q2 (Post-launch Net GMV rank):** #1 Bengaluru `₹32,123,771.74` | #2 Mumbai `₹29,164,027.49` | #3 Gurugram `₹17,017,372.66` | #4 Hyderabad `₹16,815,852.52`
- **Q3 (Night share):** `16.8904%` (`29,343 / 173,726`)
- **Q4 (Gross AOV):** Night `₹475.08` | Day `₹575.30`
- **Q5 (On-time %):** Night `80.3122%` | Day `66.5840%`
- **Q6 (CM/order, incl. 896 store-nights = `₹2,060,800.00`):** Night **`₹-21.52`** (var `₹48.71`, total **`₹-631,513.43`**) | Day **`₹97.17`** (`₹0.00` night fixed cost)
- **Q6 Net-GMV sensitivity:** Night **`₹-24.36`/order** (total `₹-714,893.05`); `275` orders had `net_gmv < discount` (diff vs floored-at-0 = `₹1,863.74`).
- **Q7 (Worst night city):** **Hyderabad** (`₹-52.14/order`, `22.59` orders/night vs `46.32` break-even). **Bengaluru** is closest (`44.96` vs `46.57`, `₹-1.77/order`).
- **Q8 (Night repeat rate):** `85.7159%` (`7,687 / 8,968`)
- **Q9 (Refund rate):** Night `2.7188%` | Day `1.8104%`
- **Q10 (Duplicates removed):** `3,702` canonical (`1,133` exact raw + `2,569` representation)
- **Q11 (Raw UTC `Z` rows):** `102,224`
- **Q12 (Experiment night orders/user, all 42,000 assigned users):** Free delivery `0.746706` vs Control `0.650129` (**`+14.8550%`** lift; note avg fee `₹0.00` vs `₹25.00` lowers var CM/order from `₹61.99` to `₹37.26`).
- **Empty store-nights:** `0 / 896` (`₹0.00`). All 16 enabled stores served ≥1 order every post-launch night.

### Remaining Risks & Next Steps (Day 3)
1. **Optional live MySQL 8 verification:** Add MySQL credentials to `.env`, run `python -m src.load_mysql`, and diff `reports/mysql_results.json` against `reports/day2_results.json`.
2. **Day 3:** Build rigorous SciPy/Statsmodels experiment analysis (SRM, covariate balance, Welch/proportion/bootstrap CIs, weekly novelty panel, daytime spillover test, and distinguish fee waiver effect from night launch effect). Install `statsmodels` if available/approved.

---

## Day 3 — Test the waiver and challenge the growth story ✅ DONE (2026-12-25 IST)

### Execution Status
- **Experiment Engine (`src/day3_experiment.py`):** **EXECUTED & VERIFIED** using `SciPy 1.18.1` + exact Liang-Zeger **CR1 user-clustered OLS** (`statsmodels` not installed; mathematically equivalent sandwich covariance, `G = 42,000` clusters).
- **Seed & Bootstrap:** `RANDOM_SEED = 42`, `4,000` whole-user stratified bootstrap draws for relative lift and AOV ratio-of-totals CIs.
- **Tests (`tests/test_day3_experiment.py` + Days 1–2):** **27/27 passing**.

### Outputs Produced
- `src/day3_experiment.py`, `run_day3.ps1`, `tests/test_day3_experiment.py`
- `reports/day3_experiment_report.md`, `reports/day3_results.json`
- Tables (`reports/tables/`): `day3_balance_checks.csv`, `day3_outcomes_summary.csv`, `day3_weekly_panel_effects.csv`, `day3_fee_compliance.csv`, `day3_daytime_bonus.csv`
- Charts (`reports/figures/`): `day3_weekly_treatment_effects.png`, `day3_outcome_forest_plot.png`, `day3_daytime_bonus.png`

### Key Verified Findings (Day 3)
- **Integrity & SRM:** `21,098` free_delivery vs `20,902` control (`42,000` unique, `0` post-launch signups, `0` missing joins). SRM χ² `p = 0.3389` (binomial `p = 0.3413`). City balance `p = 0.4925`. Max `|SMD| = 0.02555` (< `0.05` across all covariates; tenure `p = 0.0088` reflects large `N = 42k`, only `3.0`-day gap).
- **100% Fee Compliance:** Night `free_delivery = ₹0.00` (15,754 orders), `control = ₹25.00` (13,589 orders); Day `₹15.00` in both arms.
- **PRIMARY (exact match to Day 2 Q12):** Night orders/user = **`0.746706`** vs **`0.650129`** (`+0.096577`, 95% CI `[+0.0670, +0.1262]`, `p < 0.0001`), lift **`+14.85%`** (95% boot CI `[+10.07%, +19.72%]`).
- **PROFIT REALITY:** Night var CM/user = **`₹27.82`** vs **`₹40.30`** (**`₹−12.48/user`**, 95% CI `[−14.16, −10.80]`, `p < 0.0001`). Total (night + day) var CM/user = **`₹−7.47/user`** (`p = 0.0204`, `p_BH = 0.0475`).
- **MASSIVE NOVELTY DECAY (336,000 user-week panel):**
  - W1: **`+36.57%`** (`p < 0.0001`) → W2: **`+27.19%`** → W7: **`+7.47%`** (`p = 0.0620`) → W8: **`−0.03%`** (`p = 0.9940`).
  - CR1 user-clustered `free_delivery × week_idx`: **`−0.003375`** orders/user/wk (`p < 0.0001`).
  - W7–W8 minus W1–W2: **`−0.04439`** (`p < 0.0001`).
- **Daytime Bonus:** Observational early night adopters vs others (`self-selection!`): Δ in change = `−0.00268`/wk (`p = 0.6007`). Causal waiver effect on day orders: `+0.95%` (`p = 0.2752`); day var CM/user: `₹+5.01` (`p = 0.1062`).

### Next Steps (Day 4)
Build Power BI-ready views, star schema diagram, DAX measures, theme JSON, page layouts, filter QA matrix, and a working **Streamlit fallback** interactive dashboard (since Power BI Desktop/anonymous *Publish to web* is unverified).

---

## Day 4 — Build a Power BI dashboard a reviewer can verify ✅ DONE (Artifacts + Streamlit Live App) (2026-12-26 IST)

### Honest Status: Power BI vs Streamlit
- **Power BI Desktop:** Not installed in this environment; **no `.pbix` or Power BI public URL was faked**. Complete Power BI artifacts are ready in `powerbi/` + `sql/04_powerbi_views.sql` for manual Desktop assembly.
- **Streamlit Live Fallback (`app.py`):** **BUILT & HEADLESS SMOKE-TESTED** across all 4 pages, reset button, and zero-order slice (`early_morning_04_06`), powered solely by zero-PII aggregated public CSVs in `dashboard_data/`. Ready for **zero-login anonymous deployment** on **Streamlit Community Cloud**.
- **Tests (`tests/test_day4_dashboard.py` + Days 1–3):** **34/34 passing**.

### Outputs Produced
- **Power BI Artifacts (`powerbi/`):** `star_schema.md` (Mermaid ER diagram), `zippto_theme.json`, `dax_measures.md`, `power_query_steps.m`, `desktop_build_and_publish_guide.md`, `signed_out_browser_test_plan.md`.
- **SQL View Layer:** `sql/04_powerbi_views.sql` (6 public zero-PII views).
- **Public Data Mart (`dashboard_data/`, zero PII):** `orders_agg.csv` (`54,614` rows), `store_night_ledger.csv` (`896` rows, `₹2,060,800.00`), `exp_denominators.csv` (`42,000` users), `repeat_exact.csv` (`23` exact precomputed slices), `weekly_experiment.csv`, `outcomes_experiment.csv`, `city_breakeven.csv`, `contribution_waterfall.csv`, `cleaning_audit.csv`, `dashboard_qa_matrix.csv`, `metadata.json`.
- **App & Code:** `app.py`, `.streamlit/config.toml`, `src/day4_dashboard_data.py`, `run_day4.ps1`, `tests/test_day4_dashboard.py`.
- **QA Matrix:** `reports/tables/dashboard_qa_matrix.csv` — **7/7 PASS** (Default + Bengaluru + Night + Hyderabad×Night + W1×Night + `free_delivery`×Night + zero-order `early_morning_04_06`).

### Next Steps (Day 5)
1. Optionally deploy `app.py` on **Streamlit Community Cloud** (free, zero-login public link) and run `powerbi/signed_out_browser_test_plan.md` in an incognito window.
2. **Day 5:** 28-day night demand forecast (rolling-origin seasonal naive vs weekday/trend model), polished public-ready PDF report with 1-page CFO memo, optional local Ask-the-Data interface, `README.md`, clean rebuild, privacy check, 90-second walkthrough, and 3-line submission summary (< 600 chars).

### Power BI Public Sharing Test — VERIFIED BLOCKED (2026-12-26 IST)
- Signed into Power BI Desktop & Service using college Microsoft 365 account and uploaded a harmless dummy file.
- Clicking **File → Embed report → Publish to web (public)** returned: **`"Contact your admin to enable embed code creation"`**.
- **Decision confirmed:** Use the live, login-free **Streamlit Community Cloud** deployment (`app.py`, verified working in Incognito) as the submitted public dashboard URL while keeping the full Power BI artifact kit in `powerbi/` + `sql/04_powerbi_views.sql`.
- **Live public dashboard URL (Incognito-verified by user):** `https://zippto-night-owl-jbgpjwggrtymj27dcejdy8.streamlit.app/`

---

## Day 5 — Finish the bonuses and package the decision ✅ DONE (2026-12-26 IST)

### Outputs Produced
- **Bonus 1 (28-Day Night Demand Forecast):** `src/day5_forecast.py`, `reports/day5_forecast_results.json`, `reports/tables/day5_forecast_28d.csv`, `reports/tables/day5_forecast_weekly.csv`, `reports/figures/day5_night_demand_forecast.png`. Trained strictly on the `56` post-launch days (`29,343` orders; pre-launch zeros excluded). Rolling-origin WAPE: **`seasonal_naive` 3.66%** (MAE `18.64`) beats `weekday_trend_ols` 4.48% (MAE `22.84`); 28-day total = **`14,152` orders**.
- **Bonus 2 ("Ask the Data" — rules-based, honestly labeled):** `src/ask_the_data.py`, `reports/day5_ask_the_data_demo.md` (`5/5` real questions answered with result/scope/SQL source; `2/2` disallowed requests rejected).
- **Executive PDF Report (9 pages, Page 1 = exact 1-page CFO memo):** `src/build_report_pdf.py` → **`reports/Zippto_Night_Owl_Report.pdf`** (`1.03 MB`, visually verified all 9 pages, crisp `₹` rendering, zero browser headers/footers, zero orphan pages, Appendix A with all 12 Q&As + wrapped SQL).
- **Public Packaging:** `README.md`, `docs/submission_checklist_and_prep.md` (M1–M7 mapping, 90-second walkthrough, interview Q&A, verified `< 600`-char 3-line summary, final go/no-go), `tests/test_day5_packaging.py`.

### Remaining Manual Steps (User Only)
1. Push Day 5 to GitHub (and check the PDF link opens cleanly without login in Incognito — or upload `reports/Zippto_Night_Owl_Report.pdf` to Google Drive set to *"Anyone with the link can view"*).
2. Double-check the **3 links** on the submission form (links lock on submission!) and personally complete the submission + authorship certification before **Sun 27 Dec 2026, 11:59 PM IST**.
