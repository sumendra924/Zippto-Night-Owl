"""Day 5 Bonus 1: 28-day night demand forecast using ONLY the 56 post-launch days.

Compares:
  1. Weekday seasonal naive baseline (y_hat[t] = y[t - 7])
  2. Weekday + linear trend OLS model (fit on past data only at each rolling origin)

Strictly excludes pre-launch zeros from demand history.
"""

from __future__ import annotations

import json
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from src.config import CLEAN_DIR, REPO_ROOT, REPORTS_DIR

TABLES_DIR = REPORTS_DIR / "tables"
FIGURES_DIR = REPORTS_DIR / "figures"
DASH_DIR = REPO_ROOT / "dashboard_data"


def _design_matrix(t_idx: np.ndarray, dow: np.ndarray) -> np.ndarray:
    """Intercept + linear trend + 6 weekday dummies (Mon=0 reference)."""
    dummies = np.column_stack([(dow == d).astype(float) for d in range(1, 7)])
    return np.column_stack([np.ones(len(t_idx)), t_idx.astype(float), dummies])


def _fit_predict_ols(
    train_t: np.ndarray, train_dow: np.ndarray, train_y: np.ndarray,
    test_t: np.ndarray, test_dow: np.ndarray,
) -> tuple[np.ndarray, float]:
    X_tr = _design_matrix(train_t, train_dow)
    X_te = _design_matrix(test_t, test_dow)
    beta, _, _, _ = np.linalg.lstsq(X_tr, train_y.astype(float), rcond=None)
    preds = np.clip(X_te @ beta, 0.0, None)
    resid = train_y.astype(float) - (X_tr @ beta)
    dof = max(len(train_y) - X_tr.shape[1], 1)
    rse = float(np.sqrt(np.sum(resid ** 2) / dof))
    return preds, rse


def _predict_seasonal_naive(history_y: np.ndarray, horizon: int) -> np.ndarray:
    """Repeat the last 7 observed days cyclically across the forecast horizon."""
    last_week = history_y[-7:].astype(float)
    return np.array([last_week[h % 7] for h in range(horizon)], dtype=float)


def _mae(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.mean(np.abs(y_true - y_pred)))


def _wape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(100.0 * np.sum(np.abs(y_true - y_pred)) / np.sum(y_true))


def run_forecast() -> dict[str, Any]:
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    # Load from zero-PII orders_agg.csv (exact match to fact_delivered_orders post-launch!)
    agg = pd.read_csv(DASH_DIR / "orders_agg.csv")
    night_daily = (
        agg[agg["is_night"] == 1]
        .groupby("order_date_ist", as_index=False)
        .agg(night_orders=("orders", "sum"))
        .sort_values("order_date_ist")
    )

    # Reindex to exact 56 post-launch dates (2026-09-28 .. 2026-11-22 IST)
    full_dates = pd.date_range("2026-09-28", "2026-11-22", freq="D")
    assert len(full_dates) == 56
    df = pd.DataFrame({"date": full_dates})
    df["order_date_ist"] = df["date"].dt.strftime("%Y-%m-%d")
    df = df.merge(night_daily, on="order_date_ist", how="left")
    df["night_orders"] = df["night_orders"].fillna(0).astype(int)
    df["t"] = np.arange(len(df))
    df["dow"] = df["date"].dt.day_of_week  # Mon=0 .. Sun=6
    assert int(df["night_orders"].sum()) == 29_343, "Must match post-launch night orders exactly!"

    y = df["night_orders"].to_numpy(dtype=float)
    t = df["t"].to_numpy()
    dow = df["dow"].to_numpy()

    # Rolling-origin backtest (7-day-ahead horizon, origins at days 28, 35, 42, 49)
    origins = [28, 35, 42, 49]
    horizon_bt = 7
    bt_rows = []
    sn_true_all, sn_pred_all = [], []
    ols_true_all, ols_pred_all = [], []

    for orig in origins:
        y_tr, t_tr, d_tr = y[:orig], t[:orig], dow[:orig]
        y_te, t_te, d_te = y[orig : orig + horizon_bt], t[orig : orig + horizon_bt], dow[orig : orig + horizon_bt]

        p_sn = _predict_seasonal_naive(y_tr, horizon_bt)
        p_ols, _ = _fit_predict_ols(t_tr, d_tr, y_tr, t_te, d_te)

        sn_true_all.extend(y_te.tolist())
        sn_pred_all.extend(p_sn.tolist())
        ols_true_all.extend(y_te.tolist())
        ols_pred_all.extend(p_ols.tolist())

        bt_rows.append({
            "origin_day": orig,
            "origin_end_date": str(df.iloc[orig - 1]["order_date_ist"]),
            "test_start_date": str(df.iloc[orig]["order_date_ist"]),
            "test_end_date": str(df.iloc[orig + horizon_bt - 1]["order_date_ist"]),
            "seasonal_naive_mae": round(_mae(y_te, p_sn), 2),
            "seasonal_naive_wape_pct": round(_wape(y_te, p_sn), 2),
            "weekday_trend_mae": round(_mae(y_te, p_ols), 2),
            "weekday_trend_wape_pct": round(_wape(y_te, p_ols), 2),
        })

    sn_mae = _mae(np.array(sn_true_all), np.array(sn_pred_all))
    sn_wape = _wape(np.array(sn_true_all), np.array(sn_pred_all))
    ols_mae = _mae(np.array(ols_true_all), np.array(ols_pred_all))
    ols_wape = _wape(np.array(ols_true_all), np.array(ols_pred_all))

    selected_model = "weekday_trend_ols" if ols_wape <= sn_wape else "seasonal_naive"

    # Forward 28-day forecast: 2026-11-23 .. 2026-12-20 IST
    fwd_dates = pd.date_range("2026-11-23", periods=28, freq="D")
    fwd_t = np.arange(56, 56 + 28)
    fwd_dow = fwd_dates.day_of_week.to_numpy()

    p_fwd_sn = _predict_seasonal_naive(y, 28)
    p_fwd_ols, ols_rse = _fit_predict_ols(t, dow, y, fwd_t, fwd_dow)

    # Approximate uncertainty using residual SE (daily) and rolling backtest residual std
    sn_resid_std = float(np.std(np.array(sn_true_all) - np.array(sn_pred_all), ddof=1))
    ols_resid_std = float(np.std(np.array(ols_true_all) - np.array(ols_pred_all), ddof=1))
    chosen_daily_std = ols_resid_std if selected_model == "weekday_trend_ols" else sn_resid_std
    chosen_pred = p_fwd_ols if selected_model == "weekday_trend_ols" else p_fwd_sn

    # Slight horizon growth factor for multi-week uncertainty (1 + 0.05 * week_idx_0)
    wk_idx_0 = np.arange(28) // 7
    daily_se = chosen_daily_std * (1.0 + 0.08 * wk_idx_0)
    ci80_lo = np.clip(chosen_pred - 1.2816 * daily_se, 0.0, None)
    ci80_hi = chosen_pred + 1.2816 * daily_se
    ci95_lo = np.clip(chosen_pred - 1.96 * daily_se, 0.0, None)
    ci95_hi = chosen_pred + 1.96 * daily_se

    fwd_df = pd.DataFrame({
        "date": fwd_dates.strftime("%Y-%m-%d"),
        "day_of_week": fwd_dates.day_name(),
        "forecast_week": [f"FW{w + 1}" for w in wk_idx_0],
        "seasonal_naive": np.round(p_fwd_sn, 1),
        "weekday_trend_ols": np.round(p_fwd_ols, 1),
        "selected_forecast": np.round(chosen_pred, 1),
        "ci80_low": np.round(ci80_lo, 1),
        "ci80_high": np.round(ci80_hi, 1),
        "ci95_low": np.round(ci95_lo, 1),
        "ci95_high": np.round(ci95_hi, 1),
    })
    fwd_df.to_csv(TABLES_DIR / "day5_forecast_28d.csv", index=False)

    # 4 weekly totals (assuming approximate day-independence variance sum -> sqrt(sum se^2))
    weekly_rows = []
    for w_i in range(4):
        sl = slice(w_i * 7, (w_i + 1) * 7)
        tot_sel = float(np.sum(chosen_pred[sl]))
        tot_sn = float(np.sum(p_fwd_sn[sl]))
        tot_ols = float(np.sum(p_fwd_ols[sl]))
        wk_se = float(np.sqrt(np.sum(daily_se[sl] ** 2)))
        weekly_rows.append({
            "forecast_week": f"FW{w_i + 1}",
            "date_range": f"{fwd_dates[w_i * 7].strftime('%Y-%m-%d')} to {fwd_dates[w_i * 7 + 6].strftime('%Y-%m-%d')}",
            "seasonal_naive_total": round(tot_sn, 0),
            "weekday_trend_total": round(tot_ols, 0),
            "selected_total": round(tot_sel, 0),
            "approx_ci95_low": round(max(0.0, tot_sel - 1.96 * wk_se), 0),
            "approx_ci95_high": round(tot_sel + 1.96 * wk_se, 0),
        })
    weekly_df = pd.DataFrame(weekly_rows)
    weekly_df.to_csv(TABLES_DIR / "day5_forecast_weekly.csv", index=False)

    # Extract fitted linear trend slope (orders/day) for narrative
    X_full = _design_matrix(t, dow)
    beta_full, _, _, _ = np.linalg.lstsq(X_full, y, rcond=None)
    daily_trend_slope = float(beta_full[1])

    # Chart
    _make_forecast_chart(df, fwd_dates, chosen_pred, p_fwd_sn, p_fwd_ols, ci80_lo, ci80_hi, ci95_lo, ci95_hi, selected_model)

    out = {
        "training_window": "2026-09-28 to 2026-11-22 IST (56 post-launch days; pre-launch zeros excluded)",
        "forecast_horizon": "28 days (2026-11-23 to 2026-12-20 IST)",
        "total_observed_night_orders": int(df["night_orders"].sum()),
        "daily_trend_slope_orders_per_day": round(daily_trend_slope, 3),
        "backtest_rolling_origins": bt_rows,
        "backtest_summary": {
            "horizon_days": horizon_bt,
            "num_origins": len(origins),
            "seasonal_naive_mae": round(sn_mae, 2),
            "seasonal_naive_wape_pct": round(sn_wape, 2),
            "weekday_trend_mae": round(ols_mae, 2),
            "weekday_trend_wape_pct": round(ols_wape, 2),
            "selected_model": selected_model,
        },
        "residual_uncertainty": {
            "seasonal_naive_bt_resid_std": round(sn_resid_std, 2),
            "weekday_trend_bt_resid_std": round(ols_resid_std, 2),
            "weekday_trend_insample_rse": round(ols_rse, 2),
        },
        "weekly_totals": weekly_rows,
        "total_28d_forecast": round(float(chosen_pred.sum()), 0),
        "limitations": [
            "Only 56 post-launch days (8 weekly cycles) are available — insufficient to estimate monthly/annual seasonality.",
            "Holiday, festival, weather, and competitor shocks are unobserved and unmodeled.",
            "Forecast assumes current pricing (50% free-delivery split in test cohort); ending the fee waiver would reduce night volume.",
            "Approximate prediction intervals widen heuristically by week and do not reflect serial autocorrelation.",
        ],
    }
    with open(REPORTS_DIR / "day5_forecast_results.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)
    return out


def _make_forecast_chart(
    hist: pd.DataFrame,
    fwd_dates: pd.DatetimeIndex,
    chosen_pred: np.ndarray,
    p_sn: np.ndarray,
    p_ols: np.ndarray,
    ci80_lo: np.ndarray,
    ci80_hi: np.ndarray,
    ci95_lo: np.ndarray,
    ci95_hi: np.ndarray,
    selected_model: str,
) -> None:
    sns.set_theme(style="whitegrid", font_scale=0.92)
    navy = "#1B2A4A"
    amber = "#D97706"
    slate = "#64748B"

    fig, ax = plt.subplots(figsize=(11.2, 4.6), dpi=150)
    ax.plot(hist["date"], hist["night_orders"], color=navy, linewidth=1.9, marker="o", markersize=3.2, label="Observed (56 post-launch days)")
    ax.fill_between(fwd_dates, ci95_lo, ci95_hi, color=amber, alpha=0.16, label="Approx. 95% PI")
    ax.fill_between(fwd_dates, ci80_lo, ci80_hi, color=amber, alpha=0.30, label="Approx. 80% PI")
    ax.plot(fwd_dates, chosen_pred, color=amber, linewidth=2.3, label=f"Selected forecast ({selected_model})")
    other_label = "Seasonal naive (baseline)" if selected_model == "weekday_trend_ols" else "Weekday + trend OLS"
    other_vals = p_sn if selected_model == "weekday_trend_ols" else p_ols
    ax.plot(fwd_dates, other_vals, color=slate, linewidth=1.3, linestyle="--", label=other_label)
    ax.axvline(pd.Timestamp("2026-11-22 12:00"), color="#B91C1C", linestyle=":", linewidth=1.4)
    ax.text(pd.Timestamp("2026-11-23"), ax.get_ylim()[1] * 0.96, " 28-day forecast →", fontsize=8.5, color="#B91C1C", va="top")

    ax.set_ylabel("Daily delivered night orders")
    ax.set_xlabel("Date (IST)")
    ax.set_title("28-Day Night Delivery Demand Forecast (Trained Only on Post-Launch Days: Sep 28 – Nov 22, 2026)", fontsize=11.3, fontweight="bold", color=navy, pad=10)
    ax.legend(loc="lower left", ncol=2, fontsize=8.2, frameon=True)
    sns.despine(left=True)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "day5_night_demand_forecast.png")
    plt.close(fig)


if __name__ == "__main__":
    res = run_forecast()
    bs = res["backtest_summary"]
    print(
        f"Day 5 forecast complete: selected={bs['selected_model']} | "
        f"SN WAPE={bs['seasonal_naive_wape_pct']}% (MAE={bs['seasonal_naive_mae']}) | "
        f"OLS WAPE={bs['weekday_trend_wape_pct']}% (MAE={bs['weekday_trend_mae']}) | "
        f"28d total={res['total_28d_forecast']:,.0f}"
    )
