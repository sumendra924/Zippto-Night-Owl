"""Unit and regression tests for the Day 1 Zippto Night Owl cleaning pipeline."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

import pandas as pd

from src.config import CLEAN_DIR, REGRESSION_CHECKS, REPORTS_DIR
from src.time_utils import (
    canonicalize_city,
    classify_hour_band,
    classify_is_night,
    classify_is_post_launch,
    parse_created_at_to_ist,
    strip_terminal_refund_suffix,
)


class TestTimeAndDomainHelpers(unittest.TestCase):
    def test_night_boundaries_ist(self) -> None:
        raw = pd.Series([
            "2026-09-27 23:59:59",
            "2026-09-28 00:00:00",
            "2026-09-28 03:59:59",
            "2026-09-28 04:00:00",
        ])
        ist, is_z = parse_created_at_to_ist(raw)
        self.assertEqual(is_z.tolist(), [False, False, False, False])
        self.assertEqual(classify_is_night(ist).tolist(), [False, True, True, False])
        self.assertEqual(classify_is_post_launch(ist).tolist(), [False, True, True, True])
        self.assertEqual(
            classify_hour_band(ist.dt.hour).tolist(),
            ["late_evening_22_24", "night_00_04", "night_00_04", "early_morning_04_06"],
        )

    def test_utc_z_conversion_and_launch_instant(self) -> None:
        raw = pd.Series([
            "2026-09-27T18:29:59Z",  # 2026-09-27 23:59:59 IST -> pre-launch, day
            "2026-09-27T18:30:00Z",  # 2026-09-28 00:00:00 IST -> post-launch, night
            "2026-09-27T22:29:59Z",  # 2026-09-28 03:59:59 IST -> post-launch, night
            "2026-09-27T22:30:00Z",  # 2026-09-28 04:00:00 IST -> post-launch, day
        ])
        ist, is_z = parse_created_at_to_ist(raw)
        self.assertTrue(is_z.all())
        self.assertEqual(
            ist.dt.strftime("%Y-%m-%d %H:%M:%S").tolist(),
            [
                "2026-09-27 23:59:59",
                "2026-09-28 00:00:00",
                "2026-09-28 03:59:59",
                "2026-09-28 04:00:00",
            ],
        )
        self.assertEqual(classify_is_night(ist).tolist(), [False, True, True, False])
        self.assertEqual(classify_is_post_launch(ist).tolist(), [False, True, True, True])

    def test_explicit_non_z_offset_rejected(self) -> None:
        with self.assertRaises(ValueError):
            parse_created_at_to_ist(pd.Series(["2026-09-28T00:00:00+05:30"]))

    def test_city_canonicalization(self) -> None:
        raw = pd.Series(["bengaluru ", "Bangalore", "BLR", "Bombay", " mumbai", "Gurgaon", "gurugram", "Hyd", "hyderabad"])
        expected = ["Bengaluru", "Bengaluru", "Bengaluru", "Mumbai", "Mumbai", "Gurugram", "Gurugram", "Hyderabad", "Hyderabad"]
        self.assertEqual(canonicalize_city(raw).tolist(), expected)

    def test_unknown_city_rejected(self) -> None:
        with self.assertRaises(ValueError):
            canonicalize_city(pd.Series(["Pune"]))

    def test_strip_terminal_refund_suffix(self) -> None:
        ids = pd.Series(["O-REF-001-R", "O0000123"])
        flags = pd.Series([True, False])
        self.assertEqual(strip_terminal_refund_suffix(ids, flags).tolist(), ["O-REF-001", "O0000123"])

    def test_strip_terminal_refund_suffix_guards(self) -> None:
        with self.assertRaises(ValueError):
            strip_terminal_refund_suffix(pd.Series(["O0000123"]), pd.Series([True]))
        with self.assertRaises(ValueError):
            strip_terminal_refund_suffix(pd.Series(["O0000123-R"]), pd.Series([False]))


class TestDay1PipelineOutputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.profile_path = REPORTS_DIR / "data_profile.json"
        cls.audit_path = REPORTS_DIR / "cleaning_audit.csv"
        cls.fact_path = CLEAN_DIR / "fact_delivered_orders.csv"
        if not cls.profile_path.exists() or not cls.fact_path.exists():
            raise FileNotFoundError("Run `python -m src.clean_data` before running Day 1 output tests.")
        with open(cls.profile_path, "r", encoding="utf-8") as fh:
            cls.profile = json.load(fh)
        cls.audit = pd.read_csv(cls.audit_path)
        cls.fact = pd.read_csv(
            cls.fact_path,
            dtype={"order_id": str, "customer_id": str, "store_id": str, "rider_id": str, "city": str},
        )

    def test_raw_regression_checks_match(self) -> None:
        for key, expected in REGRESSION_CHECKS.items():
            self.assertEqual(self.profile["regression_checks"][key]["actual"], expected)
            self.assertTrue(self.profile["regression_checks"][key]["matched"])

    def test_sequential_row_reconciliation(self) -> None:
        rc = self.profile["row_counts"]
        computed_final = (
            rc["raw_orders"]
            - rc["exact_duplicates_removed"]
            - rc["canonical_duplicates_removed"]
            - rc["test_orders_removed"]
            - rc["refund_rows_separated"]
            - rc["cancelled_orders_separated"]
        )
        self.assertEqual(computed_final, rc["final_delivered_fact_rows"])
        self.assertEqual(len(self.fact), rc["final_delivered_fact_rows"])

        seq = self.audit[self.audit["audit_type"] == "sequential"]
        self.assertEqual(int(seq["rows_removed"].sum()), rc["raw_orders"] - rc["final_delivered_fact_rows"])

    def test_fact_integrity_invariants(self) -> None:
        self.assertTrue(self.fact["order_id"].is_unique)
        self.assertTrue((self.fact["status"] == "DELIVERED").all())
        self.assertTrue((~self.fact["is_test"]).all())
        self.assertTrue(self.fact["city"].isin({"Bengaluru", "Gurugram", "Hyderabad", "Mumbai"}).all())
        self.assertTrue((self.fact["gmv"] > 0).all())
        self.assertTrue((self.fact["discount"] >= 0).all())
        self.assertTrue((self.fact["discount"] <= self.fact["gmv"]).all())
        self.assertTrue((self.fact["refund_amount"] >= 0).all())
        self.assertTrue((self.fact["refund_amount"] <= self.fact["gmv"] + 0.01).all())
        self.assertTrue(self.fact["delivered_minutes"].notna().all())
        self.assertTrue((self.fact["delivered_minutes"] > 0).all())
        self.assertEqual(int((self.fact["is_night"] & ~self.fact["store_night_enabled"]).sum()), 0)
        self.assertEqual(int((self.fact["is_night"] & ~self.fact["is_post_launch"]).sum()), 0)
        self.assertTrue(self.fact["week_number"].between(1, 16).all())

    def test_refund_and_gmv_conservation(self) -> None:
        rf = self.profile["refund_audit"]
        fc = self.profile["financial_conservation"]
        self.assertEqual(rf["unmatched_refunds"], 0)
        self.assertEqual(rf["excluded_parents_non_delivered"], 0)
        self.assertEqual(rf["multi_refund_parents"], 0)
        self.assertEqual(rf["over_refunds"], 0)
        self.assertLess(fc["gmv_drift_on_refund_join"], 0.01)
        self.assertLess(fc["refund_drift_on_join"], 0.01)
        self.assertAlmostEqual(
            float(self.fact["net_gmv"].sum()),
            float((self.fact["gmv"] - self.fact["refund_amount"]).sum()),
            places=2,
        )

    def test_no_pii_in_public_audit_files(self) -> None:
        audit_text = self.audit_path.read_text(encoding="utf-8")
        self.assertNotRegex(audit_text, r"\bC\d{6}\b")


if __name__ == "__main__":
    unittest.main()
