"""Unit and statistical verification tests for Day 3 experiment analysis."""

from __future__ import annotations

import json
import unittest

import numpy as np

from src.config import REPORTS_DIR
from src.day3_experiment import _bh_adjust, _cr1_clustered_ols

TABLES_DIR = REPORTS_DIR / "tables"
FIGURES_DIR = REPORTS_DIR / "figures"


class TestDay3MathHelpers(unittest.TestCase):
    def test_cr1_clustered_ols_recovers_exact_slope(self) -> None:
        # Construct deterministic clustered data with zero noise -> exact beta recovery
        rng = np.random.default_rng(0)
        g, t = 200, 4
        clusters = np.repeat(np.arange(g), t)
        treat = np.repeat(rng.integers(0, 2, size=g), t).astype(float)
        week = np.tile(np.arange(t), g).astype(float)
        y = 1.5 + 0.5 * treat + 0.2 * week - 0.1 * (treat * week)
        X = np.column_stack([np.ones(len(y)), treat, week, treat * week])
        res = _cr1_clustered_ols(X, y, clusters)
        for b, exp_b in zip(res["beta"], [1.5, 0.5, 0.2, -0.1]):
            self.assertAlmostEqual(b, exp_b, places=8)
        self.assertEqual(res["n_clusters"], g)

    def test_bh_adjust_monotonic(self) -> None:
        adj = _bh_adjust([0.001, 0.02, 0.04, 0.50])
        self.assertLessEqual(adj[0], adj[1])
        self.assertLessEqual(adj[1], adj[2])
        self.assertLessEqual(adj[2], adj[3])
        self.assertAlmostEqual(adj[3], 0.50, places=6)


class TestDay3Artifacts(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        with open(REPORTS_DIR / "day2_results.json", "r", encoding="utf-8") as fh:
            cls.day2 = json.load(fh)
        with open(REPORTS_DIR / "day3_results.json", "r", encoding="utf-8") as fh:
            cls.day3 = json.load(fh)

    def test_assignment_counts_and_integrity(self) -> None:
        ig = self.day3["integrity"]
        self.assertEqual(ig["total_assigned_users"], 42_000)
        self.assertEqual(ig["free_delivery_users"], 21_098)
        self.assertEqual(ig["control_users"], 20_902)
        self.assertTrue(ig["unique_ids"])
        self.assertEqual(ig["missing_customer_joins"], 0)
        self.assertEqual(ig["post_launch_signups"], 0)

    def test_primary_matches_day2_q12_exact(self) -> None:
        q12 = self.day2["answers"]["q12"]
        prim = [r for r in self.day3["outcomes"] if r["metric_id"] == "primary_night_orders"][0]
        self.assertAlmostEqual(prim["treat_est"], q12["free_delivery_orders_per_user"], places=5)
        self.assertAlmostEqual(prim["ctrl_est"], q12["control_orders_per_user"], places=5)
        self.assertAlmostEqual(prim["rel_lift_pct"], q12["lift_pct"], places=3)

    def test_weekly_panel_complete_42000_x_8(self) -> None:
        wp = self.day3["weekly_panel"]
        self.assertEqual(wp["n_panel_rows"], 42_000 * 8)
        self.assertEqual(wp["n_clusters"], 42_000)
        self.assertEqual(len(wp["weeks"]), 8)

    def test_charts_and_tables_exist(self) -> None:
        for png in [
            "day3_weekly_treatment_effects.png",
            "day3_outcome_forest_plot.png",
            "day3_daytime_bonus.png",
        ]:
            p = FIGURES_DIR / png
            self.assertTrue(p.is_file(), f"Missing {p}")
            self.assertGreater(p.stat().st_size, 5_000)
        for csv_name in [
            "day3_balance_checks.csv",
            "day3_outcomes_summary.csv",
            "day3_weekly_panel_effects.csv",
            "day3_fee_compliance.csv",
            "day3_daytime_bonus.csv",
        ]:
            self.assertTrue((TABLES_DIR / csv_name).is_file())

    def test_no_customer_ids_in_day3_reports(self) -> None:
        for path in [
            REPORTS_DIR / "day3_experiment_report.md",
            REPORTS_DIR / "day3_results.json",
            *TABLES_DIR.glob("day3_*.csv"),
        ]:
            txt = path.read_text(encoding="utf-8")
            self.assertNotRegex(txt, r"\bC\d{6}\b", f"Customer ID leaked in {path}")


if __name__ == "__main__":
    unittest.main()
