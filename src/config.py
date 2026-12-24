"""Configuration and constants for the Zippto Night Owl pipeline."""

from __future__ import annotations

import os
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(REPO_ROOT / ".env")

IST = ZoneInfo("Asia/Kolkata")
UTC = ZoneInfo("UTC")

# Business definitions (from questions.md and cost_sheet.json)
LAUNCH_IST_STR = "2026-09-28 00:00:00"
NIGHT_START_HOUR = 0   # inclusive
NIGHT_END_HOUR = 4     # exclusive -> [00:00, 04:00) IST
WEEK_START_DATE = "2026-08-03"  # Week 1 Monday (16 weeks total)
EXPECTED_RAW_FILES = (
    "orders.csv",
    "customers.csv",
    "stores.csv",
    "riders.csv",
    "experiment_assignment.csv",
    "cost_rider_by_hour.csv",
    "cost_sheet.json",
    "README.md",
    "questions.md",
)

# Canonical city mapping (lowercase, trimmed raw label -> stores.csv city)
CITY_MAP: dict[str, str] = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad",
}

CANONICAL_CITIES = ("Bengaluru", "Gurugram", "Hyderabad", "Mumbai")

# Observed raw-file regression checks (informational assertions; discrepancies are explained)
REGRESSION_CHECKS = {
    "raw_rows": 340_249,
    "raw_utc_z_rows": 102_224,
    "raw_test_flag_rows": 917,
    "raw_refund_rows": 10_128,
    "raw_exact_duplicate_rows": 1_133,
}


def _resolve_path(env_var: str, default_rel: str) -> Path:
    raw = os.getenv(env_var, default_rel)
    p = Path(raw)
    return p if p.is_absolute() else (REPO_ROOT / p).resolve()


DATA_DIR: Path = _resolve_path("DATA_DIR", "data/raw")
OUTPUT_DIR: Path = _resolve_path("OUTPUT_DIR", "data")
CLEAN_DIR: Path = OUTPUT_DIR / "clean"
AUDIT_DIR: Path = OUTPUT_DIR / "audit"
REPORTS_DIR: Path = REPO_ROOT / "reports"
RANDOM_SEED: int = int(os.getenv("RANDOM_SEED", "42"))
