"""Zippto Night Owl — Interactive Executive Dashboard (Streamlit Fallback & Live App).

Powered exclusively by zero-PII aggregated public tables in `dashboard_data/`.
All KPIs, filters, fixed-cost rules, and repeat-rate lookups match the verified
Day 1-3 pipeline and the Power BI artifact suite in `powerbi/`.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DASH_DIR = Path(__file__).resolve().parent / "dashboard_data"

NAVY = "#1B2A4A"
AMBER = "#D97706"
GREEN = "#15803D"
RED = "#B91C1C"
SLATE = "#64748B"
BG = "#F8FAFC"

st.set_page_config(
    page_title="Zippto Night Owl | Unit Economics & Experiment Dashboard",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Accessible light canvas styling matching powerbi/zippto_theme.json
st.markdown(
    f"""
    <style>
      .stApp {{ background-color: {BG}; }}
      h1, h2, h3 {{ color: {NAVY}; }}
      div[data-testid="stMetric"] {{
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 12px 16px;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
      }}
      div[data-testid="stMetricLabel"] p {{
        color: #475569;
        font-weight: 600;
        font-size: 0.82rem;
      }}
      div[data-testid="stMetricValue"] {{
        color: {NAVY};
        font-weight: 700;
      }}
      .badge-note {{
        background-color: #FFF7ED;
        border-left: 4px solid {AMBER};
        padding: 8px 12px;
        border-radius: 4px;
        font-size: 0.88rem;
        color: #78350F;
        margin-bottom: 12px;
      }}
      .badge-info {{
        background-color: #EFF6FF;
        border-left: 4px solid {NAVY};
        padding: 8px 12px;
        border-radius: 4px;
        font-size: 0.88rem;
        color: {NAVY};
        margin-bottom: 12px;
      }}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_data() -> dict[str, pd.DataFrame]:
    return {
        "agg": pd.read_csv(DASH_DIR / "orders_agg.csv"),
        "ledger": pd.read_csv(DASH_DIR / "store_night_ledger.csv"),
        "exp_den": pd.read_csv(DASH_DIR / "exp_denominators.csv"),
        "repeat": pd.read_csv(DASH_DIR / "repeat_exact.csv"),
        "weekly": pd.read_csv(DASH_DIR / "weekly_experiment.csv"),
        "outcomes": pd.read_csv(DASH_DIR / "outcomes_experiment.csv"),
        "breakeven": pd.read_csv(DASH_DIR / "city_breakeven.csv"),
        "audit": pd.read_csv(DASH_DIR / "cleaning_audit.csv"),
        "qa": pd.read_csv(DASH_DIR / "dashboard_qa_matrix.csv"),
    }


def fmt_inr(val: float | None, decimals: int = 2) -> str:
    if val is None or pd.isna(val):
        return "—"
    sign = "-" if val < 0 else ""
    return f"{sign}₹{abs(val):,.{decimals}f}"


def fmt_pct(val: float | None, decimals: int = 2) -> str:
    if val is None or pd.isna(val):
        return "—"
    return f"{val:.{decimals}f}%"


def lookup_exact_repeat(
    rep_df: pd.DataFrame, city: str, launch_week: str, exp_group: str
) -> tuple[float | None, str]:
    """Never sum distinct customer counts across slices; return exact precomputed match only."""
    hit = rep_df[
        (rep_df["city"].astype(str) == city)
        & (rep_df["launch_week"].astype(str) == launch_week)
        & (rep_df["experiment_group"].astype(str) == exp_group)
    ]
    if len(hit) == 1:
        val = hit.iloc[0]["repeat_rate_pct"]
        c1 = int(hit.iloc[0]["customers_1plus"])
        c2 = int(hit.iloc[0]["customers_2plus"])
        if pd.isna(val):
            return None, "No night orders in slice"
        return float(val), f"Exact ({c2:,}/{c1:,} night users)"
    return None, "Unsupported multi-slice (avoids double-counting distinct users)"


def reset_filters() -> None:
    st.session_state["f_city"] = "All"
    st.session_state["f_hour_band"] = "All"
    st.session_state["f_week"] = "All"
    st.session_state["f_arm"] = "All"


def main() -> None:
    data = load_data()
    agg = data["agg"]
    ledger = data["ledger"]
    exp_den = data["exp_den"]
    rep_df = data["repeat"]

    # Initialize defaults
    for key in ("f_city", "f_hour_band", "f_week", "f_arm"):
        if key not in st.session_state:
            st.session_state[key] = "All"

    # Sidebar controls
    with st.sidebar:
        st.markdown(f"### 🦉 Zippto Night Owl")
        st.caption("Post-launch analytics: **28 Sep – 22 Nov 2026 IST** (8 weeks)")
        st.divider()

        page = st.radio(
            "Navigate",
            [
                "1. Executive Overview",
                "2. City Economics & Drill-Through",
                "3. Free-Delivery Experiment",
                "4. Audit & Definitions",
            ],
        )
        st.divider()
        st.markdown("**Synced Filters**")
        city_opts = ["All"] + sorted(agg["city"].unique().tolist())
        band_opts = ["All", "night_00_04", "day_06_22", "late_evening_22_24", "early_morning_04_06"]
        week_opts = ["All"] + [str(w) for w in range(1, 9)]
        arm_opts = ["All", "free_delivery", "control"]

        city_sel = st.selectbox("City", city_opts, key="f_city")
        band_sel = st.selectbox(
            "Hour Band (IST)",
            band_opts,
            format_func=lambda x: {
                "All": "All hours",
                "night_00_04": "Night (00:00–03:59)",
                "day_06_22": "Day (06:00–21:59)",
                "late_evening_22_24": "Late evening (22:00–23:59)",
                "early_morning_04_06": "Early morning (04:00–05:59, closed)",
            }[x],
            key="f_hour_band",
        )
        week_sel = st.selectbox(
            "Launch Week",
            week_opts,
            format_func=lambda x: "All weeks (W1–W8)" if x == "All" else f"Week {x}",
            key="f_week",
        )
        arm_sel = st.selectbox(
            "Experiment Arm",
            arm_opts,
            format_func=lambda x: "All users (42,000)" if x == "All" else x,
            key="f_arm",
        )
        st.button("↺ Reset Filters", on_click=reset_filters, width="stretch")
        st.divider()
        st.caption("Public zero-PII model · Reconciled to SQL & Python (`q01`–`q12`).")

    # Apply synced filters
    f = agg.copy()
    l = ledger.copy()
    e = exp_den.copy()
    if city_sel != "All":
        f = f[f["city"] == city_sel]
        l = l[l["city"] == city_sel]
        e = e[e["city"] == city_sel]
    if band_sel != "All":
        f = f[f["hour_band"] == band_sel]
    if week_sel != "All":
        f = f[f["launch_week"] == int(week_sel)]
        l = l[l["launch_week"] == int(week_sel)]
    if arm_sel != "All":
        f = f[f["experiment_group"] == arm_sel]
        e = e[e["experiment_group"] == arm_sel]

    includes_night = band_sel in ("All", "night_00_04")
    if includes_night and arm_sel == "All":
        fixed_cost = float(l["fixed_cost_inr"].sum())
        fixed_banner = (
            f"Night store fixed cost included: **{fmt_inr(fixed_cost, 0)}** "
            f"({len(l):,} enabled store-nights × ₹2,300; {int(l['is_empty_night'].sum())} empty nights)."
        )
    elif includes_night and arm_sel != "All":
        fixed_cost = 0.0
        fixed_banner = (
            f"Experiment arm **`{arm_sel}`** selected — shared night store fixed cost is **₹0 (unallocated across arms)** "
            "to prevent double-counting. Compare arms on **variable contribution**."
        )
    else:
        fixed_cost = 0.0
        fixed_banner = "Daytime/closed hour band selected — **night store fixed cost = ₹0** (never assigned to day orders)."

    # Dynamic title
    scope_txt = f"{'All Cities' if city_sel == 'All' else city_sel} · {'All Hours' if band_sel == 'All' else band_sel} · {'W1–W8' if week_sel == 'All' else f'W{week_sel}'} · {'All Arms' if arm_sel == 'All' else arm_sel}"
    st.title(f"Zippto Night Owl — {page.split('. ', 1)[1]}")
    st.caption(f"Active filter scope: **{scope_txt}**")

    # =====================================================================
    # PAGE 1: EXECUTIVE OVERVIEW
    # =====================================================================
    if page.startswith("1."):
        st.markdown(f"<div class='badge-info'>{fixed_banner}</div>", unsafe_allow_html=True)

        orders = int(f["orders"].sum())
        gross_gmv = float(f["gross_gmv"].sum())
        disc = float(f["discount"].sum())
        fee = float(f["delivery_fee"].sum())
        net_rev = float(f["net_revenue"].sum())
        rider = float(f["rider_cost"].sum())
        pkg = float(f["packaging_cost"].sum())
        var_cm = float(f["variable_contribution"].sum())
        tot_cm = var_cm - fixed_cost
        on_time = int(f["on_time_orders"].sum())

        aov = (gross_gmv / orders) if orders > 0 else None
        cm_per_order = (tot_cm / orders) if orders > 0 else None
        on_time_pct = (100.0 * on_time / orders) if orders > 0 else None
        rep_val, rep_note = lookup_exact_repeat(rep_df, city_sel, week_sel, arm_sel)

        c1, c2, c3, c4, c5, c6 = st.columns(6)
        c1.metric("Delivered Orders", f"{orders:,}")
        c2.metric("Gross GMV", fmt_inr(gross_gmv, 0))
        c3.metric("Gross AOV", fmt_inr(aov, 2))
        c4.metric("CM / Order", fmt_inr(cm_per_order, 2), help="Total contribution (variable CM minus applicable night fixed cost) divided by delivered orders.")
        c5.metric("Night Repeat Rate", fmt_pct(rep_val, 2), help=rep_note)
        c6.metric("On-Time %", fmt_pct(on_time_pct, 2), help="delivered_minutes <= promised_minutes")

        st.caption(f"Repeat rate status: *{rep_note}*")

        if orders == 0:
            st.warning(
                "Zero delivered orders match the current filter selection (e.g., stores are closed 04:00–05:59 IST). "
                "Ratios display `—` safely with no division errors."
            )
            return

        left, right = st.columns([1.35, 1.0])
        with left:
            st.subheader("Contribution Waterfall (₹ Total for Filtered Scope)")
            goods_margin = 0.22 * (gross_gmv - disc)
            wf_fig = go.Figure(
                go.Waterfall(
                    orientation="v",
                    measure=["relative", "relative", "total", "relative", "relative", "total", "relative", "total"],
                    x=[
                        "Goods margin<br>(22%×[GMV−disc])",
                        "Delivery<br>fees",
                        "Net<br>revenue",
                        "Rider<br>cost",
                        "Packaging<br>cost",
                        "Variable<br>CM",
                        "Night store<br>fixed cost",
                        "Total<br>CM",
                    ],
                    y=[goods_margin, fee, 0, -rider, -pkg, 0, -fixed_cost, 0],
                    text=[
                        fmt_inr(goods_margin, 0),
                        fmt_inr(fee, 0),
                        fmt_inr(net_rev, 0),
                        fmt_inr(-rider, 0),
                        fmt_inr(-pkg, 0),
                        fmt_inr(var_cm, 0),
                        fmt_inr(-fixed_cost, 0),
                        fmt_inr(tot_cm, 0),
                    ],
                    textposition="outside",
                    increasing={"marker": {"color": GREEN}},
                    decreasing={"marker": {"color": RED}},
                    totals={"marker": {"color": NAVY}},
                )
            )
            wf_fig.update_layout(
                height=390,
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
                margin=dict(l=20, r=20, t=25, b=25),
                yaxis_title="INR (₹)",
            )
            st.plotly_chart(wf_fig, width="stretch")

        with right:
            st.subheader("Night vs Day Comparison")
            comp_rows = []
            for lbl, flag in [("Night (00:00–03:59)", 1), ("Day (06:00–23:59)", 0)]:
                sub = f[f["is_night"] == flag]
                cnt = int(sub["orders"].sum())
                if cnt == 0:
                    comp_rows.append({"Period": lbl, "Orders": 0, "Gross AOV": "—", "On-Time %": "—", "Var CM/Order": "—", "Refund %": "—"})
                else:
                    g = float(sub["gross_gmv"].sum())
                    comp_rows.append({
                        "Period": lbl,
                        "Orders": f"{cnt:,}",
                        "Gross AOV": fmt_inr(g / cnt, 2),
                        "On-Time %": fmt_pct(100.0 * sub["on_time_orders"].sum() / cnt, 2),
                        "Var CM/Order": fmt_inr(sub["variable_contribution"].sum() / cnt, 2),
                        "Refund %": fmt_pct(100.0 * sub["refund_amount"].sum() / g, 2) if g > 0 else "—",
                    })
            st.dataframe(pd.DataFrame(comp_rows), hide_index=True, width="stretch")
            st.markdown(
                "<div class='badge-note'><b>Bottom line (all cities, post-launch):</b> "
                "Nights earn <b>₹48.71</b> variable CM/order, but fixed store-night cost (<b>₹70.23/order</b>) "
                "pulls fully loaded CM to <b>−₹21.52/order</b> (total <b>−₹6.32 lakh</b>). "
                "Bengaluru is nearly break-even (<b>−₹1.77/order</b>); Hyderabad & Gurugram drive 84% of the loss.</div>",
                unsafe_allow_html=True,
            )

    # =====================================================================
    # PAGE 2: CITY ECONOMICS & DRILL-THROUGH
    # =====================================================================
    elif page.startswith("2."):
        st.markdown(
            "<div class='badge-info'>Fixed-cost drill-through uses the complete <b>896 enabled store-night ledger</b> "
            "(16 night-enabled stores × 56 post-launch dates), preserving idle nights so no cost can disappear.</div>",
            unsafe_allow_html=True,
        )

        col1, col2 = st.columns([1.25, 1.0])
        with col1:
            st.subheader("City × IST Hour Variable CM / Order (₹)")
            if len(f) == 0:
                st.warning("No orders match the active filter slice.")
            else:
                ch = f.groupby(["city", "hour_ist"], as_index=False).agg(orders=("orders", "sum"), var_cm=("variable_contribution", "sum"))
                ch["var_cm_order"] = ch["var_cm"] / ch["orders"]
                piv = ch.pivot(index="city", columns="hour_ist", values="var_cm_order")
                hm = go.Figure(
                    data=go.Heatmap(
                        z=piv.values,
                        x=[f"{h:02d}" for h in piv.columns],
                        y=piv.index.tolist(),
                        colorscale="RdYlGn",
                        zmid=0,
                        text=piv.round(0).values,
                        texttemplate="%{text:.0f}",
                        hovertemplate="City: %{y}<br>Hour IST: %{x}:00<br>Var CM/Order: ₹%{z:.2f}<extra></extra>",
                    )
                )
                hm.update_layout(height=360, xaxis_title="IST Hour (04:00–05:59 closed)", margin=dict(l=20, r=20, t=20, b=20), paper_bgcolor="#FFFFFF")
                st.plotly_chart(hm, width="stretch")

        with col2:
            st.subheader("Night Volume vs Break-Even (Orders / Store-Night)")
            be = data["breakeven"].copy()
            if city_sel != "All":
                be = be[be["city"] == city_sel]
            be = be.sort_values("obs_orders_per_store_night")
            bar_fig = go.Figure()
            bar_fig.add_trace(go.Bar(y=be["city"], x=be["obs_orders_per_store_night"], name="Observed", orientation="h", marker_color=AMBER))
            bar_fig.add_trace(go.Bar(y=be["city"], x=be["req_orders_per_store_night"], name="Required (₹2,300 ÷ var CM)", orientation="h", marker_color=NAVY))
            bar_fig.update_layout(
                barmode="group",
                height=360,
                legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
                xaxis_title="Night orders / enabled store-night",
                margin=dict(l=20, r=20, t=40, b=20),
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
            )
            st.plotly_chart(bar_fig, width="stretch")

        st.divider()
        st.subheader("Drill-Through: City → Store → Date (All Enabled Store-Nights incl. Idle Nights)")
        drill_level = st.radio("Drill level", ["City", "Store", "Store × Date"], horizontal=True)
        ld = l.copy()
        if drill_level == "City":
            view = ld.groupby("city", as_index=False).agg(
                store_nights=("store_id", "count"),
                empty_nights=("is_empty_night", "sum"),
                night_orders=("night_orders", "sum"),
                var_cm=("night_var_cm", "sum"),
                fixed_cost=("fixed_cost_inr", "sum"),
                net_cm=("net_contribution_inr", "sum"),
            )
            view["obs_per_night"] = (view["night_orders"] / view["store_nights"]).round(2)
            view["cm_per_order"] = (view["net_cm"] / view["night_orders"]).round(2)
        elif drill_level == "Store":
            view = ld.groupby(["city", "store_id"], as_index=False).agg(
                store_nights=("order_date_ist", "count"),
                empty_nights=("is_empty_night", "sum"),
                night_orders=("night_orders", "sum"),
                var_cm=("night_var_cm", "sum"),
                fixed_cost=("fixed_cost_inr", "sum"),
                net_cm=("net_contribution_inr", "sum"),
            )
            view["obs_per_night"] = (view["night_orders"] / view["store_nights"]).round(2)
            view["cm_per_order"] = (view["net_cm"] / view["night_orders"]).round(2)
        else:
            view = ld[["order_date_ist", "launch_week", "city", "store_id", "night_orders", "is_empty_night", "night_var_cm", "fixed_cost_inr", "net_contribution_inr"]].sort_values(["city", "store_id", "order_date_ist"])
        st.dataframe(view, hide_index=True, width="stretch", height=340)

    # =====================================================================
    # PAGE 3: FREE-DELIVERY EXPERIMENT
    # =====================================================================
    elif page.startswith("3."):
        st.markdown(
            "<div class='badge-note'><b>Causal verdict (all 42,000 assigned users; SRM p = 0.34, max |SMD| = 0.026):</b> "
            "Waiving the ₹25 night fee lifts orders <b>+14.85%</b> (p &lt; 0.0001), <b>but</b> loses <b>₹12.48/user</b> in night variable CM "
            "(<b>−30.96%</b>) and <b>decays from +36.57% in W1 to −0.03% in W8</b> (novelty p &lt; 0.0001).</div>",
            unsafe_allow_html=True,
        )

        # Slice-aware experiment numerator/denominator readout (preserves zero-order users!)
        exp_sub = f[f["is_night"] == 1].groupby("experiment_group")["orders"].sum() if includes_night else pd.Series(dtype=float)
        den_sub = e.groupby("experiment_group")["assigned_users"].sum()
        free_u = int(den_sub.get("free_delivery", 0))
        ctrl_u = int(den_sub.get("control", 0))
        free_o = int(exp_sub.get("free_delivery", 0))
        ctrl_o = int(exp_sub.get("control", 0))
        free_rate = (free_o / free_u) if free_u > 0 else None
        ctrl_rate = (ctrl_o / ctrl_u) if ctrl_u > 0 else None
        lift = (100.0 * (free_rate / ctrl_rate - 1.0)) if (free_rate is not None and ctrl_rate and ctrl_rate > 0) else None

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("free_delivery Orders/User", f"{free_rate:.4f}" if free_rate is not None else "—", help=f"{free_o:,} orders / {free_u:,} assigned users")
        k2.metric("control Orders/User", f"{ctrl_rate:.4f}" if ctrl_rate is not None else "—", help=f"{ctrl_o:,} orders / {ctrl_u:,} assigned users")
        k3.metric("Observed Lift %", fmt_pct(lift, 2), help="Global W1–W8 randomized lift = +14.85% (95% bootstrap CI [+10.07%, +19.72%])")
        k4.metric("Night Var CM Impact (Global)", "₹−12.48 / user", help="95% Welch CI [₹−14.16, ₹−10.80], p < 0.0001")

        wk = data["weekly"].copy()
        left, right = st.columns([1.25, 1.0])
        with left:
            st.subheader("Weekly Treatment Effect & Novelty Decay (W1–W8)")
            wf = go.Figure()
            wf.add_trace(
                go.Scatter(
                    x=wk["launch_week"],
                    y=wk["abs_diff"],
                    error_y=dict(
                        type="data",
                        symmetric=False,
                        array=wk["diff_ci_high"] - wk["abs_diff"],
                        arrayminus=wk["abs_diff"] - wk["diff_ci_low"],
                        color=AMBER,
                        thickness=2,
                    ),
                    mode="lines+markers",
                    name="Effect (treat − control)",
                    line=dict(color=NAVY, width=2.5),
                    marker=dict(size=8),
                    hovertemplate="Week %{x}<br>Diff: %{y:+.5f} orders/user<br>Lift: %{customdata:+.2f}%<extra></extra>",
                    customdata=wk["rel_lift_pct"],
                )
            )
            wf.add_hline(y=0, line_dash="dash", line_color=RED, line_width=1.3)
            wf.update_layout(
                height=360,
                xaxis_title="Post-Launch Week (1 = Sep 28–Oct 4, 8 = Nov 16–22 IST)",
                yaxis_title="Absolute effect (orders/user, 95% CI)",
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
                margin=dict(l=20, r=20, t=20, b=20),
            )
            st.plotly_chart(wf, width="stretch")

        with right:
            st.subheader("Global Primary & Secondary Outcomes")
            od = data["outcomes"][["tier", "metric", "treat_est", "ctrl_est", "abs_diff", "rel_lift_pct", "p_value"]].copy()
            od["treat_est"] = od["treat_est"].round(4)
            od["ctrl_est"] = od["ctrl_est"].round(4)
            od["abs_diff"] = od["abs_diff"].round(4)
            od["rel_lift_pct"] = od["rel_lift_pct"].round(2)
            od["p_value"] = od["p_value"].apply(lambda p: "< 0.0001" if p < 0.0001 else f"{p:.4f}")
            st.dataframe(od, hide_index=True, width="stretch", height=360)

    # =====================================================================
    # PAGE 4: AUDIT & DEFINITIONS
    # =====================================================================
    else:
        st.subheader("Row Cleaning Reconciliation (Day 1 Sequential Waterfall)")
        seq = data["audit"][data["audit"]["audit_type"] == "sequential"][
            ["step_order", "issue", "rows_before", "affected_count", "rows_removed", "rows_after", "fix_applied"]
        ]
        st.dataframe(seq, hide_index=True, width="stretch")

        st.subheader("Filter QA Matrix (Expected vs Observed)")
        st.dataframe(data["qa"], hide_index=True, width="stretch")

        st.subheader("Definitions & Query IDs")
        st.markdown(
            """
            - **Night window (`q03`–`q09`):** Orders placed `00:00` to `03:59:59 IST` (`[00:00, 04:00)` IST).
            - **Post-launch (`q02`–`q09`, `q12`):** Orders placed `>= 2026-09-28 00:00:00 IST`.
            - **Revenue (`q06`–`q07`, literal `cost_sheet.json`):** `0.22 × (GMV − discount) + actual delivery_fee`.
            - **Variable cost:** Rider cost by IST hour (`₹58` night, `₹42` shoulder, `₹34` day) + `₹7` packaging/order.
            - **Fixed night store cost:** `₹2,300` × `16` night-enabled stores × `56` dates = **`₹2,060,800`** (896 store-nights; `0` empty). Never assigned to day orders; unallocated when filtering to a single experiment arm.
            - **Repeat rate (`q08`):** Distinct night customers with `≥2` deliveries ÷ distinct with `≥1`. Precomputed for supported slices (`All`, `city`, `launch_week`, `experiment_group`, `city × experiment_group`) — never summed!
            - **Duplicates (`q10`):** `3,702` canonical (`1,133` exact raw + `2,569` representation copies, `0` business conflicts).
            - **UTC rows (`q11`):** `102,224` raw `...Z` timestamps (`100%` `legacy_pos`).
            - **Privacy:** Zero `customer_id`s or raw order rows exist in `dashboard_data/` or this public app.
            """
        )


if __name__ == "__main__":
    main()
