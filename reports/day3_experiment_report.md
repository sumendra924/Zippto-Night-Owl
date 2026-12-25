# Day 3 Experiment Readout — Free Delivery Waiver vs Control

> **Inference stack:** `SciPy` + exact Liang-Zeger CR1 cluster-robust OLS (`statsmodels` not installed in environment; mathematically equivalent). Seed = `42`, bootstrap draws = `4,000` (whole-user resampling within arm).

## 1. Executive Conclusion

- **PRIMARY — Night orders per assigned user:** **`free_delivery` 0.746706** vs **`control` 0.650129** → absolute effect **`+0.096577`** (95% CI `[+0.066960, +0.126193]`, p < 0.0001), relative lift **`+14.85%`** (95% bootstrap CI `[+10.07%, +19.72%]`). **Exact match to Day 2 Q12.**
- **KEY PROFIT RESULT — Night variable CM per assigned user:** **`₹27.82`** vs **`₹40.30`** → **`₹-12.48/user`** (95% CI `[₹-14.16, ₹-10.80]`, p < 0.0001). **The waiver lifts night volume by +14.9% while destroying `₹12.48` of variable contribution per assigned user!**
- **TOTAL (night + day) variable CM per assigned user:** **`₹-7.47/user`** (95% CI `[₹-13.77, ₹-1.16]`, p 0.0204).
- **Decision implication:** Keep night operations as a separate city-level question, **do NOT roll out blanket free night delivery** — the extra orders do not cover the `₹25` waived fee.

## 2. Assignment Integrity, SRM & Covariate Balance

- **Arms:** `free_delivery` = **`21,098`**, `control` = **`20,902`**, total = **`42,000`** unique users.
- **Assignment timing & eligibility:** All `42,000` assigned on `2026-09-28`; `0` missing customer joins; `0` post-launch signups (latest signup: `2026-08-03`). No post-assignment signup bias or contamination.
- **50:50 SRM test:** χ² = `0.9147`, chi-square p = **`0.3389`**, exact binomial p = **`0.3413`** → **No evidence of SRM.**
- **City balance:** χ² = `2.4062`, p = `0.4925`. **Max |SMD| across all covariates = `0.02555`** (< `0.05` threshold → well-balanced). Note: account tenure has `p = 0.0088` purely from large sample size (`N = 42,000`) — the 3.0-day gap (`|SMD| = 0.0256`) is practically negligible.

| Covariate | Free Delivery Mean | Control Mean | Diff | SMD | p-value | |SMD| < 0.05 |
|---|---:|---:|---:|---:|---:|:---:|
| Account tenure at launch (days) | 253.6172 | 256.5688 | -2.9516 | -0.02555 | 0.0088 | PASS |
| Pre-launch delivered orders (W1–W8) | 3.4076 | 3.4141 | -0.0065 | -0.00215 | 0.8257 | PASS |
| Pre-launch gross GMV (INR, W1–W8) | 1961.7794 | 1972.9106 | -11.1312 | -0.00607 | 0.5337 | PASS |
| Pre-launch variable CM (INR, W1–W8) | 331.3982 | 333.5692 | -2.1710 | -0.00682 | 0.4845 | PASS |
| City share: Bengaluru | 0.3439 | 0.3406 | +0.0033 | +0.00692 | 0.4784 | PASS |
| City share: Gurugram | 0.1767 | 0.1817 | -0.0050 | -0.01293 | 0.1853 | PASS |
| City share: Hyderabad | 0.1767 | 0.1785 | -0.0018 | -0.00484 | 0.6203 | PASS |
| City share: Mumbai | 0.3027 | 0.2992 | +0.0035 | +0.00768 | 0.4311 | PASS |

### Fee Exposure / Compliance Audit (ITT — No Noncompliers Dropped)

| Period | Arm | Delivery Fee (₹) | Orders |
|---|---|---:|---:|
| day | `control` | ₹15.00 | 71,512 |
| day | `free_delivery` | ₹15.00 | 72,871 |
| night | `control` | ₹25.00 | 13,589 |
| night | `free_delivery` | ₹0.00 | 15,754 |

## 3. Primary & Secondary Outcomes (User-Level ITT)

> **Multiplicity:** Only `primary_night_orders` is confirmatory (unadjusted α = 0.05). All secondary tests report both unadjusted two-sided p-values and Benjamini-Hochberg FDR-adjusted p-values (`p_BH`).

| Tier | Metric | Treat Mean | Control Mean | Abs Diff (95% CI) | Rel Lift % (95% Boot CI) | p-value | p_BH (sec) |
|---|---|---:|---:|---:|---:|---:|---:|
| PRIMARY | Night orders per assigned user (incl. zeros) | 0.7467 | 0.6501 | +0.0966 [+0.0670, +0.1262] | +14.85% [+10.07%, +19.72%] | < 0.0001 | — (primary) |
| SECONDARY | Night conversion rate (>=1 night order) | 0.2153 | 0.2118 | +0.0035 [-0.0043, +0.0114] | +1.67% [-1.97%, +5.54%] | 0.3773 | 0.4402 |
| SECONDARY (conditional) | Night orders per night converter (conditional, selection warning) | 3.4685 | 3.0703 | +0.3982 [+0.3291, +0.4674] | +12.97% [+10.64%, +15.38%] | < 0.0001 | < 0.0001 |
| SECONDARY (conditional) | Night gross AOV (ratio of totals, selection warning) | 475.5359 | 474.5427 | +0.9932 [-4.2065, +6.1929] | +0.21% [-0.86%, +1.29%] | 0.7081 | 0.7081 |
| SECONDARY (key profit) | Night variable CM per assigned user (incl. zeros) | 27.8211 | 40.2984 | -12.4774 [-14.1554, -10.7993] | -30.96% [-34.36%, -27.45%] | < 0.0001 | < 0.0001 |
| SECONDARY (spillover) | Daytime orders per assigned user (incl. zeros) | 3.4539 | 3.4213 | +0.0326 [-0.0260, +0.0912] | +0.95% [-0.82%, +2.70%] | 0.2752 | 0.3852 |
| SECONDARY (spillover) | Daytime variable CM per assigned user (incl. zeros) | 336.5496 | 331.5372 | +5.0124 [-1.0687, +11.0934] | +1.51% [-0.25%, +3.40%] | 0.1062 | 0.1858 |
| SECONDARY (net profit) | Total (night + day) variable CM per assigned user (incl. zeros) | 364.3706 | 371.8357 | -7.4650 [-13.7721, -1.1580] | -2.01% [-3.65%, -0.33%] | 0.0204 | 0.0475 |

![Free Delivery Paradox](figures/day3_outcome_forest_plot.png)

### Methodological Safeguards
- **Selection into AOV & conditional frequency:** Conditioning on users who placed a night order drops non-converters. Waiving the ₹25 delivery fee pulls lower-intent / smaller-basket users across the threshold, which can depress AOV *purely via composition* even if existing users buy the same baskets.
- **Shared fixed costs vs incremental costs:** Across the 8-week test, night store fixed cost was **`₹2,060,800.00`** (`₹49.07` per assigned user). Because both arms share the **same** 16 open dark stores, fixed costs are **sunk/shared** when evaluating the waiver — the **incremental** decision metric is variable contribution per assigned user (`₹-12.48/user`, implying **`₹-524,050.24`** change across 42,000 users if rolled out to everyone at constant economics).

## 4. Weekly Panel & Novelty Effect Check (42,000 × 8 = 336,000 Rows)

| Launch Week | Free Delivery | Control | Diff (95% CI) | Rel Lift % (95% Boot CI) | p-value |
|---:|---:|---:|---:|---:|---:|
| W1 | 0.10840 | 0.07937 | +0.02903 [+0.02224, +0.03582] | +36.57% [+27.06%, +46.99%] | < 0.0001 |
| W2 | 0.10034 | 0.07889 | +0.02145 [+0.01491, +0.02799] | +27.19% [+18.09%, +36.33%] | < 0.0001 |
| W3 | 0.09536 | 0.08511 | +0.01025 [+0.00365, +0.01685] | +12.05% [+4.35%, +20.25%] | 0.0023 |
| W4 | 0.09044 | 0.07903 | +0.01140 [+0.00511, +0.01768] | +14.42% [+6.00%, +22.75%] | 0.0004 |
| W5 | 0.08830 | 0.08014 | +0.00817 [+0.00185, +0.01448] | +10.19% [+1.84%, +18.92%] | 0.0112 |
| W6 | 0.09167 | 0.08148 | +0.01019 [+0.00381, +0.01657] | +12.51% [+4.35%, +20.46%] | 0.0017 |
| W7 | 0.08797 | 0.08186 | +0.00611 [-0.00031, +0.01253] | +7.47% [-0.32%, +16.02%] | 0.0620 |
| W8 | 0.08423 | 0.08425 | -0.00002 [-0.00632, +0.00627] | -0.03% [-6.67%, +6.88%] | 0.9940 |

- **User-clustered OLS interaction (`free_delivery × week_idx`, CR1 SE across `42,000` users):** coef = **`-0.003375`** orders/user/week (SE = `0.000449`, 95% CI `[-0.004254, -0.002495]`, t = `-7.523`, **p = `< 0.0001`**).
- **Weeks 1–2 vs Weeks 7–8 comparison:**
  - W1–W2 effect: `+0.05048` (`+31.89%`), 95% CI `[0.039923, 0.061032]`
  - W7–W8 effect: `+0.00609` (`+3.67%`), 95% CI `[-0.003825, 0.016001]`
  - Change (W7–W8 minus W1–W2): **`-0.04439`** (95% CI `[-0.055789, -0.032991]`, **p < 0.0001**).
- **Persistence caveat:** Observation ends at Week 8 post-launch (Nov 22, 2026). Even if the effect shows limited/no decay inside 8 weeks, **do not claim long-term persistence beyond Week 8**.

![Weekly Treatment Effects](figures/day3_weekly_treatment_effects.png)

## 5. Daytime Bonus & Spillover Analysis

> **SELF-SELECTION: Early night adopters are not randomized; do not interpret as causal.**

- **Early adoption window:** Launch Weeks 1–2 (2026-09-28 to 2026-10-11 IST) | **Outcome window:** Launch Weeks 3–8 (2026-10-12 to 2026-11-22 IST).

| Group | Users | Pre-Launch (W1–W8) / wk | Later (W11–W16) / wk | Change / wk |
|---|---:|---:|---:|---:|
| Early night adopters (night order in W1–W2) | 5,233 | 0.43128 | 0.43207 | +0.00079 |
| Non-early adopters (no night order in W1–W2) | 36,767 | 0.42565 | 0.42913 | +0.00347 |
- **Observational difference in change:** `-0.00268` day orders/user/week (95% CI `[-0.01274, 0.00737]`, p = `0.6007`).
- **Randomized waiver effect (causal):** Daytime orders/user lift = **`+0.95%`** (p = `0.2752`); daytime variable CM/user = **`₹+5.01`** (p = `0.1062`).
- **Crucial distinction:** This experiment cleanly identifies the **effect of waiving the ₹25 night delivery fee**, NOT the **effect of launching night delivery itself** (every customer gained access to night delivery on Sep 28 — there is no holdout city/user group without nights!).

![Daytime Bonus Comparison](figures/day3_daytime_bonus.png)

## 6. Strongest Alternative Explanation

Even with spotless randomization (no SRM, SMDs < 0.05, 100% fee compliance), the **strongest alternative explanation** against cutting the fee waiver is **inter-temporal habit / LTV value beyond Week 8 or unmeasured store-level cannibalization/spillover**:
1. If waived-fee users develop sticky night ordering habits and remain active *after* the fee is restored to ₹25 (long-term LTV > 8-week subsidy loss), a short 8-week variable-CM snapshot understates ROI — **testable only via a holdout / fee-reinstatement experiment**.
2. Conversely, **SUTVA / network interference** is a real risk to the *positive volume lift* if free-delivery users competed with control users for the same 60 riders/city overnight (though night on-time % of 80.3% vs day 66.6% suggests lower congestion).
3. **What could flip the verdict:** A targeted **minimum-basket threshold** (e.g., free delivery only above ₹600–₹700 GMV) could preserve conversion lift while protecting variable contribution per order.
