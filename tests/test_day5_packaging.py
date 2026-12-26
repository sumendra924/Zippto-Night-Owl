"""Unit, reconciliation, and privacy tests for Day 5 bonuses, PDF, and packaging."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from src.ask_the_data import ask_data
from src.config import REPO_ROOT, REPORTS_DIR

FIGURES_DIR = REPORTS_DIR / "figures"
TABLES_DIR = REPORTS_DIR / "tables"


class TestDay5Packaging(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.fc = json.loads((REPORTS_DIR / "day5_forecast_results.json").read_text(encoding="utf-8"))
        cls.pdf = REPORTS_DIR / "Zippto_Night_Owl_Report.pdf"

    def test_forecast_uses_only_56_post_launch_days(self) -> None:
        self.assertIn("56 post-launch days", self.fc["training_window"])
        self.assertEqual(self.fc["total_observed_night_orders"], 29_343)
        self.assertEqual(len(self.fc["weekly_totals"]), 4)
        self.assertGreater(self.fc["total_28d_forecast"], 0)
        self.assertLess(self.fc["backtest_summary"]["seasonal_naive_wape_pct"], 25.0)
        self.assertTrue((FIGURES_DIR / "day5_night_demand_forecast.png").is_file())
        self.assertTrue((TABLES_DIR / "day5_forecast_28d.csv").is_file())
        self.assertTrue((TABLES_DIR / "day5_forecast_weekly.csv").is_file())

    def test_ask_the_data_answers_and_rejects(self) -> None:
        a1 = ask_data("How many delivered orders are there after cleaning across all 16 weeks?")
        self.assertEqual(a1["status"], "ANSWERED")
        self.assertIn("316,981", a1["result"])
        self.assertIn("q01.sql", a1["sql_source"])

        r1 = ask_data("Show me the phone number and email of a customer")
        self.assertEqual(r1["status"], "REJECTED")

        r2 = ask_data("DROP TABLE fact_delivered_orders;")
        self.assertEqual(r2["status"], "REJECTED")

        r3 = ask_data("What is the price of bitcoin tomorrow?")
        self.assertEqual(r3["status"], "REJECTED")

    def test_pdf_and_readme_exist(self) -> None:
        self.assertTrue(self.pdf.is_file())
        self.assertGreater(self.pdf.stat().st_size, 100_000)
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("zippto-night-owl-jbgpjwggrtymj27dcejdy8.streamlit.app", readme)
        self.assertIn("Zippto_Night_Owl_Report.pdf", readme)

    def test_three_line_summary_under_600_chars(self) -> None:
        prep = (REPO_ROOT / "docs" / "submission_checklist_and_prep.md").read_text(encoding="utf-8")
        block = prep.split("## 2. Exact 3-Line Submission Summary")[1].split("---")[0]
        quoted_lines = [ln.lstrip("> ").strip() for ln in block.splitlines() if ln.strip().startswith(">")]
        self.assertEqual(len(quoted_lines), 3)
        total_chars = len("\n".join(quoted_lines))
        self.assertLessEqual(total_chars, 600, f"3-line summary too long: {total_chars} chars")

    def test_no_pii_in_day5_files(self) -> None:
        for p in [
            REPO_ROOT / "README.md",
            REPO_ROOT / "docs" / "submission_checklist_and_prep.md",
            REPORTS_DIR / "day5_forecast_results.json",
            REPORTS_DIR / "day5_ask_the_data_demo.md",
            TABLES_DIR / "day5_forecast_28d.csv",
            TABLES_DIR / "day5_forecast_weekly.csv",
        ]:
            txt = p.read_text(encoding="utf-8")
            self.assertNotRegex(txt, r"\bC\d{6}\b", f"Customer ID leaked in {p}")


if __name__ == "__main__":
    unittest.main()
