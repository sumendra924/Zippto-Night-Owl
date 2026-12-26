# Zippto Night Owl: Are Late-Night Orders Making or Losing Money?

End-to-end decision analytics project evaluating Zippto's **00:00–04:00 IST** late-night delivery launch (4 cities, 16 weeks, `340,249` raw rows → `316,981` cleaned delivered orders) and its **50:50 free-delivery A/B test** (`42,000` assigned users).

## Live Links (Public, No Login Required)
- **GitHub Repository:** https://github.com/sumendra924/Zippto-Night-Owl
- **Live Interactive Dashboard (Streamlit, Incognito-verified):** https://zippto-night-owl-jbgpjwggrtymj27dcejdy8.streamlit.app/
- **Executive Report PDF (incl. 1-Page CFO Memo & SQL Appendix):** [reports/Zippto_Night_Owl_Report.pdf](reports/Zippto_Night_Owl_Report.pdf)

---

## Executive Decision Summary
**Separate night operations from the free-delivery fee waiver:**

1. **Night Operations (00:00–04:00 IST):** **Selectively keep Bengaluru & Mumbai; restructure/pause Gurugram & Hyderabad.**
   - Variable economics are **positive** (`+₹48.71/order`), but fixed overnight store costs (`896` store-nights × `₹2,300` = `₹2,060,800`; `0` empty nights) bring total night CM to **`−₹21.52/order`** (**`−₹631,513`** over 8 weeks).
   - **Bengaluru** (`44.96` vs `46.57` break-even, **`−₹1.77/order`**) and **Mumbai** (`40.06` vs `47.91`, **`−₹9.41/order`**) are close to break-even. **Gurugram** (`−₹50.65/order`) and **Hyderabad** (`−₹52.14/order`, worst) drive **83.8%** of total night losses.
2. **Blanket Free Night Delivery Waiver:** **STOP immediately (restore ₹25 base fee).**
   - Clean 50:50 RCT (SRM `p = 0.34`, max `|SMD| = 0.026`, 100% fee compliance) lifts night orders **`+14.85%`** (`0.7467` vs `0.6501` orders/user, `p < 0.0001`), **but** lowers night variable CM by **`−₹12.48/user` (`−30.96%`, `p < 0.0001`)** and total (night+day) variable CM by **`−₹7.47/user` (`p = 0.0204`)**.
   - Lift shows textbook **novelty decay** (CR1 user-clustered slope `−0.00337/wk`, `p < 0.0001`): **`+36.57%` in Week 1 → `−0.03%` in Week 8 (`p = 0.994`)**.

![Post-Launch Night Contribution Waterfall](reports/figures/day2_contribution_waterfall.png)

![Weekly Free-Delivery Treatment Effects](reports/figures/day3_weekly_treatment_effects.png)

---

## Architecture

```mermaid
flowchart LR
  A["Raw v1.1 CSV/JSON<br/>(data/raw, gitignored)"] --> B["Day 1 Cleaning Pipeline<br/>(src/clean_data.py)"]
  B --> C["Clean Fact & Dimensions<br/>(316,981 delivered orders)"]
  C --> D["Day 2 Unit Economics<br/>(sql/q01–q12 + day2_analysis.py)"]
  C --> E["Day 3 Experiment & Panel<br/>(src/day3_experiment.py)"]
  D --> F["Zero-PII Dashboard Mart<br/>(dashboard_data/)"]
  E --> F
  F --> G["Live Streamlit App (app.py)<br/>+ Power BI Kit (powerbi/)"]
  D --> H["Day 5 Forecast & Ask-the-Data<br/>+ PDF Report (CFO Memo)"]
  E --> H
```

## Key Highlights & Rigor
- **Data Quality (M1):** Caught **`2,569` hidden representation duplicates** beyond the `1,133` exact raw copies (`3,702` total canonical duplicates, `0` business-field conflicts) — preventing `2,413` ghost orders and **`51` false over-refunds**. Fixed mixed UTC/IST timestamps (`102,224` `Z` rows) and `+6 h` refund timestamp lag.
- **Unit Economics (M2):** Complete `56 × 16 = 896` store-night ledger (`₹2,060,800`), literal `cost_sheet.json` formula, net-GMV revenue sensitivity (`−₹24.36/order`), city × IST hour heatmap, and break-even gap analysis.
- **12 Business Questions (M3):** Executable MySQL 8 SQL in [`sql/q01.sql`](sql/q01.sql)–[`sql/q12.sql`](sql/q12.sql) + full verified answer table in [`reports/answers.md`](reports/answers.md).
- **Experiment Analysis (M4):** SRM, SMD balance, compliance audit, Welch / two-proportion / delta-method tests, 4,000-draw seeded user-cluster bootstraps, Benjamini-Hochberg FDR adjustment, and CR1 user-clustered OLS across `336,000` user-week rows.
- **Dashboard (M5):** Complete **Power BI** design kit ([`powerbi/`](powerbi/) + [`sql/04_powerbi_views.sql`](sql/04_powerbi_views.sql)) **plus** live zero-login **Streamlit** app ([`app.py`](app.py)) because the college Microsoft 365 tenant blocks Power BI *Publish to web* (`"Contact your admin to enable embed code creation"`). All 7 QA slices pass including zero-order `early_morning_04_06`.
- **Bonuses:** Daytime spillover & self-selection comparison, 28-day night demand forecast (`seasonal_naive` WAPE **`3.66%`**, beating weekday+trend OLS `4.48%`, `14,152` orders), and deterministic rules-based local Ask-the-Data CLI ([`src/ask_the_data.py`](src/ask_the_data.py)).

## Repository Structure
- `src/` — cleaning (`clean_data.py`), MySQL loader (`load_mysql.py`), Day 2 economics (`day2_analysis.py`), Day 3 stats (`day3_experiment.py`), Day 4 mart (`day4_dashboard_data.py`), Day 5 forecast (`day5_forecast.py`), Ask-the-Data (`ask_the_data.py`), PDF builder (`build_report_pdf.py`).
- `sql/` — ordered MySQL 8 schema, load, views, Power BI views, diagnostics, and `q01.sql`–`q12.sql`.
- `powerbi/` — star schema diagram, theme JSON, DAX measures, Power Query M steps, Desktop build guide, incognito test plan.
- `dashboard_data/` — zero-PII aggregated CSVs powering `app.py` (no `customer_id`, no `order_id`).
- `reports/` — final PDF report, `answers.md`, Day 1–3 Markdown/JSON reports, tables, figures, Ask-the-Data transcript.
- `tests/` — automated unit, regression, reconciliation, and privacy test suites.
- `docs/` — data dictionary, AI judgment log, Power BI access checklist, submission checklist & interview prep.

## Setup & Reproduction (Windows PowerShell)
Raw data and `.env` are gitignored. Place the original **Zippto Night Owl v1.1** dataset inside `data/raw/` (or set `DATA_DIR` in `.env` copied from `.env.example`).

```powershell
# Install pinned local analysis dependencies (Python 3.13)
pip install -r requirements-analysis.txt

# Run full pipeline stage-by-stage
powershell -ExecutionPolicy Bypass -File .\run_day1.ps1
powershell -ExecutionPolicy Bypass -File .\run_day2.ps1
powershell -ExecutionPolicy Bypass -File .\run_day3.ps1
powershell -ExecutionPolicy Bypass -File .\run_day4.ps1
python -m src.day5_forecast
python -m src.ask_the_data
python -m src.build_report_pdf

# Run all automated tests
python -m unittest discover -s tests -v

# Optional: launch dashboard locally
streamlit run app.py

# Optional: load & run MySQL 8 SQL suite (requires local .env credentials)
python -m src.load_mysql
```

## Notes on Transparency
- **Commit cadence:** Work started on **24 Dec 2026 IST**, producing genuine commits across **Dec 24–26** (never backdated).
- **Privacy:** Zero raw data, zero `.env` credentials, and zero customer IDs are committed to this public repository.
- **Documentation:** See [`docs/ai-log.md`](docs/ai-log.md) for the honest AI judgment log and [`docs/submission_checklist_and_prep.md`](docs/submission_checklist_and_prep.md) for requirement mapping & interview prep.
