"""Day 5: Build polished, public-ready PDF report (Page 1 = exact 1-page CFO memo)
from reproducible JSON/CSV/SQL artifacts via headless Edge/Chrome print-to-pdf.
Ensures native ₹ rendering, crisp CSS page breaks, embedded high-DPI charts,
and wrapped SQL code blocks.
"""

from __future__ import annotations

import base64
import html
import json
import subprocess
from pathlib import Path
from typing import Any

import pandas as pd

from src.config import REPO_ROOT, REPORTS_DIR

SQL_DIR = REPO_ROOT / "sql"
FIG_DIR = REPORTS_DIR / "figures"
PDF_OUT = REPORTS_DIR / "Zippto_Night_Owl_Report.pdf"
HTML_OUT = REPO_ROOT / "data" / "report_build.html"

LIVE_REPO_URL = "https://github.com/sumendra924/Zippto-Night-Owl"
LIVE_DASH_URL = "https://zippto-night-owl-jbgpjwggrtymj27dcejdy8.streamlit.app/"


def _img_b64(filename: str) -> str:
    p = FIG_DIR / filename
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _find_browser() -> str:
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ]
    for c in candidates:
        if Path(c).is_file():
            return c
    raise FileNotFoundError("Neither Microsoft Edge nor Google Chrome found for headless PDF export.")


def _fmt_p(p: float) -> str:
    return "< 0.0001" if p < 0.0001 else f"{p:.4f}"


def _build_html() -> str:
    d1 = json.loads((REPORTS_DIR / "data_profile.json").read_text(encoding="utf-8"))
    d2 = json.loads((REPORTS_DIR / "day2_results.json").read_text(encoding="utf-8"))
    d3 = json.loads((REPORTS_DIR / "day3_results.json").read_text(encoding="utf-8"))
    d5 = json.loads((REPORTS_DIR / "day5_forecast_results.json").read_text(encoding="utf-8"))
    audit_df = pd.read_csv(REPORTS_DIR / "cleaning_audit.csv")
    qa_df = pd.read_csv(REPORTS_DIR / "tables" / "dashboard_qa_matrix.csv")

    q6n, q6d = d2["answers"]["q06"][0], d2["answers"]["q06"][1]
    q12 = d2["answers"]["q12"]
    lv = d2["ledger_verification"]
    be = {r["city"]: r for r in d2["breakeven_table"]}
    out_map = {r["metric_id"]: r for r in d3["outcomes"]}
    ig = d3["integrity"]
    ols_slope = d3["weekly_panel"]["cr1_ols"]["free_delivery_x_week_idx"]
    w1, w8 = d3["weekly_panel"]["weeks"][0], d3["weekly_panel"]["weeks"][7]
    bs = d5["backtest_summary"]

    # Build tables
    seq_rows_html = ""
    for _, r in audit_df[audit_df["audit_type"] == "sequential"].iterrows():
        seq_rows_html += (
            f"<tr><td>{int(r['step_order'])}</td><td>{html.escape(str(r['issue']))}</td>"
            f"<td class='num'>{int(r['rows_before']):,}</td><td class='num'>{int(r['rows_removed']):,}</td>"
            f"<td class='num'>{int(r['rows_after']):,}</td><td>{html.escape(str(r['fix_applied']))}</td></tr>"
        )

    city_dec_html = ""
    decisions_map = {
        "Bengaluru": ("KEEP (optimize)", "tag-keep"),
        "Mumbai": ("KEEP (test threshold)", "tag-amber"),
        "Gurugram": ("RESTRUCTURE / PAUSE", "tag-stop"),
        "Hyderabad": ("RESTRUCTURE / PAUSE", "tag-stop"),
    }
    for city in ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]:
        r = be[city]
        dec, cls = decisions_map[city]
        city_dec_html += (
            f"<tr><td><b>{city}</b></td><td class='num'>{r['night_orders']:,}</td>"
            f"<td class='num'>{r['obs_orders_per_store_night']:.2f}</td>"
            f"<td class='num'>{r['req_orders_per_store_night']:.2f}</td>"
            f"<td class='num'>{r['gap_orders_per_store_night']:+.2f}</td>"
            f"<td class='num'>₹{r['var_cm_per_order_inr']:.2f}</td>"
            f"<td class='num'>₹{r['cm_per_order_incl_empty_inr']:.2f}</td>"
            f"<td class='num'>₹{r['total_cm_incl_empty_inr']:,.0f}</td>"
            f"<td><span class='tag {cls}'>{dec}</span></td></tr>"
        )

    outcomes_html = ""
    for r in d3["outcomes"]:
        lift_s = f"{r['rel_lift_pct']:+.2f}%" if pd.notna(r["rel_lift_pct"]) else "—"
        bh_s = _fmt_p(r["p_adj_bh_secondary"]) if pd.notna(r["p_adj_bh_secondary"]) else "— (primary)"
        outcomes_html += (
            f"<tr><td>{html.escape(r['tier'])}</td><td>{html.escape(r['metric'])}</td>"
            f"<td class='num'>{r['treat_est']:.4f}</td><td class='num'>{r['ctrl_est']:.4f}</td>"
            f"<td class='num'>{r['abs_diff']:+.4f}</td><td class='num'>{lift_s}</td>"
            f"<td class='num'>{_fmt_p(r['p_value'])}</td><td class='num'>{bh_s}</td></tr>"
        )

    wk_fc_html = ""
    for r in d5["weekly_totals"]:
        wk_fc_html += (
            f"<tr><td><b>{r['forecast_week']}</b></td><td>{r['date_range']}</td>"
            f"<td class='num'>{r['seasonal_naive_total']:,.0f}</td>"
            f"<td class='num'>{r['weekday_trend_total']:,.0f}</td>"
            f"<td class='num'><b>{r['selected_total']:,.0f}</b></td>"
            f"<td class='num'>[{r['approx_ci95_low']:,.0f}, {r['approx_ci95_high']:,.0f}]</td></tr>"
        )

    qa_html = ""
    for _, r in qa_df.iterrows():
        qa_html += (
            f"<tr><td>{html.escape(str(r['slice']))}</td><td class='num'>{int(r['expected_orders']):,}</td>"
            f"<td class='num'>{int(r['observed_orders']):,}</td>"
            f"<td class='num'>₹{float(r['observed_fixed_cost_inr']):,.0f}</td>"
            f"<td><span class='tag tag-keep'>{r['status']}</span></td></tr>"
        )

    # Appendix: Q1-Q12 verbatim summaries + SQL
    q_summaries = {
        "q01": f"{d2['answers']['q01']['delivered_orders_all_16_weeks']:,} delivered orders (all 16 weeks)",
        "q02": " | ".join(f"#{r['city_rank']} {r['city']}: ₹{r['net_gmv_inr']:,.2f}" for r in d2["answers"]["q02"]),
        "q03": f"{d2['answers']['q03']['night_share_pct']:.4f}% ({d2['answers']['q03']['night_orders']:,} / {d2['answers']['q03']['total_post_launch_orders']:,})",
        "q04": " | ".join(f"{r['period'].title()}: ₹{r['gross_aov_inr']:,.2f}" for r in d2["answers"]["q04"]),
        "q05": " | ".join(f"{r['period'].title()}: {r['on_time_pct']:.4f}%" for r in d2["answers"]["q05"]),
        "q06": f"Night: ₹{q6n['cm_per_order_inr']:,.2f}/order (var ₹{q6n['var_cm_per_order_inr']:,.2f}, total ₹{q6n['total_contribution_inr']:,.2f}) | Day: ₹{q6d['cm_per_order_inr']:,.2f}/order",
        "q07": f"{d2['answers']['q07']['worst_city']} at ₹{d2['answers']['q07']['worst_cm_per_order_inr']:,.2f}/night order",
        "q08": f"{d2['answers']['q08']['night_repeat_rate_pct']:.4f}% ({d2['answers']['q08']['customers_with_2plus_night_orders']:,} / {d2['answers']['q08']['customers_with_1plus_night_orders']:,})",
        "q09": " | ".join(f"{r['period'].title()}: {r['refund_rate_pct']:.4f}%" for r in d2["answers"]["q09"]),
        "q10": f"{d2['answers']['q10']['total_duplicates_removed']:,} canonical ({d2['answers']['q10']['exact_duplicates_removed']:,} exact raw + {d2['answers']['q10']['canonical_duplicates_removed']:,} representation copies, 0 conflicts)",
        "q11": f"{d2['answers']['q11']['raw_utc_z_rows']:,} raw rows stamped in UTC ('...Z', 100% legacy_pos)",
        "q12": f"Free: {q12['free_delivery_orders_per_user']:.6f} vs Control: {q12['control_orders_per_user']:.6f} ({q12['lift_pct']:+.4f}% lift)",
    }
    q_titles = {
        "q01": "Delivered orders after cleaning (all 16 weeks)",
        "q02": "Net GMV by city since launch (ranked)",
        "q03": "Share of orders since launch that are night orders (%)",
        "q04": "Average order value (GMV) of night and day orders",
        "q05": "On-time % (delivered ≤ promised minutes)",
        "q06": "Contribution margin per order (incl. empty store-nights)",
        "q07": "City with most negative contribution margin per night order",
        "q08": "Night repeat rate (2+ / 1+ night customers)",
        "q09": "Refund rate (refunded GMV % of gross GMV)",
        "q10": "Duplicate order rows removed",
        "q11": "Raw rows with timestamps stamped in UTC",
        "q12": "Experiment night orders per assigned user & % lift",
    }
    appendix_html = ""
    for i in range(1, 13):
        qid = f"q{i:02d}"
        sql_txt = html.escape((SQL_DIR / f"{qid}.sql").read_text(encoding="utf-8").strip())
        appendix_html += (
            f"<div class='q-block'>"
            f"<div class='q-head'><b>{qid.upper()} — {html.escape(q_titles[qid])}</b>"
            f"<span class='q-ans'>{html.escape(q_summaries[qid])}</span></div>"
            f"<pre>{sql_txt}</pre></div>"
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Zippto Night Owl — Executive Decision Report</title>
<style>
  @page {{ size: A4 portrait; margin: 0; }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: "Segoe UI", "Noto Sans", Arial, sans-serif;
    color: #0F172A;
    font-size: 8.6pt;
    line-height: 1.32;
    margin: 0;
  }}
  h1, h2, h3 {{ color: #1B2A4A; margin: 0 0 5px 0; }}
  h1 {{ font-size: 17pt; letter-spacing: -0.3px; }}
  h2 {{ font-size: 11.4pt; border-bottom: 2px solid #D97706; padding-bottom: 2px; margin-top: 8px; page-break-after: avoid; }}
  h3 {{ font-size: 9.4pt; margin-top: 6px; color: #1B2A4A; page-break-after: avoid; }}
  p {{ margin: 3px 0 5px 0; }}
  ul {{ margin: 2px 0 5px 16px; padding: 0; }}
  li {{ margin-bottom: 2px; }}
  .page {{ page-break-after: always; padding: 11mm 12mm 10mm 12mm; }}
  .page:last-child {{ page-break-after: auto; }}
  .memo-header {{
    background: #1B2A4A; color: #FFFFFF; padding: 14px 16px; border-radius: 6px; margin-bottom: 10px;
    border-left: 6px solid #D97706;
  }}
  .memo-header h1 {{ color: #FFFFFF; font-size: 17pt; margin-bottom: 2px; }}
  .memo-meta {{ font-size: 8.6pt; color: #CBD5E1; margin-top: 4px; }}
  .decision-grid {{ display: table; width: 100%; border-spacing: 8px 0; margin: 8px -8px; }}
  .decision-card {{
    display: table-cell; width: 50%; background: #F8FAFC; border: 1px solid #CBD5E1;
    border-top: 4px solid #D97706; border-radius: 5px; padding: 9px 11px; vertical-align: top;
  }}
  .decision-card.stop {{ border-top-color: #B91C1C; }}
  .kpi-strip {{ display: table; width: 100%; border-spacing: 6px 0; margin: 8px -6px; }}
  .kpi {{
    display: table-cell; background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 5px;
    padding: 7px 8px; text-align: center;
  }}
  .kpi .lbl {{ font-size: 7.3pt; color: #64748B; text-transform: uppercase; letter-spacing: 0.4px; }}
  .kpi .val {{ font-size: 12.5pt; font-weight: 700; color: #1B2A4A; margin-top: 2px; }}
  .kpi .val.neg {{ color: #B91C1C; }}
  .kpi .val.pos {{ color: #15803D; }}
  .finding-box {{
    background: #FFFBEB; border-left: 4px solid #D97706; padding: 7px 10px; border-radius: 3px; margin: 6px 0;
  }}
  table {{ width: 100%; border-collapse: collapse; margin: 4px 0 6px 0; font-size: 7.4pt; }}
  th {{ background: #1B2A4A; color: #FFFFFF; text-align: left; padding: 3px 5px; font-weight: 600; }}
  td {{ border-bottom: 1px solid #E2E8F0; padding: 2.8px 5px; vertical-align: top; }}
  tr:nth-child(even) td {{ background: #F8FAFC; }}
  .num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
  .tag {{ display: inline-block; padding: 1px 6px; border-radius: 10px; font-size: 7.0pt; font-weight: 700; }}
  .tag-keep {{ background: #DCFCE7; color: #166534; }}
  .tag-amber {{ background: #FEF3C7; color: #92400E; }}
  .tag-stop {{ background: #FEE2E2; color: #991B1B; }}
  img.chart {{ max-width: 100%; max-height: 235px; width: auto; height: auto; display: block; border: 1px solid #E2E8F0; border-radius: 4px; margin: 4px auto 6px auto; }}
  img.chart-lg {{ max-width: 100%; max-height: 270px; width: auto; height: auto; display: block; border: 1px solid #E2E8F0; border-radius: 4px; margin: 4px auto 6px auto; }}
  .small-note {{ font-size: 7.8pt; color: #475569; }}
  .footer-bar {{
    margin-top: 10px; padding-top: 6px; border-top: 1px solid #CBD5E1; font-size: 7.5pt; color: #64748B;
  }}
  .q-block {{ page-break-inside: avoid; margin-bottom: 5px; border: 1px solid #E2E8F0; border-radius: 4px; padding: 4px 7px; }}
  .q-head {{ font-size: 7.8pt; margin-bottom: 2px; }}
  .q-ans {{ display: block; color: #1B2A4A; font-weight: 600; margin-top: 1px; }}
  pre {{
    background: #F1F5F9; border-radius: 3px; padding: 4px 6px; font-size: 6.4pt;
    font-family: Consolas, "Courier New", monospace;
    white-space: pre-wrap; word-break: break-word; margin: 2px 0 0 0; line-height: 1.24;
  }}
  .two-col {{ display: table; width: 100%; border-spacing: 8px 0; margin: 0 -8px; }}
  .col {{ display: table-cell; width: 50%; vertical-align: top; }}
</style>
</head>
<body>

<!-- ==================== PAGE 1: ONE-PAGE CFO MEMO ==================== -->
<div class="page">
  <div class="memo-header">
    <h1>MEMORANDUM — Zippto Night Owl Decision</h1>
    <div class="memo-meta">
      <b>To:</b> Chief Financial Officer &amp; VP Growth &nbsp;|&nbsp;
      <b>From:</b> Data Analytics (Sumendra Gupta) &nbsp;|&nbsp;
      <b>Date:</b> 26 December 2026 &nbsp;|&nbsp;
      <b>Data:</b> 316,981 delivered orders (16 weeks; 8 weeks post-launch)
    </div>
  </div>

  <p><b>Executive Verdict:</b> Late-night delivery (00:00–04:00 IST) generates positive variable margin on every order (<b>₹48.71</b>), but fixed overnight store costs (<b>₹70.23/order</b>) make the current 4-city footprint unprofitable overall (<b>−₹631,513</b> over 8 weeks). Separately, Growth's blanket <b>free night delivery waiver</b> destroys contribution per user and exhibits complete novelty decay by Week 8. <b>Do not treat nights and the fee waiver as one decision.</b></p>

  <div class="decision-grid">
    <div class="decision-card">
      <h3>Decision 1: Night Operations (00:00–04:00 IST)</h3>
      <p><span class="tag tag-amber">SELECTIVE KEEP / RESTRUCTURE</span></p>
      <ul>
        <li><b>Keep Bengaluru &amp; Mumbai:</b> Near break-even (Bengaluru: <b>−₹1.77/order</b>; Mumbai: <b>−₹9.41/order</b>).</li>
        <li><b>Restructure or pause Gurugram &amp; Hyderabad:</b> ~23 orders/store-night vs ~47 needed, driving <b>83.8%</b> of total night loss (<b>₹529,276</b> of <b>₹631,513</b>).</li>
      </ul>
    </div>
    <div class="decision-card stop">
      <h3>Decision 2: Blanket Free Night Delivery</h3>
      <p><span class="tag tag-stop">STOP IMMEDIATELY</span></p>
      <ul>
        <li>Restore the <b>₹25</b> night delivery fee for all users.</li>
        <li>The waiver reduces night variable contribution by <b>₹12.48/assigned user (−30.96%, p &lt; 0.0001)</b> — equivalent to <b>−₹524,050</b> across 42,000 users if rolled out blanket.</li>
      </ul>
    </div>
  </div>

  <div class="kpi-strip">
    <div class="kpi"><div class="lbl">Night Orders (W1–W8)</div><div class="val">29,343</div></div>
    <div class="kpi"><div class="lbl">Night CM / Order</div><div class="val neg">−₹21.52</div></div>
    <div class="kpi"><div class="lbl">Night Total Loss (8 wk)</div><div class="val neg">−₹6.32 L</div></div>
    <div class="kpi"><div class="lbl">Waiver Order Lift</div><div class="val pos">+14.85%</div></div>
    <div class="kpi"><div class="lbl">Waiver Var CM / User</div><div class="val neg">−₹12.48</div></div>
    <div class="kpi"><div class="lbl">W8 Waiver Lift</div><div class="val">−0.03%</div></div>
  </div>

  <h2>Three Quantified Evidence Points</h2>
  <div class="finding-box"><b>1. Fixed store-night costs — not variable order economics — drive the night loss:</b> Night orders earn <b>₹113.71</b> net revenue less <b>₹58.00</b> rider and <b>₹7.00</b> packaging = <b>+₹48.71</b> variable CM/order (vs <b>₹97.17</b> daytime). Charging the full 896 enabled store-night ledger (16 stores × 56 nights × ₹2,300 = <b>₹2,060,800</b>; 0 empty nights) yields <b>−₹21.52/order</b>. Under the net-GMV revenue sensitivity, loss widens slightly to <b>−₹24.36/order</b>.</div>
  <div class="finding-box"><b>2. Profitability diverges sharply by city — volume gap explains 84% of losses:</b> Bengaluru hits <b>44.96</b> orders/store-night vs <b>46.57</b> break-even (gap <b>−1.61</b>; total <b>−₹17,816</b>), and Mumbai hits <b>40.06</b> vs <b>47.91</b> (gap <b>−7.85</b>; total <b>−₹84,422</b>). Gurugram (<b>23.39</b> vs <b>48.23</b>) and Hyderabad (<b>22.59</b> vs <b>46.32</b>, worst at <b>−₹52.14/order</b>) operate at ~50% of break-even density.</div>
  <div class="finding-box"><b>3. The free-delivery lift fails both profit and persistence tests:</b> In a clean 50:50 RCT (SRM p = 0.34, max |SMD| = 0.026, 100% fee compliance), free delivery lifted night orders/user from <b>0.6501</b> to <b>0.7467 (+14.85%, p &lt; 0.0001)</b>, but reduced <b>total (night + day) variable CM by −₹7.47/user (p = 0.0204)</b>. Weekly lift decayed linearly (CR1 slope <b>−0.00337/wk, p &lt; 0.0001</b>) from <b>+36.57% in W1</b> to <b>−0.03% in W8 (p = 0.994)</b>.</div>

  <h2>Key Risks, Next Test &amp; Accountability</h2>
  <div class="two-col">
    <div class="col">
      <h3>Key Risks</h3>
      <ul>
        <li><b>LTV / habit upside:</b> Observation stops at W8; a fee-reinstatement holdout is needed to prove whether habits survive without subsidy.</li>
        <li><b>Step-fixed cost trap:</b> Closing only 03:00–04:00 IST saves variable rider/packaging costs, <i>not</i> the ₹2,300 store-night commitment.</li>
        <li><b>No no-night holdout:</b> RCT isolates the <i>fee waiver</i>, not the causal impact of launching night delivery itself.</li>
      </ul>
    </div>
    <div class="col">
      <h3>Next Test, Owner &amp; Stop/Scale Threshold</h3>
      <ul>
        <li><b>Next test (4 weeks):</b> Restore ₹25 base fee in all cities; test <b>free delivery only above ₹650 GMV</b> in Bengaluru &amp; Mumbai (and keep ₹25 control) to preserve volume without margin erosion.</li>
        <li><b>Owners:</b> VP Growth (pricing test) &amp; Head of Finance/Ops (store-night schedule).</li>
        <li><b>Measurable threshold:</b> <b>SCALE</b> a store if 4-week rolling orders/night <b>≥ 47</b> <i>and</i> incremental var CM/user <b>≥ ₹0</b>. <b>PAUSE</b> overnight operations for any store below <b>35 orders/night</b> after 4 weeks.</li>
      </ul>
    </div>
  </div>

  <div class="footer-bar">
    <b>Public Links:</b> Repo: {LIVE_REPO_URL} &nbsp;|&nbsp; Live Dashboard (Incognito-verified): {LIVE_DASH_URL} &nbsp;|&nbsp; Zero PII / aggregated reporting model.
  </div>
</div>

<!-- ==================== PAGE 2: CITY TABLE & DATA AUDIT ==================== -->
<div class="page">
  <h2>1. City Decision Matrix (Post-Launch Night Operations, 224 Store-Nights / City)</h2>
  <table>
    <thead>
      <tr>
        <th>City</th><th class="num">Night Orders</th><th class="num">Obs / Night</th>
        <th class="num">Req / Night</th><th class="num">Gap</th>
        <th class="num">Var CM/Ord</th><th class="num">CM/Ord (Loaded)</th>
        <th class="num">Total CM (8 wk)</th><th>Action</th>
      </tr>
    </thead>
    <tbody>{city_dec_html}</tbody>
  </table>
  <p class="small-note">Fixed cost rate: ₹2,300 per enabled store-night (16 stores × 56 dates = 896 store-nights = <b>₹2,060,800</b>; <b>0</b> empty nights). Night store fixed costs are never charged to daytime orders.</p>

  <h2>2. Data Quality &amp; Cleaning Audit (Every Raw Row Accounted For)</h2>
  <p>Raw <code>orders.csv</code> contained <b>340,249</b> rows, <b>102,224</b> UTC <code>Z</code> timestamps (100% <code>legacy_pos</code>), <b>917</b> test flags, <b>10,128</b> raw refund rows, and <b>1,133</b> exact raw duplicates (all 5 regression checks PASS).</p>
  <div class="finding-box">
    <b>Critical Data-Quality Discovery — 1,133 Exact vs 3,702 Canonical Duplicates:</b> Naive <code>df.drop_duplicates()</code> removes only 1,133 rows, leaving <b>2,569 representation duplicates</b> whose raw city spelling, UTC/IST string format, or <code>source_system</code> differed — with <b>0 conflicts</b> across all 13 business fields after normalization. Keeping those copies would double-count <b>2,413 delivered orders</b> and <b>81 refunds</b>, creating <b>51 impossible over-refunds</b>. Deterministic dedup keeps <code>app</code> (native IST) first.
  </div>
  <table>
    <thead>
      <tr><th>Step</th><th>Issue</th><th class="num">Before</th><th class="num">Removed</th><th class="num">After</th><th>Fix Applied</th></tr>
    </thead>
    <tbody>{seq_rows_html}</tbody>
  </table>

  <h3>Timezone &amp; Refund Linkage Impact</h3>
  <ul>
    <li><b>UTC → IST conversion (<code>Asia/Kolkata</code>):</b> Ignoring <code>Z</code> flips <b>10,423</b> calendar dates, <b>17,710</b> night flags, and <b>201</b> launch-eligibility flags on raw rows. Worked example: <code>O0165462</code> (<code>Bangalore → Bengaluru</code>, <code>2026-09-27T21:24:16Z</code> → <b><code>2026-09-28T02:54:16+05:30</code></b>) flips from pre-launch day to post-launch night.</li>
    <li><b>Refund linkage:</b> All 10,005 deduplicated refunds carry a <b>+360 min (+6 h)</b> timestamp lag. Using the refund's own timestamp would flip <b>4,303</b> night flags and <b>3,845</b> dates (e.g., <code>O0165463-R</code> stamped 07:05 IST for parent placed 01:05 IST). GMV &amp; refund drift on 1:1 join = <b>₹0.000000</b>.</li>
  </ul>

  <h2>3. Dashboard Filter QA Matrix (Default + 6 Slices incl. Zero-Order Case)</h2>
  <table>
    <thead><tr><th>Slice</th><th class="num">Expected Ord</th><th class="num">Observed Ord</th><th class="num">Fixed Cost</th><th>Status</th></tr></thead>
    <tbody>{qa_html}</tbody>
  </table>
</div>

<!-- ==================== PAGE 3: UNIT ECONOMICS & BREAK-EVEN ==================== -->
<div class="page">
  <h2>4. Unit Economics &amp; Contribution Waterfall</h2>
  <p>Literal <code>cost_sheet.json</code> formula: <b>Net Revenue = 0.22 × (GMV − discount) + actual delivery_fee</b>. Subtract IST-hour rider cost (₹58 night, ₹42 shoulder, ₹34 day) and ₹7 packaging/order. Net-GMV sensitivity (replacing GMV with <code>gmv − refund_amount</code>) shifts night fully loaded CM/order from <b>−₹21.52</b> to <b>−₹24.36</b> (total −₹714,893; 275 orders had <code>net_gmv &lt; discount</code>, floor-at-0 diff ₹1,864).</p>
  <img class="chart" src="{_img_b64('day2_contribution_waterfall.png')}" alt="Contribution Waterfall">

  <div class="two-col">
    <div class="col">
      <h3>Break-Even Gap by City</h3>
      <img class="chart" src="{_img_b64('day2_breakeven_gap.png')}" alt="Break-even Gap">
    </div>
    <div class="col">
      <h3>Key Unit-Economic Levers</h3>
      <ul>
        <li>Overall night gap: <b>₹21.52/order</b> (var CM ₹48.71 vs fixed ₹70.23).</li>
        <li>Equivalent volume lift: <b>32.75 → 47.22</b> orders/store-night across all 16 stores.</li>
        <li>Equivalent basket lift (at 22% margin): <b>+₹97.83</b> GMV/order.</li>
        <li><b>Why closing 03:00–04:00 saves no fixed cost:</b> ₹2,300/store-night is step-fixed for keeping the store staffed overnight; cutting 1 hour saves only variable rider/packaging costs unless shifts are restructured.</li>
      </ul>
    </div>
  </div>

  <h3>Variable Contribution (₹/Order) by City × IST Hour (Post-Launch)</h3>
  <img class="chart" src="{_img_b64('day2_city_hour_heatmap.png')}" alt="City x Hour Heatmap">
</div>

<!-- ==================== PAGE 4: EXPERIMENT READOUT ==================== -->
<div class="page">
  <h2>5. Free-Delivery Experiment Readout (42,000 Assigned Users)</h2>
  <ul>
    <li><b>Integrity &amp; Balance:</b> <code>21,098</code> <code>free_delivery</code> vs <code>20,902</code> <code>control</code> (all assigned <code>2026-09-28</code>, 0 missing joins, 0 post-launch signups). <b>50:50 SRM χ² = {ig['srm_chi2']} (p = {ig['srm_p_chi2']})</b>; city balance p = {ig['city_balance_p']}; max <b>|SMD| = {ig['max_abs_smd']}</b> (&lt; 0.05).</li>
    <li><b>Fee compliance (ITT — no noncompliers dropped):</b> Night <code>free_delivery</code> = ₹0.00 (15,754 orders), <code>control</code> = ₹25.00 (13,589 orders); Day = ₹15.00 in both arms.</li>
    <li><b>Shared fixed cost caveat:</b> ₹2,060,800 store-night cost is shared by both arms, so <b>incremental</b> waiver economics use <b>variable contribution per assigned user</b> (not allocated fixed costs).</li>
  </ul>

  <table>
    <thead>
      <tr><th>Tier</th><th>Metric</th><th class="num">Treat</th><th class="num">Control</th><th class="num">Diff</th><th class="num">Lift %</th><th class="num">p-val</th><th class="num">p_BH</th></tr>
    </thead>
    <tbody>{outcomes_html}</tbody>
  </table>
  <p class="small-note">Inference: Welch t-test for user means, two-proportion z-test for conversion, user-clustered delta method + 4,000-draw stratified user bootstrap (seed 42) for AOV &amp; relative lift CIs. Secondary tests include Benjamini-Hochberg FDR adjustment (<code>p_BH</code>).</p>

  <img class="chart" src="{_img_b64('day3_outcome_forest_plot.png')}" alt="Free Delivery Paradox">
  <h3>Weekly Novelty Effect (42,000 × 8 = 336,000 User-Week Panel)</h3>
  <p>Lift decayed from <b>{w1['rel_lift_pct']:+.2f}% in W1</b> to <b>{w8['rel_lift_pct']:+.2f}% in W8 (p = {w8['p_value']:.4f})</b>. CR1 user-clustered OLS interaction (<code>free_delivery × week</code>): <b>{ols_slope['coef']:+.5f} orders/user/wk (p &lt; 0.0001)</b>. Do not claim persistence beyond Week 8.</p>
  <img class="chart-lg" src="{_img_b64('day3_weekly_treatment_effects.png')}" alt="Weekly Treatment Effects">
</div>

<!-- ==================== PAGE 5: BONUSES & LIMITATIONS ==================== -->
<div class="page">
  <h2>6. Bonus 1: Daytime Spillover &amp; Habit Analysis</h2>
  <p>Observational comparison (early night adopters in W1–W2 vs non-adopters; <b>explicitly self-selected, not causal</b>) shows Δ in daytime change = <b>−0.00268 orders/user/wk (p = 0.601)</b>. The randomized waiver effect on daytime orders is <b>+0.95% (p = 0.275)</b> and on daytime var CM/user is <b>+₹5.01 (p = 0.106)</b> — insufficient to offset night losses (total var CM = <b>−₹7.47/user, p = 0.0204</b>).</p>
  <img class="chart" src="{_img_b64('day3_daytime_bonus.png')}" alt="Daytime Bonus">

  <h2>7. Bonus 2: 28-Day Night Demand Forecast (Post-Launch Days Only)</h2>
  <p>Trained strictly on the <b>56 post-launch days (2026-09-28 to 2026-11-22 IST)</b> — pre-launch zeros excluded. Rolling-origin 7-day-ahead backtest (origins at days 28, 35, 42, 49) favored the simpler <b>weekday seasonal naive baseline (WAPE {bs['seasonal_naive_wape_pct']}%, MAE {bs['seasonal_naive_mae']})</b> over weekday + linear trend OLS (WAPE {bs['weekday_trend_wape_pct']}%, MAE {bs['weekday_trend_mae']}), because W1–W2 novelty inflated the fitted trend line.</p>
  <img class="chart" src="{_img_b64('day5_night_demand_forecast.png')}" alt="28-Day Forecast">
  <table>
    <thead><tr><th>Forecast Week</th><th>Date Range (IST)</th><th class="num">Seasonal Naive</th><th class="num">Weekday+Trend</th><th class="num">Selected</th><th class="num">Approx. 95% PI</th></tr></thead>
    <tbody>{wk_fc_html}</tbody>
  </table>
  <p class="small-note"><b>Forecast limitations:</b> Only 8 weekly cycles available; festivals/weather/competitor shifts unmodeled; assumes current 50% waiver mix (restoring ₹25 fee would lower volume). 28-day selected total: <b>{d5['total_28d_forecast']:,.0f} orders</b>.</p>

  <h2>8. Bonus 3: Local "Ask the Data" Interface (Rules-Based)</h2>
  <p>Implemented in <code>src/ask_the_data.py</code> as a <b>deterministic rules-based intent router</b> over approved, read-only, zero-PII metric outputs (<b>not</b> an LLM generating arbitrary SQL). Demo suite (<code>reports/day5_ask_the_data_demo.md</code>): <b>5/5 business questions answered</b> with exact result, scope, and SQL source path; <b>2/2 disallowed requests rejected</b> (PII lookup &amp; <code>DROP TABLE</code>).</p>
</div>

<!-- ==================== PAGE 6: AI JUDGMENT & LIMITATIONS ==================== -->
<div class="page">
  <h2>9. AI Judgment Log (Specific &amp; Honest)</h2>
  <p>AI assisted with pipeline scaffolding, SQL view generation, statistical scripts, and translating the Power BI model to Streamlit. Every output was independently verified by automated tests (<b>39 unit/QA/privacy checks</b>), regression assertions, visual PNG inspection, and signed-out browser QA.</p>
  <table>
    <thead><tr><th>Genuine Issue / Error Caught</th><th>How It Was Caught</th><th>Fix Applied</th></tr></thead>
    <tbody>
      <tr>
        <td><b>Naive dedup trap (1,133 vs 3,702)</b> — stopping at exact raw copies leaves 2,569 hidden duplicates &amp; 51 false over-refunds.</td>
        <td>Profiled repeated <code>order_id</code> multiplicity <i>after</i> exact raw dedup; checked all 13 business columns (0 conflicts).</td>
        <td>Normalized city &amp; UTC→IST first, deduplicated deterministically to 316,981 delivered rows, documented both numbers in Q10.</td>
      </tr>
      <tr>
        <td><b><code>KeyError: 'total_duplicates_removed'</code></b> in Day 1 report writer (<code>src/clean_data.py</code>).</td>
        <td>Actual pipeline execution crashed after cleaning finished.</td>
        <td>Fixed dict key lookup from <code>di[...]</code> to <code>rc[...]</code> and re-ran cleanly.</td>
      </tr>
      <tr>
        <td><b>Chart visual defects</b> — waterfall showed <code>₹-0.00</code>, break-even &amp; Day 3 legends overlapped bars/CI caps.</td>
        <td>Manual visual inspection of every rendered PNG before publishing.</td>
        <td>Cleaned zero formatting, moved legends above plots, anchored value labels outside CI caps.</td>
      </tr>
      <tr>
        <td><b>Order ID leaked in public audit CSV</b> (<code>dashboard_data/cleaning_audit.csv</code>).</td>
        <td>Automated regex test blocking both <code>C######</code> and <code>O#######</code> patterns in public dashboard files.</td>
        <td>Dropped <code>sample_evidence</code> from the public dashboard export; 0 IDs remain.</td>
      </tr>
      <tr>
        <td><b>Streamlit Cloud deploy failure</b> — exact Windows pins (<code>scipy==1.18.1</code>, etc.) broke Linux installer.</td>
        <td>Real Streamlit Community Cloud build log failure on first deploy.</td>
        <td>Split minimal runtime deps (<code>streamlit</code>, <code>pandas</code>, <code>plotly</code>) into <code>requirements.txt</code>; kept full local pins in <code>requirements-analysis.txt</code>.</td>
      </tr>
    </tbody>
  </table>

  <h2>10. Tooling Transparency &amp; Analytical Limitations</h2>
  <ul>
    <li><b>MySQL 8 execution status:</b> Complete idempotent schema, load, view, and <code>q01–q12</code> SQL suite exist in <code>sql/</code>; live execution against local MySQL 8 is pending local <code>.env</code> credentials. All published figures are verified via independent Python/Pandas engine + 7-slice QA reconciliation.</li>
    <li><b>Power BI vs Streamlit:</b> College Microsoft 365 tenant returned <i>"Contact your admin to enable embed code creation"</i> on Publish to web. Complete Power BI build kit remains in <code>powerbi/</code>; the live login-free URL uses Streamlit Community Cloud (verified in Incognito).</li>
    <li><b><code>statsmodels</code> not installed:</b> User-clustered panel OLS uses an exact Liang-Zeger CR1 sandwich estimator in NumPy/SciPy (unit-tested to 1e−8 precision on synthetic clustered data).</li>
    <li><b>Causal &amp; timeline boundaries:</b> Experiment isolates the <b>₹25 fee waiver</b> (not night-launch effect); observation ends at Week 8; starting on 24 Dec IST yields genuine commits across <b>24–26/27 Dec</b> (never backdated).</li>
  </ul>
</div>

<!-- ==================== APPENDIX: ALL 12 QUESTIONS & SQL ==================== -->
<div class="page">
  <h2>Appendix A — All 12 Business Questions &amp; Executable MySQL SQL</h2>
  {appendix_html}
</div>

</body>
</html>
"""


def build_pdf() -> Path:
    HTML_OUT.parent.mkdir(parents=True, exist_ok=True)
    html_content = _build_html()
    HTML_OUT.write_text(html_content, encoding="utf-8")

    browser = _find_browser()
    file_url = HTML_OUT.resolve().as_uri()
    cmd = [
        browser,
        "--headless",
        "--disable-gpu",
        "--no-sandbox",
        "--print-to-pdf-no-header",
        f"--print-to-pdf={PDF_OUT.resolve()}",
        file_url,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if proc.returncode != 0 or not PDF_OUT.is_file():
        raise RuntimeError(f"PDF export failed (code {proc.returncode}): {proc.stderr}")
    return PDF_OUT


if __name__ == "__main__":
    out = build_pdf()
    print(f"PDF generated: {out} ({out.stat().st_size:,} bytes)")
