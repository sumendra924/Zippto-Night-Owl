# AI Usage & Judgment Log

Tracking real AI-assisted decisions, how each was verified, genuine errors caught, and fixes applied.

---

## Day 1 — 2026-12-24 IST

### 1. Where AI helped
- Built the profiling script (`profile_all.py`) and deterministic modular cleaning pipeline (`src/config.py`, `src/time_utils.py`, `src/clean_data.py`).
- Wrote unit/regression tests covering IST/UTC night boundaries (`23:59`, `00:00`, `03:59`, `04:00`), launch instant (`2026-09-27T18:30:00Z` = `2026-09-28 00:00:00 IST`), city aliases, terminal `-R` refund stripping, and financial conservation checks.
- Generated structured audit artifacts separating non-overlapping sequential removals from overlapping raw diagnostics.

### 2. How we checked it
- Executed all 5 raw regression checks against observed raw values (`340,249` rows, `102,224` `Z` stamps, `917` test flags, `10,128` raw refund rows, `1,133` exact copies).
- Checked `order_id` multiplicity *after* exact raw dedup, inspected all columns differing inside repeated `order_id` pairs, and verified **0** conflicts across all 13 business columns after city + IST normalization.
- Reconciled sequential removals programmatically (`340,249 - 1,133 - 2,569 - 900 - 10,005 - 8,661 = 316,981`).
- Verified `0.00` GMV drift and `0.00` refund drift on the 1:1 left join, plus `0` night orders in non-night-enabled stores and `0` pre-launch night orders.
- Verified zero customer-level IDs leaked into `reports/cleaning_audit.csv` via automated regex test.

### 3. Genuine errors / traps caught & corrected
1. **Reporting dict key bug in `src/clean_data.py` (`KeyError: 'total_duplicates_removed'`):**
   - *What happened:* On the first execution of `python -m src.clean_data`, all cleaning, reconciliation, and file exports succeeded, but `_write_markdown_report()` referenced `di['total_duplicates_removed']` instead of `rc['total_duplicates_removed']`, crashing report generation.
   - *How caught:* Non-zero exit code and traceback from actually running the script.
   - *Fix:* Corrected the lookup to `rc['total_duplicates_removed']` and reran `.\run_day1.ps1` cleanly (exit 0, 12/12 tests passing).
2. **Naive `drop_duplicates()` trap (`1,133` vs `3,702` duplicates):**
   - *What happened:* Raw exact deduplication removes only `1,133` rows — matching the regression check — which could tempt an analyst (or AI) to stop deduplicating there.
   - *How caught:* Profiling repeated `order_id`s *after* exact dedup revealed `2,569` additional duplicates whose raw `city`, `created_at` string format, or `source_system` differed, including `81` duplicate refund rows producing `51` impossible over-refunds (`refund_amount > parent_gmv`).
   - *Fix:* Normalized city and UTC→IST timestamps first, proved `0` business-field conflicts across all 13 fields, and removed all `3,702` true duplicates deterministically (keeping `app` when both systems had copies) while documenting both `1,133` (exact) and `3,702` (canonical).
3. **PowerShell quoting & `Test-NetConnection` CIM warning (minor tooling error):**
   - *What happened:* Inline `python -c` commands with nested quotes failed syntax checks under Windows PowerShell 5.1.
   - *Fix:* Moved profiling logic to a standalone Python script for clean, reproducible execution.

---

## Day 2 — 2026-12-25 IST

### 1. Where AI helped
- Authored idempotent MySQL 8 schema (`DECIMAL` money columns, PK/FK constraints, recursive 56-date calendar), 5 reusable analytical views, `sql/q01.sql`–`sql/q12.sql`, diagnostic checks, and `src/load_mysql.py`.
- Built independent Pandas computation engine (`src/day2_analysis.py`), rupee-level reconciliation assertions across city/hour/arm bridges, net-GMV sensitivity, and 3 publication-quality Matplotlib/Seaborn charts.
- Added 8 Day 2 unit/reconciliation tests (`tests/test_day2_economics.py`).

### 2. How we checked it
- Asserted exact 896 store-nights (`56 × 16`) = `₹2,060,800.00`, `₹0.00` night fixed cost assigned to day orders, and `≤ ₹0.10` rounding bridge across city, hour, and experiment-arm breakdowns back to Q6 total (`₹-631,513.43`).
- Verified `Q1`, `Q10`, and `Q11` match Day 1 `data_profile.json` verbatim, and `Q12` preserves all `42,000` assigned users.
- Visually inspected all three generated PNGs (`day2_contribution_waterfall.png`, `day2_city_hour_heatmap.png`, `day2_breakeven_gap.png`) using image inspection.
- Ran regex privacy scan across all Day 2 Markdown, JSON, and CSV outputs (`0` customer IDs leaked).

### 3. Genuine errors / issues caught & corrected
1. **Chart visual issues caught by inspecting rendered PNGs:**
   - *Waterfall:* Displayed `₹-0.00` (negative zero float sign) on the empty store-night bar (`0` empty nights). Fixed to display `₹0.00` above the axis.
   - *Break-even chart:* Legend box overlapped the Hyderabad bar (`22.6`..`46.3`). Moved legend cleanly above the plot and widened `xlim` so `48.2` has breathing room.
   - *Heatmap:* Hours `04:00` and `05:00` are absent because stores are closed `04:00–05:59 IST`. Clarified this explicitly in the chart title so readers don't mistake it for missing data.
2. **Hardcoded literal inside SQL view (`sql/02_create_views.sql`):**
   - Replaced literal `2300.00` in `vw_city_night_breakeven` with `MAX(l.fixed_cost_inr)` so every rate flows directly from `dim_cost_params`.
3. **Honest execution status:** `.env` is absent so live MySQL 8 query execution is explicitly marked `blocked_missing_credentials` rather than fabricated or guessed.
