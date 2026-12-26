"""Day 4: Build zero-PII public aggregated data mart for Power BI / Streamlit
and run the automated Default + 6-slice Filter QA Matrix (including a zero-order slice).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.config import CLEAN_DIR, DATA_DIR, REPO_ROOT, REPORTS_DIR

DASH_DIR = REPO_ROOT / "dashboard_data"
TABLES_DIR = REPORTS_DIR / "tables"

NIGHT_START_DATE = "2026-09-28"
NIGHT_END_DATE = "2026-11-22"


def _compute_slice_metrics(
    agg: pd.DataFrame,
    ledger: pd.DataFrame,
    exp_den: pd.DataFrame,
    city: str = "All",
    hour_band: str = "All",
    launch_week: str = "All",
    exp_group: str = "All",
) -> dict[str, Any]:
    """Compute dashboard KPIs for any filter slice with strict anti-duplication rules."""
    f = agg.copy()
    l = ledger.copy()
    e = exp_den.copy()

    if city != "All":
        f = f[f["city"] == city]
        l = l[l["city"] == city]
        e = e[e["city"] == city]
    if hour_band != "All":
        f = f[f["hour_band"] == hour_band]
    if launch_week != "All":
        w = int(launch_week)
        f = f[f["launch_week"] == w]
        l = l[l["launch_week"] == w]
    if exp_group != "All":
        f = f[f["experiment_group"] == exp_group]
        e = e[e["experiment_group"] == exp_group]

    orders = int(f["orders"].sum())
    night_orders = int(f.loc[f["is_night"] == 1, "orders"].sum())
    gross_gmv = float(f["gross_gmv"].sum())
    refund_amt = float(f["refund_amount"].sum())
    net_gmv = float(f["net_gmv"].sum())
    net_rev = float(f["net_revenue"].sum())
    var_cm = float(f["variable_contribution"].sum())
    on_time = int(f["on_time_orders"].sum())
    assigned_users = int(e["assigned_users"].sum())

    # Fixed cost ONLY applies when night hours are included & NOT split by experiment arm
    includes_night = (hour_band in ("All", "night_00_04"))
    if includes_night and exp_group == "All":
        fixed_cost = float(l["fixed_cost_inr"].sum())
        fixed_note = "full_enabled_store_nights"
    elif includes_night and exp_group != "All":
        fixed_cost = 0.0
        fixed_note = "shared_unallocated_across_arms"
    else:
        fixed_cost = 0.0
        fixed_note = "day_only_no_night_fixed_cost"

    total_cm = var_cm - fixed_cost
    aov = (gross_gmv / orders) if orders > 0 else None
    cm_per_order = (total_cm / orders) if orders > 0 else None
    var_cm_per_order = (var_cm / orders) if orders > 0 else None
    on_time_pct = (100.0 * on_time / orders) if orders > 0 else None
    refund_pct = (100.0 * refund_amt / gross_gmv) if gross_gmv > 0 else None
    night_orders_per_user = (night_orders / assigned_users) if (assigned_users > 0 and includes_night) else None

    return {
        "orders": orders,
        "night_orders": night_orders,
        "gross_gmv_inr": round(gross_gmv, 2),
        "refund_inr": round(refund_amt, 2),
        "net_gmv_inr": round(net_gmv, 2),
        "net_revenue_inr": round(net_rev, 2),
        "var_cm_inr": round(var_cm, 2),
        "fixed_cost_inr": round(fixed_cost, 2),
        "fixed_cost_mode": fixed_note,
        "total_cm_inr": round(total_cm, 2),
        "aov_inr": round(aov, 2) if aov is not None else None,
        "var_cm_per_order_inr": round(var_cm_per_order, 2) if var_cm_per_order is not None else None,
        "cm_per_order_inr": round(cm_per_order, 2) if cm_per_order is not None else None,
        "on_time_pct": round(on_time_pct, 4) if on_time_pct is not None else None,
        "refund_pct": round(refund_pct, 4) if refund_pct is not None else None,
        "assigned_users": assigned_users,
        "night_orders_per_user": round(night_orders_per_user, 6) if night_orders_per_user is not None else None,
    }


def build_dashboard_data() -> dict[str, Any]:
    DASH_DIR.mkdir(parents=True, exist_ok=True)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)

    fact = pd.read_csv(
        CLEAN_DIR / "fact_delivered_orders.csv",
        dtype={"order_id": str, "customer_id": str, "store_id": str, "city": str, "order_date_ist": str, "hour_band": str},
    )
    customers = pd.read_csv(CLEAN_DIR / "dim_customers.csv", dtype=str)
    stores = pd.read_csv(CLEAN_DIR / "dim_stores.csv", dtype={"store_id": str, "city": str})
    exp = pd.read_csv(CLEAN_DIR / "dim_experiment_assignment.csv", dtype=str)
    cost_rider = pd.read_csv(CLEAN_DIR / "dim_cost_rider_by_hour.csv")
    with open(DATA_DIR / "cost_sheet.json", "r", encoding="utf-8") as fh:
        cs = json.load(fh)
    with open(REPORTS_DIR / "day2_results.json", "r", encoding="utf-8") as fh:
        day2 = json.load(fh)
    with open(REPORTS_DIR / "day3_results.json", "r", encoding="utf-8") as fh:
        day3 = json.load(fh)

    gm_rate = float(cs["gross_margin_on_goods"])
    pkg_cost = float(cs["packaging_cost_per_order"])
    night_store_rate = float(cs["night_store_cost_per_store_per_night_inr"])

    rider_map = cost_rider.set_index("hour")["rider_cost_per_order"].astype(float)
    exp_map = exp.set_index("customer_id")["experiment_group"]

    post = fact[fact["is_post_launch"].astype(bool)].copy()
    post["rider_cost"] = post["hour_ist"].map(rider_map)
    post["packaging_cost"] = pkg_cost
    post["net_revenue"] = gm_rate * (post["gmv"] - post["discount"]) + post["delivery_fee"]
    post["variable_contribution"] = post["net_revenue"] - (post["rider_cost"] + post["packaging_cost"])
    post["experiment_group"] = post["customer_id"].map(exp_map)
    post["is_night_int"] = post["is_night"].astype(int)
    post["is_on_time_int"] = post["is_on_time"].astype(int)
    post["launch_week_int"] = post["launch_week"].astype(int)

    # 1. Aggregated post-launch orders cube (ZERO customer_ids, ZERO raw order_ids!)
    agg = (
        post.groupby(
            ["order_date_ist", "launch_week_int", "city", "store_id", "hour_ist", "hour_band", "is_night_int", "experiment_group"],
            as_index=False,
        )
        .agg(
            orders=("order_id", "count"),
            gross_gmv=("gmv", "sum"),
            discount=("discount", "sum"),
            delivery_fee=("delivery_fee", "sum"),
            refund_amount=("refund_amount", "sum"),
            net_gmv=("net_gmv", "sum"),
            net_revenue=("net_revenue", "sum"),
            rider_cost=("rider_cost", "sum"),
            packaging_cost=("packaging_cost", "sum"),
            variable_contribution=("variable_contribution", "sum"),
            on_time_orders=("is_on_time_int", "sum"),
        )
        .rename(columns={"launch_week_int": "launch_week", "is_night_int": "is_night"})
    )
    for col in ["gross_gmv", "discount", "delivery_fee", "refund_amount", "net_gmv", "net_revenue", "rider_cost", "packaging_cost", "variable_contribution"]:
        agg[col] = agg[col].round(4)
    agg.to_csv(DASH_DIR / "orders_agg.csv", index=False)

    # 2. Complete 896 enabled store-night ledger (56 dates x 16 enabled stores, preserves idle nights!)
    dates = pd.date_range(NIGHT_START_DATE, NIGHT_END_DATE, freq="D")
    cal_df = pd.DataFrame({
        "order_date_ist": dates.strftime("%Y-%m-%d"),
        "launch_week": (np.arange(len(dates)) // 7) + 1,
    })
    enabled_stores = stores[stores["night_enabled"].astype(bool)][["store_id", "city"]].copy()
    ledger = (
        cal_df.assign(_k=1)
        .merge(enabled_stores.assign(_k=1), on="_k", how="inner")
        .drop(columns=["_k"])
    )
    sn_orders = (
        post[post["is_night_int"] == 1]
        .groupby(["store_id", "order_date_ist"], as_index=False)
        .agg(
            night_orders=("order_id", "count"),
            night_gross_gmv=("gmv", "sum"),
            night_var_cm=("variable_contribution", "sum"),
        )
    )
    ledger = ledger.merge(sn_orders, on=["store_id", "order_date_ist"], how="left", validate="one_to_one")
    ledger["night_orders"] = ledger["night_orders"].fillna(0).astype(int)
    ledger["night_gross_gmv"] = ledger["night_gross_gmv"].fillna(0.0).round(2)
    ledger["night_var_cm"] = ledger["night_var_cm"].fillna(0.0).round(2)
    ledger["fixed_cost_inr"] = night_store_rate
    ledger["is_empty_night"] = (ledger["night_orders"] == 0).astype(int)
    ledger["net_contribution_inr"] = (ledger["night_var_cm"] - ledger["fixed_cost_inr"]).round(2)
    assert len(ledger) == 896
    assert abs(float(ledger["fixed_cost_inr"].sum()) - 2_060_800.0) < 0.01
    ledger.to_csv(DASH_DIR / "store_night_ledger.csv", index=False)

    # 3. Experiment denominators (assigned users by customer city x experiment arm = exact 42,000!)
    exp_cust = exp.merge(customers[["customer_id", "city"]], on="customer_id", how="inner", validate="one_to_one")
    exp_den = (
        exp_cust.groupby(["city", "experiment_group"], as_index=False)
        .agg(assigned_users=("customer_id", "count"))
    )
    assert int(exp_den["assigned_users"].sum()) == 42_000
    exp_den.to_csv(DASH_DIR / "exp_denominators.csv", index=False)

    # 4. Precomputed EXACT night repeat rate (for All + single-select slices + city x arm; NO summing distinct counts!)
    pn = post[post["is_night_int"] == 1].copy()

    def _repeat_row(city_v: str, week_v: str, arm_v: str, sub: pd.DataFrame) -> dict[str, Any]:
        if len(sub) == 0:
            return {
                "city": city_v, "launch_week": week_v, "experiment_group": arm_v,
                "customers_1plus": 0, "customers_2plus": 0, "repeat_rate_pct": np.nan,
            }
        cnts = sub.groupby("customer_id").size()
        c1 = int(len(cnts))
        c2 = int((cnts >= 2).sum())
        return {
            "city": city_v, "launch_week": week_v, "experiment_group": arm_v,
            "customers_1plus": c1, "customers_2plus": c2, "repeat_rate_pct": round(100.0 * c2 / c1, 4),
        }

    rep_rows = [_repeat_row("All", "All", "All", pn)]
    for c_name in sorted(pn["city"].unique()):
        rep_rows.append(_repeat_row(c_name, "All", "All", pn[pn["city"] == c_name]))
    for w_val in range(1, 9):
        rep_rows.append(_repeat_row("All", str(w_val), "All", pn[pn["launch_week_int"] == w_val]))
    for a_name in sorted(pn["experiment_group"].unique()):
        rep_rows.append(_repeat_row("All", "All", a_name, pn[pn["experiment_group"] == a_name]))
    for c_name in sorted(pn["city"].unique()):
        for a_name in sorted(pn["experiment_group"].unique()):
            rep_rows.append(_repeat_row(c_name, "All", a_name, pn[(pn["city"] == c_name) & (pn["experiment_group"] == a_name)]))

    rep_df = pd.DataFrame(rep_rows)
    rep_df.to_csv(DASH_DIR / "repeat_exact.csv", index=False)

    # 5. Copy verified aggregate tables for Day 3 & Day 1 Audit
    pd.DataFrame(day3["weekly_panel"]["weeks"]).to_csv(DASH_DIR / "weekly_experiment.csv", index=False)
    pd.DataFrame(day3["outcomes"]).to_csv(DASH_DIR / "outcomes_experiment.csv", index=False)
    pd.DataFrame(day2["breakeven_table"]).to_csv(DASH_DIR / "city_breakeven.csv", index=False)
    pd.DataFrame(day2["waterfall"]).to_csv(DASH_DIR / "contribution_waterfall.csv", index=False)

    audit_src = pd.read_csv(REPORTS_DIR / "cleaning_audit.csv").drop(columns=["sample_evidence"])
    audit_src.to_csv(DASH_DIR / "cleaning_audit.csv", index=False)

    # 6. QA Matrix: Default + 6 filtered slices (including ZERO-ORDER slice!)
    # Compare direct raw-post computation ("expected_sql_equivalent") vs dashboard mart ("observed_dashboard")
    qa_slices = [
        ("Default: All cities, all hours, W1–W8, all arms", "All", "All", "All", "All"),
        ("City = Bengaluru (all hours, all weeks)", "Bengaluru", "All", "All", "All"),
        ("Hour band = night_00_04 (all cities, all weeks)", "All", "night_00_04", "All", "All"),
        ("City = Hyderabad + night_00_04 (worst night city)", "Hyderabad", "night_00_04", "All", "All"),
        ("Launch week = 1 + night_00_04", "All", "night_00_04", "1", "All"),
        ("Arm = free_delivery + night_00_04 (shared fixed excluded)", "All", "night_00_04", "All", "free_delivery"),
        ("ZERO-ORDER SLICE: hour_band = early_morning_04_06 (closed)", "All", "early_morning_04_06", "All", "All"),
    ]
    qa_rows = []
    for label, c_v, h_v, w_v, a_v in qa_slices:
        # Independent ground-truth directly from fact_delivered_orders
        gt = post.copy()
        gt_l = ledger.copy()
        if c_v != "All":
            gt = gt[gt["city"] == c_v]
            gt_l = gt_l[gt_l["city"] == c_v]
        if h_v != "All":
            gt = gt[gt["hour_band"] == h_v]
        if w_v != "All":
            gt = gt[gt["launch_week_int"] == int(w_v)]
            gt_l = gt_l[gt_l["launch_week"] == int(w_v)]
        if a_v != "All":
            gt = gt[gt["experiment_group"] == a_v]

        exp_orders = int(len(gt))
        exp_gmv = round(float(gt["gmv"].sum()), 2)
        exp_var_cm = round(float(gt["variable_contribution"].sum()), 2)
        exp_fixed = float(gt_l["fixed_cost_inr"].sum()) if (h_v in ("All", "night_00_04") and a_v == "All") else 0.0
        exp_cm_order = round((exp_var_cm - exp_fixed) / exp_orders, 2) if exp_orders > 0 else None

        obs = _compute_slice_metrics(agg, ledger, exp_den, city=c_v, hour_band=h_v, launch_week=w_v, exp_group=a_v)

        match_orders = exp_orders == obs["orders"]
        match_gmv = abs(exp_gmv - obs["gross_gmv_inr"]) <= 0.05
        match_cm = (exp_cm_order is None and obs["cm_per_order_inr"] is None) or (
            exp_cm_order is not None and obs["cm_per_order_inr"] is not None and abs(exp_cm_order - obs["cm_per_order_inr"]) <= 0.02
        )
        qa_rows.append({
            "slice": label,
            "city": c_v,
            "hour_band": h_v,
            "launch_week": w_v,
            "experiment_group": a_v,
            "expected_orders": exp_orders,
            "observed_orders": obs["orders"],
            "expected_gross_gmv_inr": exp_gmv,
            "observed_gross_gmv_inr": obs["gross_gmv_inr"],
            "expected_fixed_cost_inr": round(exp_fixed, 2),
            "observed_fixed_cost_inr": obs["fixed_cost_inr"],
            "expected_cm_per_order_inr": exp_cm_order,
            "observed_cm_per_order_inr": obs["cm_per_order_inr"],
            "status": "PASS" if (match_orders and match_gmv and match_cm) else "FAIL",
        })

    qa_df = pd.DataFrame(qa_rows)
    qa_df.to_csv(TABLES_DIR / "dashboard_qa_matrix.csv", index=False)
    qa_df.to_csv(DASH_DIR / "dashboard_qa_matrix.csv", index=False)
    assert (qa_df["status"] == "PASS").all(), f"QA mismatch:\n{qa_df}"

    # Verify repeat exact match to Day 2 Q8
    all_rep = rep_df[(rep_df["city"] == "All") & (rep_df["launch_week"] == "All") & (rep_df["experiment_group"] == "All")].iloc[0]
    assert abs(float(all_rep["repeat_rate_pct"]) - day2["answers"]["q08"]["night_repeat_rate_pct"]) < 1e-3

    # Verify night totals match Day 2 Q6
    n_obs = _compute_slice_metrics(agg, ledger, exp_den, hour_band="night_00_04")
    q6n = day2["answers"]["q06"][0]
    assert n_obs["orders"] == q6n["orders"]
    assert abs(n_obs["cm_per_order_inr"] - q6n["cm_per_order_inr"]) <= 0.01
    assert abs(n_obs["total_cm_inr"] - q6n["total_contribution_inr"]) <= 0.10

    meta = {
        "orders_agg_rows": int(len(agg)),
        "store_night_ledger_rows": int(len(ledger)),
        "exp_denominators_users": int(exp_den["assigned_users"].sum()),
        "repeat_exact_rows": int(len(rep_df)),
        "qa_slices_total": int(len(qa_df)),
        "qa_slices_passed": int((qa_df["status"] == "PASS").sum()),
    }
    with open(DASH_DIR / "metadata.json", "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2)
    return meta


if __name__ == "__main__":
    info = build_dashboard_data()
    print(f"Day 4 dashboard data built & QA verified: {info}")
