"""Automated MySQL 8 schema loader and Q1-Q12 runner for Zippto Night Owl.

Uses `mysql` CLI with credentials from `.env` (never prints or logs passwords).
If `.env` or MySQL password is missing, fails visibly with setup instructions.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv

from src.config import CLEAN_DIR, DATA_DIR, REPO_ROOT, REPORTS_DIR

SQL_DIR = REPO_ROOT / "sql"


def _mysql_env_and_args() -> tuple[list[str], dict[str, str], str]:
    load_dotenv(REPO_ROOT / ".env")
    host = os.getenv("MYSQL_HOST", "127.0.0.1")
    port = os.getenv("MYSQL_PORT", "3306")
    user = os.getenv("MYSQL_USER", "root")
    password = os.getenv("MYSQL_PASSWORD", "")
    database = os.getenv("MYSQL_DATABASE", "zippto_night_owl")

    if not password and not (REPO_ROOT / ".env").exists():
        raise RuntimeError(
            "No .env file found. Copy .env.example to .env and set MYSQL_HOST, MYSQL_PORT, "
            "MYSQL_USER, MYSQL_PASSWORD, and MYSQL_DATABASE before running src.load_mysql."
        )

    mysql_bin = shutil.which("mysql") or r"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe"
    if not Path(mysql_bin).exists():
        raise FileNotFoundError(f"MySQL CLI not found at {mysql_bin}")

    base_args = [
        mysql_bin,
        f"--host={host}",
        f"--port={port}",
        f"--user={user}",
        "--local-infile=1",
        "--batch",
        "--default-character-set=utf8mb4",
    ]
    env = os.environ.copy()
    if password:
        env["MYSQL_PWD"] = password  # avoids password appearing on command line
    return base_args, env, database


def _run_sql(args: list[str], env: dict[str, str], sql_text: str, database: str | None = None) -> str:
    cmd = list(args)
    if database:
        cmd.append(database)
    proc = subprocess.run(
        cmd,
        input=sql_text,
        text=True,
        capture_output=True,
        env=env,
        encoding="utf-8",
    )
    if proc.returncode != 0:
        raise RuntimeError(f"MySQL error (exit {proc.returncode}):\n{proc.stderr.strip()}")
    return proc.stdout


def _build_seed_inserts(database: str) -> str:
    with open(DATA_DIR / "cost_sheet.json", "r", encoding="utf-8") as fh:
        cs = json.load(fh)
    with open(REPORTS_DIR / "data_profile.json", "r", encoding="utf-8") as fh:
        prof = json.load(fh)

    rc = prof["row_counts"]
    tz = prof["timezone_audit"]
    metrics = [
        ("raw_orders", rc["raw_orders"], "Total raw rows in orders.csv before cleaning"),
        ("exact_duplicates_removed", rc["exact_duplicates_removed"], "Exact raw 15-column duplicate copies removed (step 4)"),
        ("canonical_duplicates_removed", rc["canonical_duplicates_removed"], "Representation duplicates removed after city + IST normalization (step 5, 0 conflicts)"),
        ("total_duplicates_removed", rc["total_duplicates_removed"], "Total duplicate order rows removed (exact + canonical)"),
        ("raw_utc_z_rows", tz["raw_utc_z_rows"], "Raw orders.csv rows with created_at ending in Z (100% legacy_pos)"),
        ("test_orders_removed", rc["test_orders_removed"], "Unique is_test=True orders removed"),
        ("refund_rows_separated", rc["refund_rows_separated"], "Unique REFUNDED rows separated and joined 1:1 to parents"),
        ("cancelled_orders_separated", rc["cancelled_orders_separated"], "Unique non-test CANCELLED orders separated"),
    ]
    lines = [
        f"USE `{database}`;",
        (
            "INSERT INTO dim_cost_params "
            "(param_id, gross_margin_on_goods, packaging_cost_per_order, night_store_cost_per_night, "
            "launch_ts_ist, night_window_start_date, night_window_end_date) VALUES "
            f"(1, {cs['gross_margin_on_goods']}, {cs['packaging_cost_per_order']}, "
            f"{cs['night_store_cost_per_store_per_night_inr']}, '2026-09-28 00:00:00', '2026-09-28', '2026-11-22');"
        ),
    ]
    for key, val, note in metrics:
        safe_note = note.replace("'", "''")
        lines.append(
            f"INSERT INTO audit_metrics (metric_key, metric_value, metric_note) VALUES ('{key}', {int(val)}, '{safe_note}');"
        )
    return "\n".join(lines) + "\n"


def _parse_tsv(output: str) -> list[dict[str, str]]:
    lines = [ln for ln in output.splitlines() if ln.strip()]
    if not lines:
        return []
    headers = lines[0].split("\t")
    rows = []
    for ln in lines[1:]:
        vals = ln.split("\t")
        rows.append({h: (None if v == "NULL" else v) for h, v in zip(headers, vals)})
    return rows


def main() -> None:
    args, env, database = _mysql_env_and_args()
    print(f"Connecting to MySQL 8 schema `{database}`...")
    _run_sql(args, env, "SELECT 1;")

    schema_sql = (SQL_DIR / "00_create_schema.sql").read_text(encoding="utf-8")
    _run_sql(args, env, schema_sql)
    print("Schema created.")

    clean_posix = CLEAN_DIR.resolve().as_posix()
    load_sql = (SQL_DIR / "01_load_data.sql").read_text(encoding="utf-8").replace("<CLEAN_DIR>", clean_posix)
    _run_sql(args, env, load_sql, database=database)
    _run_sql(args, env, _build_seed_inserts(database), database=database)
    print("Tables & audit_metrics loaded.")

    views_sql = (SQL_DIR / "02_create_views.sql").read_text(encoding="utf-8")
    _run_sql(args, env, views_sql, database=database)
    print("Views created.")

    results: dict[str, list[dict[str, str]]] = {}
    for i in range(1, 13):
        qid = f"q{i:02d}"
        q_sql = (SQL_DIR / f"{qid}.sql").read_text(encoding="utf-8")
        out = _run_sql(args, env, q_sql, database=database)
        results[qid] = _parse_tsv(out)
        print(f"  {qid}: {len(results[qid])} row(s)")

    diag_out = _run_sql(args, env, (SQL_DIR / "03_diagnostics_and_breakdowns.sql").read_text(encoding="utf-8"), database=database)
    out_path = REPORTS_DIR / "mysql_results.json"
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump({"database": database, "status": "executed", "queries": results, "diagnostics_raw": diag_out}, fh, indent=2)
    print(f"Saved MySQL results to {out_path}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        sys.exit(2)
