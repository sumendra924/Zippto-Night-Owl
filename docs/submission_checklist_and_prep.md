# Final Submission Checklist, Walkthrough & Interview Prep

## 1. Requirements Traceability (M1–M7 & Bonuses)
| Req | Requirement | Status | Primary Evidence |
|---|---|---|---|
| **M1** | Data quality audit (issues, counts before/after, UTC/IST, dups, refunds, tests) | **DONE** | `reports/day1_data_quality_audit.md`, `reports/cleaning_audit.csv`, `src/clean_data.py`, `tests/test_day1_cleaning.py` |
| **M2** | Unit economics by hour band & city + break-even + sensitivity | **DONE** | `reports/day2_unit_economics.md`, `reports/tables/city_night_breakeven.csv`, `reports/figures/day2_*.png` |
| **M3** | 12 business questions with executable queries | **DONE** | `sql/q01.sql`–`sql/q12.sql`, `reports/answers.md`, `reports/day2_results.json` *(live MySQL run pending `.env` creds)* |
| **M4** | Experiment readout (SRM, balance, lift, CIs, novelty, spillover) | **DONE** | `reports/day3_experiment_report.md`, `reports/day3_results.json`, `reports/figures/day3_*.png`, `tests/test_day3_experiment.py` |
| **M5** | Live interactive dashboard (filters, drill-through, QA matrix) | **DONE** | Live Streamlit: https://zippto-night-owl-jbgpjwggrtymj27dcejdy8.streamlit.app/ + Power BI kit in `powerbi/` + `reports/tables/dashboard_qa_matrix.csv` |
| **M6** | 1-page CFO memo (decision, 3 evidence points, risks, owner, threshold) | **DONE** | Page 1 of `reports/Zippto_Night_Owl_Report.pdf` |
| **M7** | AI judgment log (specific, honest, genuine errors + fixes) | **DONE** | `docs/ai-log.md` + Section 9 of `reports/Zippto_Night_Owl_Report.pdf` |
| **B1** | Daytime spillover bonus (self-selection vs randomized arm) | **DONE** | `reports/day3_experiment_report.md` (§5), `reports/figures/day3_daytime_bonus.png` |
| **B2** | 28-day night demand forecast (rolling-origin backtest) | **DONE** | `src/day5_forecast.py`, `reports/day5_forecast_results.json`, `reports/figures/day5_night_demand_forecast.png` |
| **B3** | Local "Ask the Data" chat interface (rules-based, honestly labeled) | **DONE** | `src/ask_the_data.py`, `reports/day5_ask_the_data_demo.md` |

---

## 2. Exact 3-Line Submission Summary (Under 600 Characters)
Paste directly into **"What you built, in 3 lines"**:

> Audited 340,249 raw Zippto orders (316,981 delivered) to evaluate night delivery and the fee waiver: +₹48.71 variable CM/order, but −₹21.52/order loaded (−₹6.32L total).
> Built a Pandas cleaning pipeline, MySQL 8 SQL suite (q01–q12), SciPy CR1 experiment analysis, 28-day forecast (3.66% WAPE), Power BI kit, 1-page CFO PDF memo, and live Streamlit dashboard.
> Next: restore the ₹25 night fee (lift decayed +36.6% to −0.03% by W8; −₹12.48/user) and test a ₹650 minimum-basket waiver in Bengaluru and Mumbai.

---

## 3. 90-Second Demo Walkthrough Script
1. **Data Trust (20 s):** *"We started with 340,249 raw rows and passed all 5 regression checks. Two catches saved the analysis: first, beyond 1,133 exact raw duplicates there were 2,569 hidden representation duplicates differing only in city spelling or UTC/IST formatting — zero conflicts across all 13 business columns — which would have caused 51 false over-refunds. Second, converting 102,224 UTC timestamps to IST and linking refunds to parent order time prevented 17,710 and 4,303 night-flag errors."*
2. **Unit Economics (25 s):** *"At the order level, nights are healthy: ₹113.71 net revenue minus ₹58 rider and ₹7 packaging = +₹48.71 variable CM. The loss comes from the ₹2,300/store-night fixed bill — ₹2.06M across 896 store-nights — leaving −₹21.52/order, or −₹6.32 lakh over 8 weeks. Crucially, Bengaluru is nearly break-even (45.0 vs 46.6 orders/night, −₹1.77/order), while Gurugram and Hyderabad sit near 23 orders/night and generate 84% of the loss."*
3. **Experiment Verdict (30 s):** *"In the clean 50:50 RCT (SRM p=0.34, max |SMD|=0.026), waiving the ₹25 fee lifted night orders +14.85% — but destroyed ₹12.48/user in variable contribution (−₹7.47/user net of daytime). Even more importantly, a 336k user-week CR1-clustered panel proves it's pure novelty: lift fell from +36.6% in Week 1 to −0.03% in Week 8 (p=0.994)."*
4. **Recommendation (15 s):** *"Restore the ₹25 fee today, keep Bengaluru and Mumbai while restructuring Gurugram and Hyderabad, and test free delivery only above a ₹650 basket threshold with a 47-order/store-night scale bar."*

---

## 4. High-Probability Interview Questions & Short Answers
- **Q: Why remove 3,702 duplicates instead of 1,133?**
  - After normalizing city aliases and converting UTC → IST, all 2,569 extra repeated `order_id`s had **0 conflicts** across all 13 business fields. Keeping them double-counts 2,413 delivered orders and 81 refunds (51 false over-refunds).
- **Q: Why wouldn't closing 03:00–04:00 IST fix the night loss?**
  - Every night hour earns ~₹48–49 positive variable CM/order. The ₹2,300/store-night cost is **step-fixed** for keeping the dark store open overnight — cutting 1 hour saves variable rider/packaging cost, *not* the ₹2,300 store-night fee.
- **Q: Could the experiment result be wrong?**
  - Randomization is spotless (SRM p=0.34, SMDs < 0.05, 100% fee compliance). The two legitimate caveats are: **(1) post-W8 LTV/habit upside** (unobserved past Week 8 — testable via fee-reinstatement holdout), and **(2) no no-night holdout** (RCT isolates the *fee waiver*, not launching night delivery itself).
- **Q: Why did you deploy Streamlit instead of Power BI?**
  - I built the full Power BI kit in `powerbi/` first, then tested *Publish to web* using my college Microsoft 365 account — the admin blocked public embed codes (`"Contact your admin to enable embed code creation"`). So I deployed the exact same zero-PII CSVs on Streamlit Community Cloud for a login-free link, verified in Incognito.

---

## 5. Final Go / No-Go Check (Before Clicking Submit — Links Lock!)
| Item | Check | Status |
|---|---|---|
| Repo created after **21 Dec 2026, 12:00 AM IST** | `2026-12-24T14:24:22Z` | **PASS** |
| Repo is **public** | `isPrivate: false` | **PASS** |
| Genuine commit dates (no backdating) | Dec 24, Dec 25, Dec 26 (note: 4-day window vs 5-day ideal, disclosed honestly) | **PASS (flag gap)** |
| Live dashboard opens in **Incognito** without login | Verified by user on `streamlit.app` | **PASS** |
| Report link is **public** without login | After pushing `reports/Zippto_Night_Owl_Report.pdf`, use GitHub blob/raw URL (or upload PDF to Google Drive "Anyone with the link can view") | **MANUAL VERIFY** |
| Queries in repo match report numbers | Verified via automated test suite (`39/39` checks) | **PASS** |
| No raw data, `.env`, or customer IDs public | Automated regex privacy scan across public files | **PASS** |
| Personal submission & authorship certification | Left exclusively to Sumendra Gupta | **MANUAL** |
