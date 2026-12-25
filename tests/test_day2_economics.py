"""Unit and reconciliation tests for Day 2 unit economics, SQL artifacts, and Q1-Q12."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

import pandas as pd

from src.config import REPO_ROOT, REPORTS_DIR

SQL_DIR = REPO_ROOT / "sql"
TABLES_DIR = REPORTS_DIR / "tables"
FIGURES_DIR = REPORTS_DIR / "figures"


class TestDay2Artifacts(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        with open(REPORTS_DIR / "data_profile.json", "r", encoding="utf-8") as fh:
            cls.day1 = json.load(fh)
        with open(REPORTS_DIR / "day2_results.json", "r", encoding="utf-8") as fh:
            cls.day2 = json.load(fh)

    def test_all_sql_scripts_exist(self) -> None:
        for name in [
            "00_create_schema.sql",
            "01_load_data.sql",
            "02_create_views.sql",
            "03_diagnostics_and_breakdowns.sql",
            *[f"q{i:02d}.sql" for i in range(1, 13)],
        ]:
            p = SQL_DIR / name
            self.assertTrue(p.is_file(), f"Missing {p}")
            self.assertGreater(len(p.read_text(encoding="utf-8").strip()), 30)

    def test_896_store_night_ledger_exact(self) -> None:
        lv = self.day2["ledger_verification"]
        self.assertEqual(lv["dates"], 56)
        self.assertEqual(lv["enabled_stores"], 16)
        self.assertEqual(lv["enabled_store_nights"], 896)
        self.assertEqual(lv["active_store_nights"] + lv["empty_store_nights"], 896)
        self.assertAlmostEqual(lv["total_fixed_cost_inr"], 2_060_800.0, places=2)
        self.assertAlmostEqual(
            lv["active_fixed_cost_inr"] + lv["empty_fixed_cost_inr"],
            lv["total_fixed_cost_inr"],
            places=2,
        )

    def test_day_orders_never_charged_night_store_cost(self) -> None:
        q6 = {r["period"]: r for r in self.day2["answers"]["q06"]}
        self.assertEqual(q6["day"]["night_store_fixed_cost_inr"], 0.0)
        self.assertAlmostEqual(q6["night"]["night_store_fixed_cost_inr"], 2_060_800.0, places=2)

    def test_city_hour_arm_bridges_reconcile_to_q6(self) -> None:
        q6_night_tot = self.day2["answers"]["q06"][0]["total_contribution_inr"]
        empty_cost = self.day2["ledger_verification"]["empty_fixed_cost_inr"]

        city_tot = sum(r["total_cm_incl_empty_inr"] for r in self.day2["breakeven_table"])
        self.assertAlmostEqual(city_tot, q6_night_tot, delta=0.10)

        hr_tot = sum(r["cm_after_active_fixed_inr"] for r in self.day2["hour_breakdown_bridge"]) - empty_cost
        self.assertAlmostEqual(hr_tot, q6_night_tot, delta=0.10)

        arm_tot = sum(r["cm_after_active_fixed_inr"] for r in self.day2["arm_breakdown_bridge"]) - empty_cost
        self.assertAlmostEqual(arm_tot, q6_night_tot, delta=0.10)

    def test_q1_q10_q11_match_day1_exact(self) -> None:
        ans = self.day2["answers"]
        self.assertEqual(ans["q01"]["delivered_orders_all_16_weeks"], self.day1["row_counts"]["final_delivered_fact_rows"])
        self.assertEqual(ans["q10"]["total_duplicates_removed"], self.day1["row_counts"]["total_duplicates_removed"])
        self.assertEqual(ans["q10"]["exact_duplicates_removed"], self.day1["row_counts"]["exact_duplicates_removed"])
        self.assertEqual(ans["q11"]["raw_utc_z_rows"], self.day1["timezone_audit"]["raw_utc_z_rows"])

    def test_q12_uses_all_42000_assigned_users(self) -> None:
        q12 = self.day2["answers"]["q12"]
        self.assertEqual(q12["free_delivery_users"], 21_098)
        self.assertEqual(q12["control_users"], 20_902)
        self.assertEqual(q12["free_delivery_users"] + q12["control_users"], 42_000)
        recomputed_lift = 100.0 * (q12["free_delivery_orders_per_user"] / q12["control_orders_per_user"] - 1.0)
        self.assertAlmostEqual(recomputed_lift, q12["lift_pct"], delta=0.01)

    def test_charts_and_tables_generated(self) -> None:
        for png in [
            "day2_contribution_waterfall.png",
            "day2_city_hour_heatmap.png",
            "day2_breakeven_gap.png",
        ]:
            p = FIGURES_DIR / png
            self.assertTrue(p.is_file(), f"Missing chart {p}")
            self.assertGreater(p.stat().st_size, 5_000)

        for csv_name in [
            "city_hour_post_launch.csv",
            "contribution_waterfall.csv",
            "city_night_breakeven.csv",
            "night_store_ledger_summary.csv",
            "hour_breakdown_bridge.csv",
            "arm_breakdown_bridge.csv",
        ]:
            self.assertTrue((TABLES_DIR / csv_name).is_file())

    def test_no_customer_ids_in_day2_reports(self) -> None:
        for path in [
            REPORTS_DIR / "answers.md",
            REPORTS_DIR / "day2_unit_economics.md",
            REPORTS_DIR / "day2_results.json",
            *TABLES_DIR.glob("*.csv"),
        ]:
            txt = path.read_text(encoding="utf-8")
            self.assertNotRegex(txt, r"\bC\d{6}\b", f"Customer ID leaked in {path}")


if __name__ == "__main__":
    unittest.main()
