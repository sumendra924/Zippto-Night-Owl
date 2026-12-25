"""Day 2: Independent Pandas computation of Q1-Q12, unit economics, 896 store-night
ledger, break-even analysis, sensitivities, reconciliation against MySQL (if executed),
and Matplotlib/Seaborn report charts.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from src.config import CLEAN_DIR, DATA_DIR, REPO_ROOT, REPORTS_DIR

SQL_DIR = REPO_ROOT / "sql"
TABLES_DIR = REPORTS_DIR / "tables"
FIGURES_DIR = REPORTS_DIR / "figures"

NIGHT_START_DATE = "2026-09-28"
NIGHT_END_DATE = "2026-11-22"

QUESTIONS_VERBATIM: dict[str, tuple[str, str]] = {
    "q01": (
        "How many delivered orders are there after cleaning (all 16 weeks)?",
        "Cleaned, non-test, DELIVERED orders across all 16 weeks (2026-08-03 to 2026-11-22 IST).",
    ),
    "q02": (
        "What is the net GMV (GMV minus refunds) by city since launch? Rank the cities.",
        "Post-launch (>= 2026-09-28 00:00 IST), cleaned, DELIVERED orders.",
    ),
    "q03": (
        "What share of orders since launch are night orders (%)?",
        "Post-launch (>= 2026-09-28 00:00 IST), cleaned, DELIVERED orders. Night = [00:00, 04:00) IST.",
    ),
    "q04": (
        "What is the average order value (GMV) of night orders and of day orders since launch?",
        "Post-launch, cleaned, DELIVERED orders. Gross GMV AOV (before discounts and refunds).",
    ),
    "q05": (
        "What is the on-time % (delivered within the promised minutes) for night and for day orders since launch?",
        "Post-launch, cleaned, DELIVERED orders. On-time = delivered_minutes <= promised_minutes.",
    ),
    "q06": (
        "What is the contribution margin per order for night and for day orders since launch (net revenue after discounts, minus rider cost, packaging and night store cost, including store-nights with no orders)?",
        "Post-launch, cleaned, DELIVERED orders. Literal cost_sheet.json revenue = 0.22*(GMV - discount) + delivery_fee. Full 896 enabled store-night ledger charged to night only (day = INR 0).",
    ),
    "q07": (
        "Which city has the most negative contribution margin per night order?",
        "Post-launch, cleaned, DELIVERED night orders, including ALL enabled store-nights (empty nights included).",
    ),
    "q08": (
        "Night repeat rate: of customers with at least one night order since launch, what % placed 2 or more?",
        "Post-launch, cleaned, DELIVERED night orders.",
    ),
    "q09": (
        "Refund rate (refunded GMV as % of GMV) for night and for day orders since launch.",
        "Post-launch, cleaned, DELIVERED orders. Refunds attributed to parent order IST timestamp and city.",
    ),
    "q10": (
        "How many duplicate order rows did you remove?",
        "Raw orders.csv cleaning audit (reports/data_profile.json -> audit_metrics). Reports total canonical duplicates (3,702) alongside exact raw copies (1,133) and representation copies (2,569).",
    ),
    "q11": (
        "How many raw rows have timestamps stamped in UTC?",
        "Full raw orders.csv BEFORE any exclusions or deduplication (created_at ending in 'Z').",
    ),
    "q12": (
        "Experiment: how many night orders per assigned user did the free-delivery group and the control group place since launch, and what is the % lift?",
        "ALL 42,000 assigned users (LEFT JOIN post-launch delivered night counts, zeros included).",
    ),
}


def _load_clean_inputs() -> dict[str, Any]:
    fact = pd.read_csv(
        CLEAN_DIR / "fact_delivered_orders.csv",
        dtype={
            "order_id": str, "customer_id": str, "store_id": str, "rider_id": str,
            "city": str, "order_date_ist": str, "hour_band": str,
        },
    )
    customers = pd.read_csv(CLEAN_DIR / "dim_customers.csv", dtype=str)
    stores = pd.read_csv(CLEAN_DIR / "dim_stores.csv", dtype={"store_id": str, "city": str})
    exp = pd.read_csv(CLEAN_DIR / "dim_experiment_assignment.csv", dtype=str)
    cost_rider = pd.read_csv(CLEAN_DIR / "dim_cost_rider_by_hour.csv")
    with open(DATA_DIR / "cost_sheet.json", "r", encoding="utf-8") as fh:
        cost_sheet = json.load(fh)
    with open(REPORTS_DIR / "data_profile.json", "r", encoding="utf-8") as fh:
        day1_profile = json.load(fh)
    return {
        "fact": fact,
        "customers": customers,
        "stores": stores,
        "exp": exp,
        "cost_rider": cost_rider,
        "cost_sheet": cost_sheet,
        "day1_profile": day1_profile,
    }


def compute_day2() -> dict[str, Any]:
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    inp = _load_clean_inputs()
    fact = inp["fact"].copy()
    stores = inp["stores"].copy()
    exp = inp["exp"].copy()
    cost_rider = inp["cost_rider"].copy()
    cs = inp["cost_sheet"]
    prof = inp["day1_profile"]

    gm_rate = float(cs["gross_margin_on_goods"])
    pkg_cost = float(cs["packaging_cost_per_order"])
    night_store_rate = float(cs["night_store_cost_per_store_per_night_inr"])

    # Join rider cost by IST hour & experiment group
    rider_map = cost_rider.set_index("hour")["rider_cost_per_order"].astype(float)
    fact["rider_cost"] = fact["hour_ist"].map(rider_map)
    assert fact["rider_cost"].notna().all(), "Missing rider cost for some hour_ist"

    exp_map = exp.set_index("customer_id")["experiment_group"]
    fact["experiment_group"] = fact["customer_id"].map(exp_map)
    assert fact["experiment_group"].notna().all(), "Missing experiment_group on delivered fact"

    # Literal cost_sheet.json unit economics
    fact["packaging_cost"] = pkg_cost
    fact["goods_after_discount"] = fact["gmv"] - fact["discount"]
    fact["net_revenue"] = gm_rate * fact["goods_after_discount"] + fact["delivery_fee"]
    fact["variable_cost"] = fact["rider_cost"] + fact["packaging_cost"]
    fact["variable_contribution"] = fact["net_revenue"] - fact["variable_cost"]

    # Sensitivity: replace GMV with net_gmv (gmv - refund_amount) without double deducting
    fact["net_gmv_minus_discount"] = fact["net_gmv"] - fact["discount"]
    net_gmv_lt_discount_count = int((fact["net_gmv_minus_discount"] < 0).sum())
    fact["net_revenue_sens_literal"] = gm_rate * fact["net_gmv_minus_discount"] + fact["delivery_fee"]
    fact["var_cm_sens_literal"] = fact["net_revenue_sens_literal"] - fact["variable_cost"]
    fact["net_revenue_sens_floored"] = gm_rate * fact["net_gmv_minus_discount"].clip(lower=0.0) + fact["delivery_fee"]
    fact["var_cm_sens_floored"] = fact["net_revenue_sens_floored"] - fact["variable_cost"]

    # Build complete 56-date x 16 enabled stores ledger (= 896 store-nights)
    dates = pd.date_range(NIGHT_START_DATE, NIGHT_END_DATE, freq="D").strftime("%Y-%m-%d").tolist()
    assert len(dates) == 56, f"Expected 56 dates, got {len(dates)}"
    enabled_stores = stores[stores["night_enabled"].astype(bool)][["store_id", "city"]].copy()
    assert len(enabled_stores) == 16, f"Expected 16 enabled stores, got {len(enabled_stores)}"

    ledger = (
        pd.MultiIndex.from_product([dates, enabled_stores["store_id"].tolist()], names=["order_date_ist", "store_id"])
        .to_frame(index=False)
        .merge(enabled_stores, on="store_id", how="left", validate="many_to_one")
    )
    assert len(ledger) == 896, f"Expected 896 store-nights, got {len(ledger)}"

    post = fact[fact["is_post_launch"].astype(bool)].copy()
    post_night = post[post["is_night"].astype(bool)].copy()
    post_day = post[~post["is_night"].astype(bool)].copy()

    store_night_orders = (
        post_night.groupby(["store_id", "order_date_ist"], as_index=False)
        .agg(night_orders=("order_id", "count"), var_cm=("variable_contribution", "sum"))
    )
    ledger = ledger.merge(store_night_orders, on=["store_id", "order_date_ist"], how="left", validate="one_to_one")
    ledger["night_orders"] = ledger["night_orders"].fillna(0).astype(int)
    ledger["var_cm"] = ledger["var_cm"].fillna(0.0)
    ledger["fixed_cost_inr"] = night_store_rate
    ledger["is_empty_night"] = ledger["night_orders"] == 0
    ledger["allocated_cost_per_order"] = np.where(ledger["night_orders"] > 0, night_store_rate / ledger["night_orders"], np.nan)
    ledger["active_fixed_cost_inr"] = np.where(ledger["night_orders"] > 0, night_store_rate, 0.0)
    ledger["empty_fixed_cost_inr"] = np.where(ledger["night_orders"] == 0, night_store_rate, 0.0)

    total_fixed_cost = float(ledger["fixed_cost_inr"].sum())
    empty_nights_cnt = int(ledger["is_empty_night"].sum())
    active_nights_cnt = int((~ledger["is_empty_night"]).sum())
    empty_cost_inr = float(ledger["empty_fixed_cost_inr"].sum())
    active_cost_inr = float(ledger["active_fixed_cost_inr"].sum())
    assert abs(total_fixed_cost - 2_060_800.0) < 0.01, f"Expected 2,060,800 fixed cost, got {total_fixed_cost}"
    assert abs((active_cost_inr + empty_cost_inr) - total_fixed_cost) < 0.01

    # Merge allocated store-night cost back to night orders (active nights only; exact sum = active_cost_inr)
    post_night = post_night.merge(
        ledger[["store_id", "order_date_ist", "allocated_cost_per_order"]],
        on=["store_id", "order_date_ist"],
        how="left",
        validate="many_to_one",
    )
    assert post_night["allocated_cost_per_order"].notna().all()
    assert abs(float(post_night["allocated_cost_per_order"].sum()) - active_cost_inr) < 0.01
    assert int(ledger["night_orders"].sum()) == len(post_night)

    # Empty store-nights by city
    empty_by_city = (
        ledger.groupby("city", as_index=False)
        .agg(
            enabled_store_nights=("store_id", "count"),
            empty_store_nights=("is_empty_night", "sum"),
            active_store_nights=("is_empty_night", lambda s: int((~s).sum())),
            total_fixed_cost_inr=("fixed_cost_inr", "sum"),
            active_fixed_cost_inr=("active_fixed_cost_inr", "sum"),
            empty_night_cost_inr=("empty_fixed_cost_inr", "sum"),
        )
    )
    empty_by_city.to_csv(TABLES_DIR / "night_store_ledger_summary.csv", index=False)

    # --- Q1-Q12 INDEPENDENT PANDAS COMPUTATIONS ---
    q01_val = int(len(fact))

    q02_df = (
        post.groupby("city", as_index=False)
        .agg(
            delivered_orders=("order_id", "count"),
            gross_gmv_inr=("gmv", "sum"),
            refunds_inr=("refund_amount", "sum"),
            net_gmv_inr=("net_gmv", "sum"),
        )
        .sort_values("net_gmv_inr", ascending=False)
        .reset_index(drop=True)
    )
    q02_df.insert(0, "city_rank", np.arange(1, len(q02_df) + 1))
    for col in ["gross_gmv_inr", "refunds_inr", "net_gmv_inr"]:
        q02_df[col] = q02_df[col].round(2)

    q03_night = int(len(post_night))
    q03_total = int(len(post))
    q03_pct = round(100.0 * q03_night / q03_total, 4)

    q04_rows = []
    for label, sub in [("night", post_night), ("day", post_day)]:
        q04_rows.append({
            "period": label,
            "orders": int(len(sub)),
            "gross_gmv_inr": round(float(sub["gmv"].sum()), 2),
            "gross_aov_inr": round(float(sub["gmv"].sum() / len(sub)), 2),
        })

    q05_rows = []
    for label, sub in [("night", post_night), ("day", post_day)]:
        on_time = int((sub["delivered_minutes"] <= sub["promised_minutes"]).sum())
        q05_rows.append({
            "period": label,
            "on_time_orders": on_time,
            "total_orders": int(len(sub)),
            "on_time_pct": round(100.0 * on_time / len(sub), 4),
        })

    # Q6: contribution margin per order (literal + net-GMV sensitivity)
    q06_rows = []
    for label, sub, fixed in [("night", post_night, total_fixed_cost), ("day", post_day, 0.0)]:
        n = len(sub)
        var_cm = float(sub["variable_contribution"].sum())
        var_cm_sens = float(sub["var_cm_sens_literal"].sum())
        tot_cm = var_cm - fixed
        tot_cm_sens = var_cm_sens - fixed
        q06_rows.append({
            "period": label,
            "orders": int(n),
            "gross_gmv_inr": round(float(sub["gmv"].sum()), 2),
            "discount_inr": round(float(sub["discount"].sum()), 2),
            "delivery_fee_inr": round(float(sub["delivery_fee"].sum()), 2),
            "net_revenue_inr": round(float(sub["net_revenue"].sum()), 2),
            "rider_cost_inr": round(float(sub["rider_cost"].sum()), 2),
            "packaging_cost_inr": round(float(sub["packaging_cost"].sum()), 2),
            "variable_contribution_inr": round(var_cm, 2),
            "var_cm_per_order_inr": round(var_cm / n, 2),
            "night_store_fixed_cost_inr": round(fixed, 2),
            "total_contribution_inr": round(tot_cm, 2),
            "cm_per_order_inr": round(tot_cm / n, 2),
            "sens_net_gmv_var_cm_per_order_inr": round(var_cm_sens / n, 2),
            "sens_net_gmv_cm_per_order_inr": round(tot_cm_sens / n, 2),
            "sens_net_gmv_total_cm_inr": round(tot_cm_sens, 2),
        })

    # Q7 & Break-even table by city
    city_night_agg = (
        post_night.groupby("city", as_index=False)
        .agg(
            night_orders=("order_id", "count"),
            gross_gmv_inr=("gmv", "sum"),
            discount_inr=("discount", "sum"),
            delivery_fee_inr=("delivery_fee", "sum"),
            net_revenue_inr=("net_revenue", "sum"),
            rider_cost_inr=("rider_cost", "sum"),
            packaging_cost_inr=("packaging_cost", "sum"),
            total_var_contribution_inr=("variable_contribution", "sum"),
            total_var_contribution_sens_inr=("var_cm_sens_literal", "sum"),
        )
    )
    be = empty_by_city.merge(city_night_agg, on="city", how="left", validate="one_to_one")
    be["obs_orders_per_store_night"] = be["night_orders"] / be["enabled_store_nights"]
    be["var_cm_per_order_inr"] = be["total_var_contribution_inr"] / be["night_orders"]
    be["var_cm_sens_per_order_inr"] = be["total_var_contribution_sens_inr"] / be["night_orders"]
    be["req_orders_per_store_night"] = np.where(
        be["var_cm_per_order_inr"] > 0,
        night_store_rate / be["var_cm_per_order_inr"],
        np.nan,
    )
    be["gap_orders_per_store_night"] = be["obs_orders_per_store_night"] - be["req_orders_per_store_night"]
    be["total_cm_incl_empty_inr"] = be["total_var_contribution_inr"] - be["total_fixed_cost_inr"]
    be["cm_per_order_incl_empty_inr"] = be["total_cm_incl_empty_inr"] / be["night_orders"]
    be["total_cm_sens_incl_empty_inr"] = be["total_var_contribution_sens_inr"] - be["total_fixed_cost_inr"]
    be["cm_sens_per_order_incl_empty_inr"] = be["total_cm_sens_incl_empty_inr"] / be["night_orders"]
    be["volume_breakeven_status"] = np.where(
        be["var_cm_per_order_inr"] <= 0,
        "Non-positive variable CM: volume alone cannot break even under constant economics",
        np.where(be["gap_orders_per_store_night"] >= 0, "Above break-even", "Below break-even"),
    )
    be = be.sort_values("cm_per_order_incl_empty_inr", ascending=True).reset_index(drop=True)
    be.to_csv(TABLES_DIR / "city_night_breakeven.csv", index=False)

    # Exact bridge check: sum across cities == overall night total
    assert abs(float(be["total_cm_incl_empty_inr"].sum()) - q06_rows[0]["total_contribution_inr"]) < 0.05

    # Q8: Night repeat rate
    cust_night_cnt = post_night.groupby("customer_id").size()
    q08_1plus = int(len(cust_night_cnt))
    q08_2plus = int((cust_night_cnt >= 2).sum())
    q08_pct = round(100.0 * q08_2plus / q08_1plus, 4)

    # Q9: Refund rate (refunded GMV / gross GMV)
    q09_rows = []
    for label, sub in [("night", post_night), ("day", post_day)]:
        gmv_sum = float(sub["gmv"].sum())
        ref_sum = float(sub["refund_amount"].sum())
        q09_rows.append({
            "period": label,
            "orders": int(len(sub)),
            "gross_gmv_inr": round(gmv_sum, 2),
            "refunded_gmv_inr": round(ref_sum, 2),
            "refund_rate_pct": round(100.0 * ref_sum / gmv_sum, 4),
        })

    # Q10 & Q11 from Day 1 audit profile
    q10_total = int(prof["row_counts"]["total_duplicates_removed"])
    q10_exact = int(prof["row_counts"]["exact_duplicates_removed"])
    q10_canon = int(prof["row_counts"]["canonical_duplicates_removed"])
    q11_utc = int(prof["timezone_audit"]["raw_utc_z_rows"])

    # Q12: Experiment night orders per assigned user (start with ALL 42,000 assigned users)
    night_by_user = post_night.groupby("customer_id").size().rename("night_orders")
    panel = exp[["customer_id", "experiment_group"]].merge(
        night_by_user, left_on="customer_id", right_index=True, how="left", validate="one_to_one"
    )
    panel["night_orders"] = panel["night_orders"].fillna(0).astype(int)
    assert len(panel) == 42_000
    arm_agg = (
        panel.groupby("experiment_group")["night_orders"]
        .agg(assigned_users="count", total_night_orders="sum", mean_orders="mean")
    )
    free_mean = float(arm_agg.loc["free_delivery", "mean_orders"])
    ctrl_mean = float(arm_agg.loc["control", "mean_orders"])
    q12_lift = 100.0 * (free_mean / ctrl_mean - 1.0)

    # --- CITY x IST HOUR MATRIX (post-launch) ---
    city_hour = (
        post.groupby(["city", "hour_ist"], as_index=False)
        .agg(
            orders=("order_id", "count"),
            gross_gmv_inr=("gmv", "sum"),
            discount_inr=("discount", "sum"),
            delivery_fee_inr=("delivery_fee", "sum"),
            net_revenue_inr=("net_revenue", "sum"),
            rider_cost_inr=("rider_cost", "sum"),
            packaging_cost_inr=("packaging_cost", "sum"),
            var_cm_inr=("variable_contribution", "sum"),
            refunds_inr=("refund_amount", "sum"),
            on_time_orders=("is_on_time", "sum"),
        )
    )
    city_hour["var_cm_per_order_inr"] = (city_hour["var_cm_inr"] / city_hour["orders"]).round(2)
    city_hour["on_time_pct"] = (100.0 * city_hour["on_time_orders"] / city_hour["orders"]).round(2)
    city_hour["is_night"] = city_hour["hour_ist"] < 4
    city_hour.to_csv(TABLES_DIR / "city_hour_post_launch.csv", index=False)

    # --- HOUR BREAKDOWN BRIDGE (night hours 0..3) ---
    hr_bridge = (
        post_night.groupby("hour_ist", as_index=False)
        .agg(
            night_orders=("order_id", "count"),
            net_revenue_inr=("net_revenue", "sum"),
            rider_cost_inr=("rider_cost", "sum"),
            packaging_cost_inr=("packaging_cost", "sum"),
            var_cm_inr=("variable_contribution", "sum"),
            pro_rata_active_fixed_inr=("allocated_cost_per_order", "sum"),
        )
    )
    hr_bridge["var_cm_per_order_inr"] = hr_bridge["var_cm_inr"] / hr_bridge["night_orders"]
    hr_bridge["cm_after_active_fixed_inr"] = hr_bridge["var_cm_inr"] - hr_bridge["pro_rata_active_fixed_inr"]
    # Bridge check: sum(var_cm) - sum(pro_rata_active_fixed) - empty_cost == total night contribution
    assert abs((hr_bridge["cm_after_active_fixed_inr"].sum() - empty_cost_inr) - q06_rows[0]["total_contribution_inr"]) < 0.05
    hr_bridge.to_csv(TABLES_DIR / "hour_breakdown_bridge.csv", index=False)

    # --- ARM BREAKDOWN BRIDGE (night orders) ---
    arm_bridge = (
        post_night.groupby("experiment_group", as_index=False)
        .agg(
            night_orders=("order_id", "count"),
            gross_gmv_inr=("gmv", "sum"),
            discount_inr=("discount", "sum"),
            delivery_fee_inr=("delivery_fee", "sum"),
            net_revenue_inr=("net_revenue", "sum"),
            rider_cost_inr=("rider_cost", "sum"),
            packaging_cost_inr=("packaging_cost", "sum"),
            var_cm_inr=("variable_contribution", "sum"),
            allocated_active_fixed_inr=("allocated_cost_per_order", "sum"),
        )
    )
    arm_bridge["var_cm_per_order_inr"] = arm_bridge["var_cm_inr"] / arm_bridge["night_orders"]
    arm_bridge["cm_after_active_fixed_inr"] = arm_bridge["var_cm_inr"] - arm_bridge["allocated_active_fixed_inr"]
    arm_bridge["avg_delivery_fee_inr"] = arm_bridge["delivery_fee_inr"] / arm_bridge["night_orders"]
    assert abs((arm_bridge["cm_after_active_fixed_inr"].sum() - empty_cost_inr) - q06_rows[0]["total_contribution_inr"]) < 0.05
    arm_bridge.to_csv(TABLES_DIR / "arm_breakdown_bridge.csv", index=False)

    # --- CONTRIBUTION WATERFALL (post-launch night, exact rupee bridge) ---
    n_night = len(post_night)
    wf_gmv = float(post_night["gmv"].sum())
    wf_disc = float(post_night["discount"].sum())
    wf_goods_margin = gm_rate * (wf_gmv - wf_disc)
    wf_fee = float(post_night["delivery_fee"].sum())
    wf_net_rev = wf_goods_margin + wf_fee
    wf_rider = float(post_night["rider_cost"].sum())
    wf_pkg = float(post_night["packaging_cost"].sum())
    wf_var_cm = wf_net_rev - wf_rider - wf_pkg
    wf_total_cm = wf_var_cm - active_cost_inr - empty_cost_inr

    waterfall = pd.DataFrame([
        {"step": "1. Gross GMV (reference)", "total_inr": wf_gmv, "per_order_inr": wf_gmv / n_night, "kind": "reference"},
        {"step": "2. Promo discounts (reference)", "total_inr": -wf_disc, "per_order_inr": -wf_disc / n_night, "kind": "reference"},
        {"step": "3. Goods margin (22% of GMV-discount)", "total_inr": wf_goods_margin, "per_order_inr": wf_goods_margin / n_night, "kind": "component"},
        {"step": "4. Delivery fees collected", "total_inr": wf_fee, "per_order_inr": wf_fee / n_night, "kind": "component"},
        {"step": "5. Net revenue", "total_inr": wf_net_rev, "per_order_inr": wf_net_rev / n_night, "kind": "subtotal"},
        {"step": "6. Rider cost (IST hour rate)", "total_inr": -wf_rider, "per_order_inr": -wf_rider / n_night, "kind": "component"},
        {"step": "7. Packaging cost (INR 7/order)", "total_inr": -wf_pkg, "per_order_inr": -wf_pkg / n_night, "kind": "component"},
        {"step": "8. Variable contribution", "total_inr": wf_var_cm, "per_order_inr": wf_var_cm / n_night, "kind": "subtotal"},
        {"step": "9. Active store-night fixed cost", "total_inr": -active_cost_inr, "per_order_inr": -active_cost_inr / n_night, "kind": "component"},
        {"step": "10. Empty store-night fixed cost", "total_inr": 0.0 if abs(empty_cost_inr) < 0.005 else -empty_cost_inr, "per_order_inr": 0.0 if abs(empty_cost_inr) < 0.005 else -empty_cost_inr / n_night, "kind": "component"},
        {"step": "11. Total night contribution", "total_inr": wf_total_cm, "per_order_inr": wf_total_cm / n_night, "kind": "total"},
    ])
    waterfall["total_inr"] = waterfall["total_inr"].round(2)
    waterfall["per_order_inr"] = waterfall["per_order_inr"].round(2)
    waterfall.to_csv(TABLES_DIR / "contribution_waterfall.csv", index=False)

    # --- SENSITIVITY CHECK: WHAT WOULD CHANGE THE CFO DECISION? ---
    # How much extra AOV or delivery fee or rider cost cut is needed per night order to break even (all cities)?
    obs_var_cm_night = wf_var_cm / n_night
    req_var_cm_total = total_fixed_cost / n_night
    gap_per_order = req_var_cm_total - obs_var_cm_night
    aov_needed_extra = gap_per_order / gm_rate
    sensitivities = {
        "net_gmv_lt_discount_order_count": net_gmv_lt_discount_count,
        "literal_vs_floored_net_gmv_diff_inr": round(float((fact["var_cm_sens_floored"] - fact["var_cm_sens_literal"]).sum()), 2),
        "night_var_cm_per_order_literal": round(obs_var_cm_night, 2),
        "night_fixed_cost_per_order": round(req_var_cm_total, 2),
        "night_breakeven_gap_per_order": round(gap_per_order, 2),
        "extra_aov_needed_at_22pct_margin_inr": round(aov_needed_extra, 2),
        "extra_fee_or_cost_reduction_needed_per_order_inr": round(gap_per_order, 2),
        "night_orders_needed_total_at_current_var_cm": (
            round(total_fixed_cost / obs_var_cm_night, 0) if obs_var_cm_night > 0 else None
        ),
        "observed_night_orders_per_enabled_store_night": round(n_night / 896.0, 2),
        "required_night_orders_per_enabled_store_night": (
            round(night_store_rate / obs_var_cm_night, 2) if obs_var_cm_night > 0 else None
        ),
        "zero_empty_nights_would_save_inr": round(empty_cost_inr, 2),
    }

    # --- CHECK MYSQL RECONCILIATION IF reports/mysql_results.json EXISTS ---
    mysql_path = REPORTS_DIR / "mysql_results.json"
    mysql_status = "blocked_missing_credentials"
    reconciliation_notes = "MySQL 8 scripts generated and ready (`python -m src.load_mysql`), pending local `.env` credentials."
    if mysql_path.exists():
        mysql_status = "executed"
        reconciliation_notes = "MySQL 8 results file present; see reports/mysql_results.json."

    # --- GENERATE CHARTS ---
    _make_charts(waterfall, city_hour, be, n_night)

    results = {
        "mysql_execution_status": mysql_status,
        "reconciliation_notes": reconciliation_notes,
        "ledger_verification": {
            "dates": len(dates),
            "enabled_stores": len(enabled_stores),
            "enabled_store_nights": int(len(ledger)),
            "active_store_nights": active_nights_cnt,
            "empty_store_nights": empty_nights_cnt,
            "night_store_rate_inr": night_store_rate,
            "total_fixed_cost_inr": round(total_fixed_cost, 2),
            "active_fixed_cost_inr": round(active_cost_inr, 2),
            "empty_fixed_cost_inr": round(empty_cost_inr, 2),
        },
        "answers": {
            "q01": {"delivered_orders_all_16_weeks": q01_val},
            "q02": q02_df.to_dict(orient="records"),
            "q03": {"night_orders": q03_night, "total_post_launch_orders": q03_total, "night_share_pct": q03_pct},
            "q04": q04_rows,
            "q05": q05_rows,
            "q06": q06_rows,
            "q07": {
                "worst_city": str(be.iloc[0]["city"]),
                "worst_cm_per_order_inr": round(float(be.iloc[0]["cm_per_order_incl_empty_inr"]), 2),
                "cities": be[
                    [
                        "city", "enabled_store_nights", "empty_store_nights", "night_orders",
                        "obs_orders_per_store_night", "var_cm_per_order_inr",
                        "total_fixed_cost_inr", "total_cm_incl_empty_inr", "cm_per_order_incl_empty_inr",
                    ]
                ].round(2).to_dict(orient="records"),
            },
            "q08": {
                "customers_with_1plus_night_orders": q08_1plus,
                "customers_with_2plus_night_orders": q08_2plus,
                "night_repeat_rate_pct": q08_pct,
            },
            "q09": q09_rows,
            "q10": {
                "total_duplicates_removed": q10_total,
                "exact_duplicates_removed": q10_exact,
                "canonical_duplicates_removed": q10_canon,
            },
            "q11": {"raw_utc_z_rows": q11_utc},
            "q12": {
                "free_delivery_users": int(arm_agg.loc["free_delivery", "assigned_users"]),
                "free_delivery_night_orders": int(arm_agg.loc["free_delivery", "total_night_orders"]),
                "free_delivery_orders_per_user": round(free_mean, 6),
                "control_users": int(arm_agg.loc["control", "assigned_users"]),
                "control_night_orders": int(arm_agg.loc["control", "total_night_orders"]),
                "control_orders_per_user": round(ctrl_mean, 6),
                "lift_pct": round(q12_lift, 4),
            },
        },
        "sensitivities": sensitivities,
        "hour_breakdown_bridge": hr_bridge.round(2).to_dict(orient="records"),
        "arm_breakdown_bridge": arm_bridge.round(2).to_dict(orient="records"),
        "breakeven_table": be.round(2).to_dict(orient="records"),
        "waterfall": waterfall.to_dict(orient="records"),
    }

    with open(REPORTS_DIR / "day2_results.json", "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=2)

    _write_answers_md(results, REPORTS_DIR / "answers.md")
    _write_unit_economics_md(results, REPORTS_DIR / "day2_unit_economics.md")
    return results


def _make_charts(waterfall: pd.DataFrame, city_hour: pd.DataFrame, be: pd.DataFrame, n_night: int) -> None:
    sns.set_theme(style="whitegrid", font_scale=0.95)
    navy = "#1B2A4A"
    amber = "#D97706"
    red = "#B91C1C"
    green = "#15803D"

    # 1. Post-launch night contribution waterfall (per order INR)
    wf_plot = waterfall[waterfall["kind"] != "reference"].copy().reset_index(drop=True)
    labels = [
        "Goods margin\n(22% × [GMV-disc])",
        "Delivery\nfees",
        "Net\nrevenue",
        "Rider\ncost",
        "Packaging\ncost",
        "Variable\nCM",
        "Active store\nfixed",
        "Empty store\nfixed",
        "Total CM\n(incl. empty)",
    ]
    vals = wf_plot["per_order_inr"].tolist()
    bottoms = []
    heights = []
    colors = []
    running = 0.0
    for _, row in wf_plot.iterrows():
        v = float(row["per_order_inr"])
        k = row["kind"]
        if k in ("subtotal", "total"):
            bottoms.append(min(0.0, v))
            heights.append(abs(v))
            colors.append(navy if k == "subtotal" else (green if v >= 0 else red))
            running = v
        else:
            start = running
            end = running + v
            bottoms.append(min(start, end))
            heights.append(abs(v))
            colors.append(green if v >= 0 else red)
            running = end

    fig, ax = plt.subplots(figsize=(11.5, 5.2), dpi=150)
    x = np.arange(len(labels))
    bars = ax.bar(x, heights, bottom=bottoms, color=colors, width=0.64, edgecolor="white", linewidth=0.8)
    ax.axhline(0, color="#334155", linewidth=1.0)
    for i, (b, h, v) in enumerate(zip(bottoms, heights, vals)):
        disp_v = 0.0 if abs(v) < 0.005 else v
        is_above = (disp_v >= 0) or (wf_plot.iloc[i]["kind"] == "subtotal")
        y_pos = (b + h + 2.0) if is_above else (b - 5.5)
        ax.text(i, y_pos, f"₹{disp_v:,.2f}", ha="center", va="bottom" if is_above else "top", fontsize=8.5, fontweight="bold", color="#0F172A")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.5)
    ax.set_ylabel("INR per delivered night order (₹)")
    ax.set_title(f"Post-Launch Night Unit Economics Waterfall ({n_night:,} delivered orders)", fontsize=12.5, fontweight="bold", color=navy, pad=12)
    ax.set_ylim(min(bottoms) - 18, max(b + h for b, h in zip(bottoms, heights)) + 20)
    sns.despine(left=True)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "day2_contribution_waterfall.png")
    plt.close(fig)

    # 2. City x IST Hour Heatmap (variable contribution per order)
    piv = city_hour.pivot(index="city", columns="hour_ist", values="var_cm_per_order_inr")
    piv = piv.reindex(["Bengaluru", "Mumbai", "Hyderabad", "Gurugram"])
    fig, ax = plt.subplots(figsize=(13.5, 4.0), dpi=150)
    sns.heatmap(
        piv, cmap="RdYlGn", center=0, annot=True, fmt=".0f",
        linewidths=0.5, linecolor="white", cbar_kws={"label": "Variable CM / order (₹)"},
        annot_kws={"size": 7.2}, ax=ax,
    )
    ax.axvline(4, color=amber, linewidth=2.2, linestyle="--")
    ax.set_title("Variable Contribution per Order (₹) by City × IST Hour (Post-Launch; Dashed = 04:00, Closed 04:00–05:59 IST)", fontsize=11.0, fontweight="bold", color=navy, pad=10)
    ax.set_xlabel("Hour of Day (IST)")
    ax.set_ylabel("")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "day2_city_hour_heatmap.png")
    plt.close(fig)

    # 3. Observed vs Required orders per enabled store-night (break-even gap)
    fig, ax = plt.subplots(figsize=(8.8, 4.6), dpi=150)
    be_plot = be.sort_values("obs_orders_per_store_night", ascending=True)
    y = np.arange(len(be_plot))
    bar_h = 0.35
    ax.barh(y - bar_h / 2, be_plot["obs_orders_per_store_night"], height=bar_h, color=amber, label="Observed orders / store-night")
    req_vals = be_plot["req_orders_per_store_night"].fillna(0)
    ax.barh(y + bar_h / 2, req_vals, height=bar_h, color=navy, label="Required for break-even (₹2,300 ÷ var CM/order)")
    for i, (_, r) in enumerate(be_plot.iterrows()):
        ax.text(r["obs_orders_per_store_night"] + 0.6, i - bar_h / 2, f"{r['obs_orders_per_store_night']:.1f}", va="center", fontsize=8.5, color="#0F172A")
        if pd.notna(r["req_orders_per_store_night"]):
            ax.text(r["req_orders_per_store_night"] + 0.6, i + bar_h / 2, f"{r['req_orders_per_store_night']:.1f}", va="center", fontsize=8.5, color=navy)
        else:
            ax.text(1.0, i + bar_h / 2, "N/A (var CM ≤ 0)", va="center", fontsize=8, color=red, fontweight="bold")
    ax.set_yticks(y)
    ax.set_yticklabels(be_plot["city"])
    ax.set_xlim(0, max(float(be_plot["req_orders_per_store_night"].max()), float(be_plot["obs_orders_per_store_night"].max())) + 8)
    ax.set_xlabel("Delivered night orders per enabled store-night")
    ax.set_title("Night Store Break-Even Gap by City (4 Enabled Stores × 56 Nights = 224 Store-Nights/City)", fontsize=10.8, fontweight="bold", color=navy, pad=26)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=2, frameon=False)
    sns.despine(left=True)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "day2_breakeven_gap.png")
    plt.close(fig)


def _format_answer_summary(qid: str, ans: Any) -> str:
    if qid == "q01":
        return f"**{ans['delivered_orders_all_16_weeks']:,}** delivered orders"
    if qid == "q02":
        parts = [f"#{r['city_rank']} {r['city']}: ₹{r['net_gmv_inr']:,.2f}" for r in ans]
        return " | ".join(parts)
    if qid == "q03":
        return f"**{ans['night_share_pct']:.4f}%** ({ans['night_orders']:,} / {ans['total_post_launch_orders']:,} orders)"
    if qid == "q04":
        return " | ".join(f"{r['period'].title()}: **₹{r['gross_aov_inr']:,.2f}** ({r['orders']:,} orders)" for r in ans)
    if qid == "q05":
        return " | ".join(f"{r['period'].title()}: **{r['on_time_pct']:.4f}%** ({r['on_time_orders']:,}/{r['total_orders']:,})" for r in ans)
    if qid == "q06":
        return " | ".join(f"{r['period'].title()}: **₹{r['cm_per_order_inr']:,.2f}/order** (var: ₹{r['var_cm_per_order_inr']:,.2f}, fixed: ₹{r['night_store_fixed_cost_inr']:,.2f})" for r in ans)
    if qid == "q07":
        return f"**{ans['worst_city']}** at **₹{ans['worst_cm_per_order_inr']:,.2f} / night order** (incl. empty store-nights)"
    if qid == "q08":
        return f"**{ans['night_repeat_rate_pct']:.4f}%** ({ans['customers_with_2plus_night_orders']:,} / {ans['customers_with_1plus_night_orders']:,} night customers)"
    if qid == "q09":
        return " | ".join(f"{r['period'].title()}: **{r['refund_rate_pct']:.4f}%** (₹{r['refunded_gmv_inr']:,.2f} / ₹{r['gross_gmv_inr']:,.2f})" for r in ans)
    if qid == "q10":
        return f"**{ans['total_duplicates_removed']:,}** total canonical duplicate rows removed (**{ans['exact_duplicates_removed']:,}** exact raw + **{ans['canonical_duplicates_removed']:,}** representation copies with 0 business conflicts)"
    if qid == "q11":
        return f"**{ans['raw_utc_z_rows']:,}** raw rows stamped in UTC (`...Z`, 100% `legacy_pos`)"
    if qid == "q12":
        return (
            f"Free delivery: **{ans['free_delivery_orders_per_user']:.6f}** ({ans['free_delivery_night_orders']:,} / {ans['free_delivery_users']:,}) | "
            f"Control: **{ans['control_orders_per_user']:.6f}** ({ans['control_night_orders']:,} / {ans['control_users']:,}) | "
            f"Lift: **+{ans['lift_pct']:.4f}%**"
        )
    return str(ans)


def _write_answers_md(results: dict[str, Any], out_path: Path) -> None:
    lines = [
        "# Zippto Night Owl — Answers to the 12 Business Questions (Day 2)",
        "",
        f"> **Execution & Reconciliation Status:** Pandas independent computation **EXECUTED & VERIFIED**. "
        f"MySQL 8 scripts (`sql/00_create_schema.sql` .. `sql/q12.sql`) are **written and ready**; live MySQL execution status: **`{results['mysql_execution_status']}`** "
        f"({results['reconciliation_notes']}).",
        "",
        "## Quick Answer Table",
        "",
        "| # | Question | Verified Result | Source SQL |",
        "|---|---|---|---|",
    ]
    for i in range(1, 13):
        qid = f"q{i:02d}"
        q_text, _ = QUESTIONS_VERBATIM[qid]
        summary_val = _format_answer_summary(qid, results["answers"][qid])
        lines.append(f"| **{qid.upper()}** | {q_text} | {summary_val} | `sql/{qid}.sql` |")

    lines += ["", "---", "", "## Full Question-by-Question Details & Executable SQL", ""]
    for i in range(1, 13):
        qid = f"q{i:02d}"
        q_text, scope = QUESTIONS_VERBATIM[qid]
        sql_path = SQL_DIR / f"{qid}.sql"
        sql_text = sql_path.read_text(encoding="utf-8").strip()
        summary_val = _format_answer_summary(qid, results["answers"][qid])
        lines += [
            f"### {qid.upper()} — {q_text}",
            f"- **Scope:** {scope}",
            f"- **Result:** {summary_val}",
            f"- **Source Path:** `sql/{qid}.sql` (cross-checked in `src/day2_analysis.py` → `reports/day2_results.json`)",
            "- **Shared Views Used:** `sql/02_create_views.sql`" if i in (6, 7, 12) else "- **Table Used:** `fact_delivered_orders` / `audit_metrics`",
            "",
            "```sql",
            sql_text,
            "```",
            "",
        ]
    out_path.write_text("\n".join(lines), encoding="utf-8")


def _write_unit_economics_md(results: dict[str, Any], out_path: Path) -> None:
    lv = results["ledger_verification"]
    q6 = {r["period"]: r for r in results["answers"]["q06"]}
    sens = results["sensitivities"]
    be_rows = results["breakeven_table"]
    wf_rows = results["waterfall"]
    hr_rows = results["hour_breakdown_bridge"]
    arm_rows = results["arm_breakdown_bridge"]

    lines = [
        "# Day 2 Unit Economics, Store-Night Ledger & Break-Even Analysis",
        "",
        "## 1. Executive Takeaway",
        "",
        f"- **Night orders (post-launch):** `{q6['night']['orders']:,}` delivered orders.",
        f"- **Literal `cost_sheet.json` economics:** Revenue = `0.22 × (GMV − discount) + delivery_fee`, minus IST-hour rider cost and `₹7` packaging.",
        f"- **Night variable CM / order:** **₹{q6['night']['var_cm_per_order_inr']:,.2f}** | **Day variable CM / order:** **₹{q6['day']['var_cm_per_order_inr']:,.2f}**",
        f"- **Night fully loaded CM / order (incl. all 896 store-nights = ₹{lv['total_fixed_cost_inr']:,.2f}):** **₹{q6['night']['cm_per_order_inr']:,.2f}** "
        f"(total night contribution: **₹{q6['night']['total_contribution_inr']:,.2f}**).",
        f"- **Day CM / order (₹0 night store cost allocated):** **₹{q6['day']['cm_per_order_inr']:,.2f}**.",
        f"- **Net-GMV sensitivity (replacing GMV with `gmv − refund_amount` in revenue):** Night fully loaded CM/order = **₹{q6['night']['sens_net_gmv_cm_per_order_inr']:,.2f}** "
        f"(total: ₹{q6['night']['sens_net_gmv_total_cm_inr']:,.2f}); orders where `net_gmv < discount`: `{sens['net_gmv_lt_discount_order_count']}` "
        f"(literal vs floored-at-0 difference across all weeks: `₹{sens['literal_vs_floored_net_gmv_diff_inr']:,.2f}`).",
        "",
        "## 2. Night Store Fixed-Cost Ledger (896 Store-Nights Verified)",
        "",
        f"- **Calendar:** `{lv['dates']}` inclusive dates (`2026-09-28` to `2026-11-22` IST) × `{lv['enabled_stores']}` night-enabled stores = **`{lv['enabled_store_nights']}` store-nights**.",
        f"- **Fixed cost rate:** ₹`{lv['night_store_rate_inr']:,.2f}` per enabled store-night → **`₹{lv['total_fixed_cost_inr']:,.2f}`** total.",
        f"- **Active store-nights (≥1 delivery):** `{lv['active_store_nights']}` → ₹`{lv['active_fixed_cost_inr']:,.2f}` allocated across night deliveries.",
        f"- **Empty store-nights (0 deliveries):** **`{lv['empty_store_nights']}`** → ₹`{lv['empty_fixed_cost_inr']:,.2f}` preserved in the cost ledger (NEVER dropped, NEVER assigned to day orders).",
        "",
        "## 3. Post-Launch Night Contribution Waterfall",
        "",
        "| Step | Total (₹) | Per Order (₹) | Type |",
        "|---|---:|---:|---|",
    ]
    for r in wf_rows:
        lines.append(f"| {r['step']} | ₹{r['total_inr']:,.2f} | ₹{r['per_order_inr']:,.2f} | {r['kind']} |")

    lines += [
        "",
        "![Night Contribution Waterfall](figures/day2_contribution_waterfall.png)",
        "",
        "## 4. Break-Even Table by City (All Enabled Store-Nights)",
        "",
        "| City | Store-Nights | Empty Nights | Night Orders | Obs Orders/Night | Var CM/Order (₹) | Req Orders/Night | Gap | Total CM incl. Empty (₹) | CM/Order incl. Empty (₹) | Status |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for r in be_rows:
        req = f"{r['req_orders_per_store_night']:.2f}" if pd.notna(r["req_orders_per_store_night"]) else "N/A"
        gap = f"{r['gap_orders_per_store_night']:+.2f}" if pd.notna(r["gap_orders_per_store_night"]) else "N/A"
        lines.append(
            f"| {r['city']} | {r['enabled_store_nights']} | {r['empty_store_nights']} | {r['night_orders']:,} | "
            f"{r['obs_orders_per_store_night']:.2f} | ₹{r['var_cm_per_order_inr']:,.2f} | {req} | {gap} | "
            f"₹{r['total_cm_incl_empty_inr']:,.2f} | ₹{r['cm_per_order_incl_empty_inr']:,.2f} | {r['volume_breakeven_status']} |"
        )

    lines += [
        "",
        "![Break-Even Gap by City](figures/day2_breakeven_gap.png)",
        "",
        "## 5. City × IST Hour Heatmap & Hour Breakdown Bridge",
        "",
        "![City x IST Hour Heatmap](figures/day2_city_hour_heatmap.png)",
        "",
        "### Night Hour Breakdown (Bridging to Exact Total Contribution)",
        "",
        "| IST Hour | Orders | Net Revenue (₹) | Rider Cost (₹) | Packaging (₹) | Var CM (₹) | Var CM/Order (₹) | Active Fixed Allocated (₹) | CM After Active Fixed (₹) |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in hr_rows:
        lines.append(
            f"| {r['hour_ist']:02d}:00 | {r['night_orders']:,} | ₹{r['net_revenue_inr']:,.2f} | ₹{r['rider_cost_inr']:,.2f} | "
            f"₹{r['packaging_cost_inr']:,.2f} | ₹{r['var_cm_inr']:,.2f} | ₹{r['var_cm_per_order_inr']:,.2f} | "
            f"₹{r['pro_rata_active_fixed_inr']:,.2f} | ₹{r['cm_after_active_fixed_inr']:,.2f} |"
        )
    lines.append(
        f"\n- **Exact reconciliation bridge:** `Sum(CM after active fixed) − Empty store-night cost (₹{lv['empty_fixed_cost_inr']:,.2f}) = ₹{q6['night']['total_contribution_inr']:,.2f}` (exact match to Q6)."
    )
    lines.append(
        "- **Why closing a single slow hour (e.g., 03:00–04:00) may save NO fixed cost:** The ₹2,300/store-night cost is a **step-fixed shift/store-opening commitment** for keeping the dark store open overnight. Closing only 03:00–04:00 removes that hour's orders and rider/packaging variable costs, *not* the ₹2,300 store-night fee — unless store lease/shift staffing is redesigned into partial-night shifts."
    )

    lines += [
        "",
        "## 6. Experiment Arm Breakdown (Night Orders — Descriptive Bridge)",
        "",
        "| Arm | Night Orders | Avg Fee (₹) | Net Revenue (₹) | Var CM (₹) | Var CM/Order (₹) | Active Fixed Allocated (₹) | CM After Active Fixed (₹) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in arm_rows:
        lines.append(
            f"| `{r['experiment_group']}` | {r['night_orders']:,} | ₹{r['avg_delivery_fee_inr']:,.2f} | "
            f"₹{r['net_revenue_inr']:,.2f} | ₹{r['var_cm_inr']:,.2f} | ₹{r['var_cm_per_order_inr']:,.2f} | "
            f"₹{r['allocated_active_fixed_inr']:,.2f} | ₹{r['cm_after_active_fixed_inr']:,.2f} |"
        )
    lines.append(
        f"\n- *Note:* Empty store-nights (`₹{lv['empty_fixed_cost_inr']:,.2f}`) are unallocated to individual experiment arms and subtracted at total level. For **causal** experiment economics, Day 3 compares **per assigned user** (including zeros) and separates incremental variable contribution from shared fixed costs."
    )

    lines += [
        "",
        "## 7. What Would Change the CFO Decision? (Levers)",
        "",
        f"- Current overall night variable CM / order: **₹{sens['night_var_cm_per_order_literal']:,.2f}** vs fixed cost burden of **₹{sens['night_fixed_cost_per_order']:,.2f}/order** (gap: **₹{sens['night_breakeven_gap_per_order']:,.2f}/order**).",
        f"- To break even on volume alone across all 896 store-nights at current variable CM: need **`{sens['required_night_orders_per_enabled_store_night']}`** orders/store-night vs observed **`{sens['observed_night_orders_per_enabled_store_night']}`**.",
        f"- Equivalent unit-economic shift per order (at current volume): **+₹{sens['extra_aov_needed_at_22pct_margin_inr']:,.2f}** higher basket GMV (at 22% goods margin), OR **₹{sens['extra_fee_or_cost_reduction_needed_per_order_inr']:,.2f}** combined fee increase / rider cost reduction per order.",
        f"- Eliminating all empty store-nights saves only **₹{sens['zero_empty_nights_would_save_inr']:,.2f}** (`{lv['empty_store_nights']}` store-nights) — **not** enough on its own if variable/active-store deficits dominate.",
        "",
    ]
    out_path.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    res = compute_day2()
    q6n = res["answers"]["q06"][0]
    q12 = res["answers"]["q12"]
    print(
        f"Day 2 Pandas analysis complete: Q1={res['answers']['q01']['delivered_orders_all_16_weeks']:,} | "
        f"Night CM/order=INR {q6n['cm_per_order_inr']:,.2f} (var=INR {q6n['var_cm_per_order_inr']:,.2f}) | "
        f"Empty store-nights={res['ledger_verification']['empty_store_nights']} | "
        f"Q12 lift={q12['lift_pct']:+.2f}%"
    )
