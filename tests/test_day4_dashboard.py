"""Unit, reconciliation, and privacy tests for Day 4 dashboard artifacts & app."""

from __future__ import annotations

import json
import unittest

import pandas as pd

from src.config import REPO_ROOT, REPORTS_DIR

DASH_DIR = REPO_ROOT / "dashboard_data"
POWERBI_DIR = REPO_ROOT / "powerbi"
TABLES_DIR = REPORTS_DIR / "tables"


class TestDay4Dashboard(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        with open(REPORTS_DIR / "day2_results.json", "r", encoding="utf-8") as fh:
            cls.day2 = json.load(fh)
        with open(DASH_DIR / "metadata.json", "r", encoding="utf-8") as fh:
            cls.meta = json.load(fh)
        cls.qa = pd.read_csv(DASH_DIR / "dashboard_qa_matrix.csv")
        cls.ledger = pd.read_csv(DASH_DIR / "store_night_ledger.csv")
        cls.exp_den = pd.read_csv(DASH_DIR / "exp_denominators.csv")

    def test_powerbi_theme_valid_json(self) -> None:
        theme = json.loads((POWERBI_DIR / "zippto_theme.json").read_text(encoding="utf-8"))
        self.assertIn("dataColors", theme)
        self.assertEqual(theme["background"], "#F8FAFC")

    def test_all_powerbi_artifacts_exist(self) -> None:
        for name in [
            "star_schema.md",
            "zippto_theme.json",
            "dax_measures.md",
            "power_query_steps.m",
            "desktop_build_and_publish_guide.md",
            "signed_out_browser_test_plan.md",
        ]:
            self.assertTrue((POWERBI_DIR / name).is_file(), f"Missing powerbi/{name}")
        self.assertTrue((REPO_ROOT / "sql" / "04_powerbi_views.sql").is_file())
        self.assertTrue((REPO_ROOT / "app.py").is_file())

    def test_qa_matrix_all_slices_pass_including_zero_order(self) -> None:
        self.assertGreaterEqual(len(self.qa), 6)
        self.assertTrue((self.qa["status"] == "PASS").all())
        self.assertTrue((self.qa["expected_orders"] == 0).any(), "Missing zero-order QA slice!")

    def test_ledger_and_experiment_denominators_exact(self) -> None:
        self.assertEqual(len(self.ledger), 896)
        self.assertAlmostEqual(float(self.ledger["fixed_cost_inr"].sum()), 2_060_800.0, places=2)
        self.assertEqual(int(self.exp_den["assigned_users"].sum()), 42_000)
        free_n = int(self.exp_den[self.exp_den["experiment_group"] == "free_delivery"]["assigned_users"].sum())
        ctrl_n = int(self.exp_den[self.exp_den["experiment_group"] == "control"]["assigned_users"].sum())
        self.assertEqual(free_n, 21_098)
        self.assertEqual(ctrl_n, 20_902)

    def test_dashboard_data_matches_day2_night_totals(self) -> None:
        night_row = self.qa[self.qa["slice"].str.contains("Hour band = night_00_04")].iloc[0]
        q6n = self.day2["answers"]["q06"][0]
        self.assertEqual(int(night_row["observed_orders"]), q6n["orders"])
        self.assertAlmostEqual(float(night_row["observed_cm_per_order_inr"]), q6n["cm_per_order_inr"], delta=0.01)

    def test_zero_pii_in_dashboard_data_and_powerbi(self) -> None:
        for path in [*DASH_DIR.glob("*"), *POWERBI_DIR.glob("*"), REPO_ROOT / "app.py"]:
            if path.is_file():
                txt = path.read_text(encoding="utf-8")
                self.assertNotRegex(txt, r"\bC\d{6}\b", f"Customer ID leaked in {path}")
                self.assertNotRegex(txt, r"\bO\d{7}\b", f"Order ID leaked in {path}")

    def test_app_py_compiles(self) -> None:
        src = (REPO_ROOT / "app.py").read_text(encoding="utf-8")
        compile(src, "app.py", "exec")


if __name__ == "__main__":
    unittest.main()
