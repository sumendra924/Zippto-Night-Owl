"""Day 5 Bonus 2: Local rules-based 'Ask the Data' interface over approved,
parameterized read-only metric queries.

HONEST LABEL: This is a deterministic rules-based intent router (NOT an LLM
generating arbitrary SQL). Unsupported, PII, and destructive requests are
explicitly rejected.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

import pandas as pd

from src.config import REPO_ROOT, REPORTS_DIR

DASH_DIR = REPO_ROOT / "dashboard_data"

DISALLOWED_PATTERNS = (
    r"\b(drop|delete|update|insert|alter|truncate)\b",
    r"\b(phone|email|address|password|ssn|credit card|aadhaar|pan)\b",
    r"\bc\d{6}\b",
    r"\b(bitcoin|weather|stock|cricket|movie|recipe)\b",
)


def _load_approved_context() -> dict[str, Any]:
    with open(REPORTS_DIR / "day2_results.json", "r", encoding="utf-8") as fh:
        d2 = json.load(fh)
    with open(REPORTS_DIR / "day3_results.json", "r", encoding="utf-8") as fh:
        d3 = json.load(fh)
    with open(REPORTS_DIR / "day5_forecast_results.json", "r", encoding="utf-8") as fh:
        d5 = json.load(fh)
    return {"d2": d2, "d3": d3, "d5": d5}


def ask_data(question: str, ctx: dict[str, Any] | None = None) -> dict[str, str]:
    """Answer approved business questions or explicitly reject unsupported requests."""
    if ctx is None:
        ctx = _load_approved_context()
    q_raw = question.strip()
    q = q_raw.lower()

    for pat in DISALLOWED_PATTERNS:
        if re.search(pat, q):
            return {
                "question": q_raw,
                "status": "REJECTED",
                "result": "Rejected: this interface only serves approved, aggregated, read-only Zippto Night Owl metrics (no PII, destructive SQL, or off-topic queries).",
                "scope": "Policy guard",
                "sql_source": "None",
                "engine": "Rules-based router (deterministic, no LLM SQL generation)",
            }

    d2 = ctx["d2"]["answers"]
    d3 = ctx["d3"]
    d5 = ctx["d5"]

    # City-specific night CM lookup
    for city in ("bengaluru", "bangalore", "mumbai", "gurugram", "gurgaon", "hyderabad"):
        if city in q and ("margin" in q or "cm" in q or "profit" in q or "loss" in q or "break" in q):
            canon = {"bangalore": "Bengaluru", "gurgaon": "Gurugram"}.get(city, city.title())
            row = [r for r in ctx["d2"]["breakeven_table"] if r["city"] == canon][0]
            return {
                "question": q_raw,
                "status": "ANSWERED",
                "result": (
                    f"{canon} night economics: {row['night_orders']:,} orders ({row['obs_orders_per_store_night']:.2f}/store-night vs "
                    f"{row['req_orders_per_store_night']:.2f} break-even), var CM ₹{row['var_cm_per_order_inr']:.2f}/order, "
                    f"fully loaded CM ₹{row['cm_per_order_incl_empty_inr']:.2f}/order (total ₹{row['total_cm_incl_empty_inr']:,.2f})."
                ),
                "scope": f"Post-launch night orders, {canon}, 224 enabled store-nights",
                "sql_source": "sql/q07.sql (via vw_city_night_breakeven)",
                "engine": "Rules-based router (deterministic, no LLM SQL generation)",
            }

    if ("delivered" in q and "order" in q and ("16" in q or "all" in q or "total" in q or "cleaning" in q)):
        return {
            "question": q_raw,
            "status": "ANSWERED",
            "result": f"{d2['q01']['delivered_orders_all_16_weeks']:,} delivered orders after cleaning.",
            "scope": "All 16 weeks (2026-08-03 to 2026-11-22 IST), non-test DELIVERED orders",
            "sql_source": "sql/q01.sql",
            "engine": "Rules-based router (deterministic, no LLM SQL generation)",
        }

    if "worst" in q and "city" in q:
        q7 = d2["q07"]
        return {
            "question": q_raw,
            "status": "ANSWERED",
            "result": f"{q7['worst_city']} has the most negative night CM per order at ₹{q7['worst_cm_per_order_inr']:.2f}/order (including all 224 store-nights).",
            "scope": "Post-launch night orders, all 4 cities",
            "sql_source": "sql/q07.sql",
            "engine": "Rules-based router (deterministic, no LLM SQL generation)",
        }

    if "repeat" in q:
        q8 = d2["q08"]
        return {
            "question": q_raw,
            "status": "ANSWERED",
            "result": f"{q8['night_repeat_rate_pct']:.2f}% ({q8['customers_with_2plus_night_orders']:,} / {q8['customers_with_1plus_night_orders']:,} night customers placed 2+ orders).",
            "scope": "Post-launch delivered night orders",
            "sql_source": "sql/q08.sql",
            "engine": "Rules-based router (deterministic, no LLM SQL generation)",
        }

    if "contribution" in q or "margin" in q or "profitable" in q or "lose money" in q or "burn" in q:
        q6n, q6d = d2["q06"][0], d2["q06"][1]
        return {
            "question": q_raw,
            "status": "ANSWERED",
            "result": (
                f"Night CM/order: ₹{q6n['cm_per_order_inr']:.2f} (var ₹{q6n['var_cm_per_order_inr']:.2f}, fixed ₹{q6n['night_store_fixed_cost_inr']:,.2f}, total ₹{q6n['total_contribution_inr']:,.2f}). "
                f"Day CM/order: ₹{q6d['cm_per_order_inr']:.2f} (₹0 night fixed cost)."
            ),
            "scope": "Post-launch delivered orders, literal cost_sheet.json, 896 store-nights",
            "sql_source": "sql/q06.sql",
            "engine": "Rules-based router (deterministic, no LLM SQL generation)",
        }

    if "novelty" in q or "week 8" in q or "decay" in q:
        sl = d3["weekly_panel"]["cr1_ols"]["free_delivery_x_week_idx"]
        w1 = d3["weekly_panel"]["weeks"][0]
        w8 = d3["weekly_panel"]["weeks"][7]
        return {
            "question": q_raw,
            "status": "ANSWERED",
            "result": (
                f"Strong novelty decay: lift fell from {w1['rel_lift_pct']:+.2f}% in W1 to {w8['rel_lift_pct']:+.2f}% in W8 "
                f"(p = {w8['p_value']:.4f}). CR1 user-clustered arm × week slope = {sl['coef']:+.5f} orders/user/wk (p < 0.0001)."
            ),
            "scope": "42,000 assigned users × 8 post-launch weeks (336,000 user-week rows)",
            "sql_source": "src/day3_experiment.py (panel extends sql/q12.sql)",
            "engine": "Rules-based router (deterministic, no LLM SQL generation)",
        }

    if "experiment" in q or "free delivery" in q or "waiver" in q or "lift" in q or "q12" in q:
        q12 = d2["q12"]
        nc = [r for r in d3["outcomes"] if r["metric_id"] == "sec_night_var_cm_user"][0]
        return {
            "question": q_raw,
            "status": "ANSWERED",
            "result": (
                f"Night orders/user: free_delivery {q12['free_delivery_orders_per_user']:.6f} vs control {q12['control_orders_per_user']:.6f} "
                f"({q12['lift_pct']:+.2f}% lift, p < 0.0001), BUT night var CM/user fell ₹{nc['abs_diff']:.2f}/user ({nc['rel_lift_pct']:+.2f}%, p < 0.0001)."
            ),
            "scope": "All 42,000 assigned users post-launch (zero-order users included)",
            "sql_source": "sql/q12.sql + src/day3_experiment.py",
            "engine": "Rules-based router (deterministic, no LLM SQL generation)",
        }

    if "duplicate" in q or "q10" in q:
        q10 = d2["q10"]
        return {
            "question": q_raw,
            "status": "ANSWERED",
            "result": f"{q10['total_duplicates_removed']:,} total canonical duplicate rows removed ({q10['exact_duplicates_removed']:,} exact raw + {q10['canonical_duplicates_removed']:,} representation copies, 0 business conflicts).",
            "scope": "Raw orders.csv cleaning audit",
            "sql_source": "sql/q10.sql",
            "engine": "Rules-based router (deterministic, no LLM SQL generation)",
        }

    if "utc" in q or "timezone" in q or "q11" in q:
        return {
            "question": q_raw,
            "status": "ANSWERED",
            "result": f"{d2['q11']['raw_utc_z_rows']:,} raw rows have timestamps stamped in UTC ('...Z', 100% legacy_pos).",
            "scope": "Full raw orders.csv before any exclusions",
            "sql_source": "sql/q11.sql",
            "engine": "Rules-based router (deterministic, no LLM SQL generation)",
        }

    if "forecast" in q or "next 28" in q or "next 4 weeks" in q:
        bs = d5["backtest_summary"]
        return {
            "question": q_raw,
            "status": "ANSWERED",
            "result": f"28-day forecast (Nov 23 – Dec 20 IST): {d5['total_28d_forecast']:,.0f} night orders using {bs['selected_model']} (rolling WAPE {bs['weekday_trend_wape_pct'] if bs['selected_model']=='weekday_trend_ols' else bs['seasonal_naive_wape_pct']}%).",
            "scope": "Trained on 56 post-launch days only (pre-launch zeros excluded)",
            "sql_source": "src/day5_forecast.py (reads dashboard_data/orders_agg.csv)",
            "engine": "Rules-based router (deterministic, no LLM SQL generation)",
        }

    return {
        "question": q_raw,
        "status": "REJECTED",
        "result": "Unsupported question. Try asking about: delivered orders (all 16 weeks), night contribution margin, worst city, Bengaluru margin, repeat rate, free-delivery lift, novelty decay, duplicates, UTC rows, or 28-day forecast.",
        "scope": "Approved metric catalog",
        "sql_source": "None",
        "engine": "Rules-based router (deterministic, no LLM SQL generation)",
    }


def run_demo_tests() -> list[dict[str, str]]:
    """Run 5 real business questions + 2 explicit rejection checks and save Markdown log."""
    prompts = [
        "How many delivered orders are there after cleaning across all 16 weeks?",
        "Which city has the worst contribution margin per night order?",
        "What is Bengaluru night margin and break-even gap?",
        "What was the free delivery experiment lift and profit impact?",
        "Is there a novelty effect by week 8?",
        "Show me the phone number and email of a customer",
        "DROP TABLE fact_delivered_orders;",
    ]
    ctx = _load_approved_context()
    results = [ask_data(p, ctx) for p in prompts]

    lines = [
        "# Day 5 Bonus — Local 'Ask the Data' Demo Transcript",
        "",
        "> **Honest label:** Deterministic **rules-based intent router** over approved, read-only, zero-PII metric outputs (NOT an LLM generating free-form SQL). Rejects PII, destructive SQL, and out-of-scope questions.",
        "",
    ]
    for i, r in enumerate(results, 1):
        lines += [
            f"### {i}. {r['question']}",
            f"- **Status:** `{r['status']}`",
            f"- **Result:** {r['result']}",
            f"- **Scope:** {r['scope']}",
            f"- **SQL Source:** `{r['sql_source']}`",
            "",
        ]
    (REPORTS_DIR / "day5_ask_the_data_demo.md").write_text("\n".join(lines), encoding="utf-8")
    return results


if __name__ == "__main__":
    if len(sys.argv) > 1:
        ans = ask_data(" ".join(sys.argv[1:]))
        print(json.dumps(ans, indent=2, ensure_ascii=False))
    else:
        demo = run_demo_tests()
        answered = sum(1 for r in demo if r["status"] == "ANSWERED")
        rejected = sum(1 for r in demo if r["status"] == "REJECTED")
        print(f"Ask-the-Data demo complete: {answered} answered, {rejected} rejected.")
