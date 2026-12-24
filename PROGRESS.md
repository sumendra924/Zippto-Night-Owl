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
