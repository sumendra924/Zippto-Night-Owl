"""Day 1 cleaning, profiling, and audit pipeline for Zippto Night Owl."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.config import (
    AUDIT_DIR,
    CITY_MAP,
    CLEAN_DIR,
    DATA_DIR,
    EXPECTED_RAW_FILES,
    LAUNCH_IST_STR,
    RANDOM_SEED,
    REGRESSION_CHECKS,
    REPORTS_DIR,
    WEEK_START_DATE,
)
from src.time_utils import (
    LAUNCH_IST,
    canonicalize_city,
    classify_hour_band,
    classify_is_night,
    classify_is_post_launch,
    parse_created_at_to_ist,
    strip_terminal_refund_suffix,
)


def validate_raw_files(data_dir: Path) -> None:
    """Ensure all expected read-only raw input files exist."""
    if not data_dir.exists():
        raise FileNotFoundError(f"DATA_DIR does not exist: {data_dir}")
    missing = [name for name in EXPECTED_RAW_FILES if not (data_dir / name).is_file()]
    if missing:
        raise FileNotFoundError(f"Missing expected files in {data_dir}: {missing}")


def load_raw_tables(data_dir: Path) -> dict[str, Any]:
    """Load all seven raw data files with explicit dtypes."""
    orders_dtypes = {
        "order_id": "string",
        "customer_id": "string",
        "store_id": "string",
        "rider_id": "string",
        "city": "string",
        "created_at": "string",
        "source_system": "string",
        "status": "string",
        "promo_code": "string",
        "is_test": "string",
    }
    orders = pd.read_csv(data_dir / "orders.csv", dtype=orders_dtypes, keep_default_na=True)
    customers = pd.read_csv(data_dir / "customers.csv", dtype="string")
    stores = pd.read_csv(data_dir / "stores.csv", dtype="string")
    riders = pd.read_csv(data_dir / "riders.csv", dtype="string")
    exp = pd.read_csv(data_dir / "experiment_assignment.csv", dtype="string")
    cost_rider = pd.read_csv(data_dir / "cost_rider_by_hour.csv")
    with open(data_dir / "cost_sheet.json", "r", encoding="utf-8") as fh:
        cost_sheet = json.load(fh)

    # Parse store boolean explicitly
    ne_map = {"True": True, "False": False, "true": True, "false": False}
    stores["night_enabled"] = stores["night_enabled"].map(ne_map)
    if stores["night_enabled"].isna().any():
        raise ValueError("Invalid boolean values in stores.night_enabled")

    return {
        "orders": orders,
        "customers": customers,
        "stores": stores,
        "riders": riders,
        "exp": exp,
        "cost_rider": cost_rider,
        "cost_sheet": cost_sheet,
    }


def _safe_sample_ids(series: pd.Series, limit: int = 3) -> str:
    vals = series.dropna().astype(str).unique().tolist()[:limit]
    return "; ".join(vals)


def _profile_dimensions(tables: dict[str, Any]) -> dict[str, Any]:
    """Profile key uniqueness, nulls, domains, and reference coverage for dimension/cost files."""
    customers = tables["customers"]
    stores = tables["stores"]
    riders = tables["riders"]
    exp = tables["exp"]
    cost_rider = tables["cost_rider"]
    cost_sheet = tables["cost_sheet"]

    valid_hours = set(range(24))
    observed_hours = set(cost_rider["hour"].astype(int).tolist())
    if observed_hours != valid_hours or len(cost_rider) != 24:
        raise ValueError(f"cost_rider_by_hour.csv must cover hours 0..23 exactly; got {sorted(observed_hours)}")

    profile = {
        "customers": {
            "rows": int(len(customers)),
            "unique_keys": int(customers["customer_id"].nunique()),
            "nulls": {k: int(v) for k, v in customers.isna().sum().to_dict().items()},
            "cities": {str(k): int(v) for k, v in customers["city"].value_counts().to_dict().items()},
            "signup_date_min": str(customers["signup_date"].min()),
            "signup_date_max": str(customers["signup_date"].max()),
        },
        "stores": {
            "rows": int(len(stores)),
            "unique_keys": int(stores["store_id"].nunique()),
            "nulls": {k: int(v) for k, v in stores.isna().sum().to_dict().items()},
            "night_enabled_total": int(stores["night_enabled"].sum()),
            "night_enabled_by_city": {
                str(k): int(v)
                for k, v in stores[stores["night_enabled"]]["city"].value_counts().sort_index().to_dict().items()
            },
            "total_by_city": {
                str(k): int(v) for k, v in stores["city"].value_counts().sort_index().to_dict().items()
            },
        },
        "riders": {
            "rows": int(len(riders)),
            "unique_keys": int(riders["rider_id"].nunique()),
            "nulls": {k: int(v) for k, v in riders.isna().sum().to_dict().items()},
            "cities": {str(k): int(v) for k, v in riders["city"].value_counts().sort_index().to_dict().items()},
        },
        "experiment_assignment": {
            "rows": int(len(exp)),
            "unique_keys": int(exp["customer_id"].nunique()),
            "nulls": {k: int(v) for k, v in exp.isna().sum().to_dict().items()},
            "groups": {str(k): int(v) for k, v in exp["experiment_group"].value_counts().to_dict().items()},
            "assigned_at_values": {str(k): int(v) for k, v in exp["assigned_at"].value_counts().to_dict().items()},
            "customers_missing_assignment": int((~customers["customer_id"].isin(exp["customer_id"])).sum()),
            "assignments_missing_customer": int((~exp["customer_id"].isin(customers["customer_id"])).sum()),
        },
        "cost_rider_by_hour": {
            "rows": int(len(cost_rider)),
            "hours_complete_0_23": True,
            "unique_rates": sorted(cost_rider["rider_cost_per_order"].astype(float).unique().tolist()),
        },
        "cost_sheet": cost_sheet,
    }

    # Fail loudly if any dimension key is duplicated
    for name, col in [
        ("customers", "customer_id"),
        ("stores", "store_id"),
        ("riders", "rider_id"),
        ("experiment_assignment", "customer_id"),
    ]:
        if profile[name]["rows"] != profile[name]["unique_keys"]:
            raise ValueError(f"Duplicate keys found in {name}.{col}")

    return profile


def run_pipeline(
    data_dir: Path = DATA_DIR,
    clean_dir: Path = CLEAN_DIR,
    audit_dir: Path = AUDIT_DIR,
    reports_dir: Path = REPORTS_DIR,
) -> dict[str, Any]:
    """Execute the full Day 1 cleaning pipeline and write artifacts."""
    validate_raw_files(data_dir)
    clean_dir.mkdir(parents=True, exist_ok=True)
    audit_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    tables = load_raw_tables(data_dir)
    raw = tables["orders"].copy()
    customers = tables["customers"].copy()
    stores = tables["stores"].copy()
    riders = tables["riders"].copy()
    exp = tables["exp"].copy()
    cost_rider = tables["cost_rider"].copy()

    raw_cols = list(raw.columns)
    raw_row_count = len(raw)

    # Strict boolean parsing for is_test
    is_test_map = {"True": True, "False": False, "true": True, "false": False}
    raw_is_test = raw["is_test"].map(is_test_map)
    if raw_is_test.isna().any():
        raise ValueError(f"Unexpected values in orders.is_test: {raw.loc[raw_is_test.isna(), 'is_test'].unique().tolist()}")

    # --- RAW / OVERLAPPING PROFILING (BEFORE ANY EXCLUSIONS) ---
    ts_ist, is_utc_z = parse_created_at_to_ist(raw["created_at"])
    valid_store_cities = set(stores["city"].unique())
    city_clean = canonicalize_city(raw["city"], valid_cities=valid_store_cities)

    # Cross-check source_system vs Z flag
    source_utc_crosstab = (
        pd.crosstab(raw["source_system"].fillna("MISSING"), is_utc_z)
        .rename(columns={False: "naive_ist", True: "utc_z"})
        .to_dict(orient="index")
    )
    app_with_z = int(((raw["source_system"] == "app") & is_utc_z).sum())
    legacy_without_z = int(((raw["source_system"] == "legacy_pos") & ~is_utc_z).sum())
    if app_with_z > 0 or legacy_without_z > 0:
        raise ValueError(
            f"source_system vs Z mismatch: app_with_z={app_with_z}, legacy_without_z={legacy_without_z}"
        )

    # Naive parsing comparison (what happens if Z is stripped/ignored?)
    naive_stripped = pd.to_datetime(
        raw["created_at"].str.replace("Z", "", regex=False).str.replace("T", " ", regex=False),
        format="ISO8601",
    )
    launch_naive = pd.Timestamp(LAUNCH_IST_STR)
    changed_date_raw = int((naive_stripped.dt.date != ts_ist.dt.date).sum())
    changed_night_raw = int(((naive_stripped.dt.hour < 4) != (ts_ist.dt.hour < 4)).sum())
    changed_launch_raw = int(((naive_stripped >= launch_naive) != (ts_ist >= LAUNCH_IST)).sum())

    # Raw overlapping issue counts
    raw_utc_z_count = int(is_utc_z.sum())
    raw_test_count = int(raw_is_test.sum())
    raw_refund_count = int((raw["status"] == "REFUNDED").sum())
    raw_cancelled_count = int((raw["status"] == "CANCELLED").sum())
    raw_delivered_count = int((raw["status"] == "DELIVERED").sum())
    raw_exact_dup_mask = raw.duplicated(subset=raw_cols, keep="first")
    raw_exact_dup_count = int(raw_exact_dup_mask.sum())
    raw_rep_oid_mask = raw.duplicated(subset=["order_id"], keep="first")
    raw_rep_oid_count = int(raw_rep_oid_mask.sum())
    raw_noncanonical_city_mask = raw["city"] != city_clean
    raw_noncanonical_city_count = int(raw_noncanonical_city_mask.sum())
    raw_city_whitespace_count = int((raw["city"] != raw["city"].str.strip()).sum())

    # Numeric/monetary/timing anomalies (raw overlapping)
    raw_neg_gmv = int((raw["gmv"] < 0).sum())
    raw_nonref_neg_gmv = int(((raw["status"] != "REFUNDED") & (raw["gmv"] < 0)).sum())
    raw_nonref_discount_gt_gmv = int(((raw["status"] != "REFUNDED") & (raw["discount"] > raw["gmv"])).sum())
    raw_nonref_test_discount_gt_gmv = int(
        ((raw["status"] != "REFUNDED") & raw_is_test & (raw["discount"] > raw["gmv"])).sum()
    )
    raw_nonref_nontest_discount_gt_gmv = int(
        ((raw["status"] != "REFUNDED") & (~raw_is_test) & (raw["discount"] > raw["gmv"])).sum()
    )
    raw_gmv_le_10_nonref = int(((raw["status"] != "REFUNDED") & (raw["gmv"] <= 10)).sum())
    raw_gmv_ge_3000 = int((raw["gmv"] >= 3000).sum())
    raw_deliv_min_null_on_delivered = int(
        ((raw["status"] == "DELIVERED") & raw["delivered_minutes"].isna()).sum()
    )
    raw_deliv_min_nonnull_on_nondelivered = int(
        ((raw["status"] != "DELIVERED") & raw["delivered_minutes"].notna()).sum()
    )
    raw_impossible_deliv_min = int((raw["delivered_minutes"].dropna() <= 0).sum())
    raw_impossible_prom_min = int((raw["promised_minutes"] <= 0).sum())

    # Join coverage & city mismatches on raw orders
    store_city_map = stores.set_index("store_id")["city"]
    rider_city_map = riders.set_index("rider_id")["city"]
    cust_city_map = customers.set_index("customer_id")["city"]
    raw_missing_cust = int((~raw["customer_id"].isin(customers["customer_id"])).sum())
    raw_missing_cust_nontest = int(((~raw_is_test) & (~raw["customer_id"].isin(customers["customer_id"]))).sum())
    raw_missing_store = int((~raw["store_id"].isin(stores["store_id"])).sum())
    raw_missing_rider = int((~raw["rider_id"].isin(riders["rider_id"])).sum())
    raw_missing_exp_nontest = int(((~raw_is_test) & (~raw["customer_id"].isin(exp["customer_id"]))).sum())
    raw_order_vs_store_city_mismatch = int((city_clean != raw["store_id"].map(store_city_map)).sum())
    raw_order_vs_rider_city_mismatch = int((city_clean != raw["rider_id"].map(rider_city_map)).sum())
    raw_order_vs_cust_city_mismatch_nontest = int(
        ((~raw_is_test) & (city_clean != raw["customer_id"].map(cust_city_map))).sum()
    )

    # Check raw city variant counts
    raw_city_variants = (
        raw.assign(city_clean=city_clean)
        .groupby(["city", "city_clean"], dropna=False)
        .size()
        .reset_index(name="raw_rows")
        .sort_values(["city_clean", "raw_rows"], ascending=[True, False])
        .to_dict(orient="records")
    )

    # Regression checks vs expected observed raw values
    observed_regression = {
        "raw_rows": raw_row_count,
        "raw_utc_z_rows": raw_utc_z_count,
        "raw_test_flag_rows": raw_test_count,
        "raw_refund_rows": raw_refund_count,
        "raw_exact_duplicate_rows": raw_exact_dup_count,
    }
    regression_status = {}
    for k, expected_val in REGRESSION_CHECKS.items():
        actual_val = observed_regression[k]
        regression_status[k] = {
            "expected": expected_val,
            "actual": actual_val,
            "matched": actual_val == expected_val,
        }
        if actual_val != expected_val:
            raise AssertionError(f"Regression check failed for {k}: expected {expected_val}, got {actual_val}")

    # --- SEQUENTIAL CLEANING PIPELINE ---
    audit_rows: list[dict[str, Any]] = []

    def add_audit(
        audit_type: str,
        step_order: int,
        issue: str,
        detection_rule: str,
        affected_count: int,
        rows_removed: int,
        rows_before: int,
        rows_after: int,
        fix_applied: str,
        sample_evidence: str,
        notes: str = "",
    ) -> None:
        audit_rows.append(
            {
                "audit_type": audit_type,
                "step_order": step_order,
                "issue": issue,
                "detection_rule": detection_rule,
                "affected_count": int(affected_count),
                "rows_removed": int(rows_removed),
                "rows_before": int(rows_before),
                "rows_after": int(rows_after),
                "fix_applied": fix_applied,
                "sample_evidence": sample_evidence,
                "notes": notes,
            }
        )

    # Build working dataframe with original row index for deterministic tie-breaking
    df = raw.copy()
    df["_raw_row_num"] = np.arange(len(df))
    df["is_test_bool"] = raw_is_test.astype(bool)
    df["is_utc_z"] = is_utc_z.astype(bool)
    df["created_at_raw"] = raw["created_at"]
    df["created_at_ist"] = ts_ist
    df["city_raw"] = raw["city"]
    df["city_clean"] = city_clean
    df["promo_code_clean"] = raw["promo_code"].fillna("")

    # Step 1: Canonicalize timestamps (UTC->IST) and city spellings (no rows removed)
    add_audit(
        "sequential", 1, "Raw ingestion", "Load orders.csv (all rows, read-only)",
        raw_row_count, 0, raw_row_count, raw_row_count,
        "Loaded with explicit string/float dtypes; no raw rows altered.",
        f"file=orders.csv, cols={len(raw_cols)}",
    )
    add_audit(
        "sequential", 2, "Mixed UTC/IST timestamps",
        "created_at ends with 'Z' (verified 100% legacy_pos; app is 100% naive IST)",
        raw_utc_z_count, 0, len(df), len(df),
        "Converted Z timestamps from UTC to Asia/Kolkata; localized naive app timestamps as Asia/Kolkata.",
        _safe_sample_ids(raw.loc[is_utc_z, "order_id"], 3),
        f"Vs naive parsing: {changed_date_raw:,} dates, {changed_night_raw:,} night flags, {changed_launch_raw:,} launch flags changed.",
    )
    add_audit(
        "sequential", 3, "Non-canonical city spellings & whitespace",
        "raw city != mapped stores.csv canonical city",
        raw_noncanonical_city_count, 0, len(df), len(df),
        "Trimmed spaces, lowercased, mapped aliases (BLR/Bangalore, Bombay, Gurgaon, Hyd) -> canonical store cities.",
        _safe_sample_ids(raw.loc[raw_noncanonical_city_mask, "city"], 5),
        f"Includes {raw_city_whitespace_count:,} trailing/leading whitespace rows; 0 mismatches vs stores/riders after fix.",
    )

    # Step 4: Remove exact raw duplicate rows (matching all 15 original columns)
    rows_before = len(df)
    exact_dup_sample = _safe_sample_ids(df.loc[df.duplicated(subset=raw_cols, keep="first"), "order_id"], 3)
    exact_dup_breakdown = (
        df.loc[df.duplicated(subset=raw_cols, keep="first")]
        .groupby(["status", "is_test_bool"]).size().to_dict()
    )
    df = df.drop_duplicates(subset=raw_cols, keep="first").copy()
    exact_removed = rows_before - len(df)
    add_audit(
        "sequential", 4, "Exact duplicate raw rows",
        "All 15 raw columns identical (keep='first')",
        exact_removed, exact_removed, rows_before, len(df),
        "Dropped exact redundant copies while preserving first occurrence.",
        exact_dup_sample,
        f"Matches raw regression check ({REGRESSION_CHECKS['raw_exact_duplicate_rows']:,}). Status breakdown: { {f'{k[0]}/test={k[1]}': int(v) for k, v in exact_dup_breakdown.items()} }",
    )

    # Step 5: Investigate conflicts among remaining repeated order_ids, then deduplicate canonically
    rep_mask = df.duplicated(subset=["order_id"], keep=False)
    rep_df = df.loc[rep_mask]
    business_cols = [
        "customer_id", "store_id", "rider_id", "city_clean", "created_at_ist",
        "status", "gmv", "discount", "delivery_fee", "promo_code_clean",
        "promised_minutes", "delivered_minutes", "is_test_bool",
    ]
    conflict_counts: dict[str, int] = {}
    if len(rep_df) > 0:
        for col in business_cols:
            n_conf = int(rep_df.groupby("order_id")[col].nunique(dropna=False).gt(1).sum())
            if n_conf > 0:
                conflict_counts[col] = n_conf
    if conflict_counts:
        raise ValueError(f"Unresolved business-field conflicts inside repeated order_id: {conflict_counts}")

    raw_diff_cols = {}
    if len(rep_df) > 0:
        for col in ["city_raw", "created_at_raw", "source_system"]:
            n_diff = int(rep_df.groupby("order_id")[col].nunique(dropna=False).gt(1).sum())
            if n_diff > 0:
                raw_diff_cols[col] = n_diff

    # Deterministic tie-break: prefer 'app' (IST canonical), then smallest _raw_row_num
    df["_src_priority"] = np.where(df["source_system"] == "app", 0, 1)
    df = df.sort_values(["order_id", "_src_priority", "_raw_row_num"], kind="mergesort")
    rows_before = len(df)
    canon_dup_mask = df.duplicated(subset=["order_id"], keep="first")
    canon_dup_sample = _safe_sample_ids(df.loc[canon_dup_mask, "order_id"], 3)
    canon_dup_breakdown = (
        df.loc[canon_dup_mask].groupby(["status", "is_test_bool"]).size().to_dict()
    )
    df = df.loc[~canon_dup_mask].copy()
    canon_removed = rows_before - len(df)
    total_dups_removed = exact_removed + canon_removed
    assert df["order_id"].is_unique, "order_id must be unique after canonical deduplication!"

    add_audit(
        "sequential", 5, "Representation duplicate order_ids (post-normalization)",
        "Same order_id after city + IST normalization; 0 conflicts on all 13 business columns (differed only in raw city spelling, UTC/IST string format, or source_system)",
        canon_removed, canon_removed, rows_before, len(df),
        "Kept 1 row per order_id (preferring source_system='app', then earliest raw row).",
        canon_dup_sample,
        f"Total duplicates removed (step 4 + 5) = {total_dups_removed:,} (exact={exact_removed:,} + canonical={canon_removed:,}). Raw differing cols: {raw_diff_cols}. Breakdown: { {f'{k[0]}/test={k[1]}': int(v) for k, v in canon_dup_breakdown.items()} }",
    )

    # Step 6: Separate and remove test orders (is_test == True)
    rows_before = len(df)
    test_mask = df["is_test_bool"]
    test_df = df.loc[test_mask].copy()
    df = df.loc[~test_mask].copy()
    test_removed = rows_before - len(df)
    add_audit(
        "sequential", 6, "Test orders (is_test=True)",
        "is_test == True (100% order_id prefix 'T', gmv=1.0, absent from customers & experiment_assignment)",
        test_removed, test_removed, rows_before, len(df),
        "Removed from analytical fact and archived separately to data/clean/orders_test.csv.",
        _safe_sample_ids(test_df["order_id"], 3),
        f"Raw test rows were {raw_test_count:,}; {raw_test_count - test_removed} were duplicate copies already removed in steps 4-5.",
    )

    # Verify post-test removal invariants
    assert (df["order_id"].str.startswith("O")).all(), "Unexpected non-'O' order_id after test removal"
    assert (df.loc[df["status"] != "REFUNDED", "discount"] <= df.loc[df["status"] != "REFUNDED", "gmv"]).all(), (
        "Non-test order has discount > gmv!"
    )
    assert df["customer_id"].isin(customers["customer_id"]).all(), "Non-test order missing customer_id!"
    assert df["customer_id"].isin(exp["customer_id"]).all(), "Non-test order missing experiment assignment!"

    # Step 7: Separate refund rows BEFORE filtering to DELIVERED
    rows_before = len(df)
    refund_mask = df["status"] == "REFUNDED"
    refunds_df = df.loc[refund_mask].copy()
    df = df.loc[~refund_mask].copy()
    refunds_separated = rows_before - len(df)

    # Strip terminal -R suffix from refund IDs only
    refunds_df["parent_order_id"] = strip_terminal_refund_suffix(
        refunds_df["order_id"], pd.Series(True, index=refunds_df.index)
    )
    if (refunds_df["gmv"] >= 0).any():
        raise ValueError("Found non-negative gmv on a REFUNDED row!")
    refunds_df["refund_amount"] = (-refunds_df["gmv"]).round(2)
    refunds_df["refund_created_at_ist"] = refunds_df["created_at_ist"]

    # Validate refunds against non-refund, non-test parent universe
    parent_lookup = df.set_index("order_id")
    refunds_df["parent_exists"] = refunds_df["parent_order_id"].isin(parent_lookup.index)
    unmatched_refunds = int((~refunds_df["parent_exists"]).sum())
    refunds_df["parent_status"] = refunds_df["parent_order_id"].map(parent_lookup["status"])
    refunds_df["parent_gmv"] = refunds_df["parent_order_id"].map(parent_lookup["gmv"])
    refunds_df["parent_created_at_ist"] = refunds_df["parent_order_id"].map(parent_lookup["created_at_ist"])
    refunds_df["parent_city"] = refunds_df["parent_order_id"].map(parent_lookup["city_clean"])

    refunds_excluded_parent = int((refunds_df["parent_status"] != "DELIVERED").sum())
    refund_ts_lag_minutes = (
        (refunds_df["refund_created_at_ist"] - refunds_df["parent_created_at_ist"]).dt.total_seconds() / 60.0
    )
    refund_flipped_date = int((refunds_df["refund_created_at_ist"].dt.date != refunds_df["parent_created_at_ist"].dt.date).sum())
    refund_flipped_night = int(
        (classify_is_night(refunds_df["refund_created_at_ist"]) != classify_is_night(refunds_df["parent_created_at_ist"])).sum()
    )
    refund_city_mismatch = int((refunds_df["city_clean"] != refunds_df["parent_city"]).sum())

    if unmatched_refunds > 0:
        raise ValueError(f"Found {unmatched_refunds} unmatched refund rows!")
    if refunds_excluded_parent > 0:
        raise ValueError(f"Found {refunds_excluded_parent} refunds attached to non-DELIVERED parents!")

    # Aggregate positive refund amounts by parent_order_id (safe even if multiple partial refunds existed)
    ref_agg = (
        refunds_df.groupby("parent_order_id", as_index=False)
        .agg(refund_amount=("refund_amount", "sum"), refund_count=("order_id", "count"))
    )
    ref_agg["refund_amount"] = ref_agg["refund_amount"].round(2)
    ref_agg_check = ref_agg.merge(
        df[["order_id", "gmv"]], left_on="parent_order_id", right_on="order_id", how="left"
    )
    over_refunds = int((ref_agg_check["refund_amount"] > ref_agg_check["gmv"] + 0.01).sum())
    multi_refund_parents = int((ref_agg_check["refund_count"] > 1).sum())
    if over_refunds > 0:
        raise ValueError(f"Found {over_refunds} over-refunded orders after canonical dedup!")

    add_audit(
        "sequential", 7, "Refund event rows (status='REFUNDED')",
        "status == 'REFUNDED' (negative gmv, terminal '-R' suffix on order_id)",
        refunds_separated, refunds_separated, rows_before, len(df),
        "Preserved in data/clean/orders_refunds.csv, stripped terminal '-R', aggregated positive amounts by parent, left-joined once onto parent DELIVERED orders using parent IST timestamp and city.",
        _safe_sample_ids(refunds_df["order_id"], 3),
        f"Unmatched={unmatched_refunds}, excluded_parents={refunds_excluded_parent}, multi_refund_parents={multi_refund_parents}, over_refunds={over_refunds}. Refund lag={refund_ts_lag_minutes.median():.0f} min; using refund timestamp instead of parent would flip {refund_flipped_date:,} dates and {refund_flipped_night:,} night flags.",
    )

    # Step 8: Separate cancelled orders
    rows_before = len(df)
    cancelled_mask = df["status"] == "CANCELLED"
    cancelled_df = df.loc[cancelled_mask].copy()
    df = df.loc[~cancelled_mask].copy()
    cancelled_removed = rows_before - len(df)
    assert (df["status"] == "DELIVERED").all(), "Expected only DELIVERED rows remaining!"
    assert df["delivered_minutes"].notna().all(), "Null delivered_minutes on DELIVERED order!"
    add_audit(
        "sequential", 8, "Cancelled orders (status='CANCELLED')",
        "status == 'CANCELLED' (no delivered_minutes)",
        cancelled_removed, cancelled_removed, rows_before, len(df),
        "Separated and archived to data/clean/orders_cancelled.csv before building delivered-order fact.",
        _safe_sample_ids(cancelled_df["order_id"], 3),
    )

    # Step 9: Left-join aggregated refunds onto DELIVERED orders ONCE (invariant check!)
    rows_before_join = len(df)
    gmv_before_join = float(df["gmv"].sum())
    refund_total_source = float(ref_agg["refund_amount"].sum())

    fact = df.merge(
        ref_agg,
        left_on="order_id",
        right_on="parent_order_id",
        how="left",
        validate="one_to_one",
    )
    fact = fact.drop(columns=["parent_order_id"])
    fact["refund_amount"] = fact["refund_amount"].fillna(0.0).round(2)
    fact["refund_count"] = fact["refund_count"].fillna(0).astype(int)
    fact["has_refund"] = fact["refund_count"] > 0

    rows_after_join = len(fact)
    gmv_after_join = float(fact["gmv"].sum())
    refund_total_joined = float(fact["refund_amount"].sum())
    assert rows_before_join == rows_after_join, "Refund join changed row count!"
    assert abs(gmv_before_join - gmv_after_join) < 0.01, "Refund join changed GMV!"
    assert abs(refund_total_source - refund_total_joined) < 0.01, "Refund join dropped or duplicated refund rupees!"

    add_audit(
        "sequential", 9, "Left-join aggregated refunds to delivered fact",
        "1:1 left join on order_id == parent_order_id",
        int(fact["has_refund"].sum()), 0, rows_before_join, rows_after_join,
        "Added refund_amount (>=0), refund_count, has_refund. Verified 0 row inflation, 0 GMV drift, exact refund conservation.",
        _safe_sample_ids(fact.loc[fact["has_refund"], "order_id"], 3),
        f"Total refunded GMV conserved: INR {refund_total_joined:,.2f} across {int(fact['has_refund'].sum()):,} orders.",
    )

    # --- DERIVED FIELDS & ENRICHMENT ---
    fact["net_gmv"] = (fact["gmv"] - fact["refund_amount"]).round(2)
    fact["is_night"] = classify_is_night(fact["created_at_ist"])
    fact["is_post_launch"] = classify_is_post_launch(fact["created_at_ist"])
    fact["hour_ist"] = fact["created_at_ist"].dt.hour.astype(int)
    fact["hour_band"] = classify_hour_band(fact["hour_ist"])
    fact["order_date_ist"] = fact["created_at_ist"].dt.strftime("%Y-%m-%d")

    week_origin = pd.Timestamp(WEEK_START_DATE, tz="Asia/Kolkata")
    fact["week_number"] = (((fact["created_at_ist"] - week_origin).dt.days) // 7 + 1).astype(int)
    fact["launch_week"] = np.where(fact["is_post_launch"], fact["week_number"] - 8, pd.NA)

    fact["is_on_time"] = fact["delivered_minutes"] <= fact["promised_minutes"]
    fact["city"] = fact["city_clean"]
    fact["is_test"] = False
    fact["promo_code"] = fact["promo_code"].replace("", pd.NA)

    # Verify timezone conversion impact on final delivered orders (clean view)
    fact_naive_stripped = pd.to_datetime(
        fact["created_at_raw"].str.replace("Z", "", regex=False).str.replace("T", " ", regex=False),
        format="ISO8601",
    )
    changed_date_fact = int((fact_naive_stripped.dt.date != fact["created_at_ist"].dt.date).sum())
    changed_night_fact = int(((fact_naive_stripped.dt.hour < 4) != fact["is_night"]).sum())
    changed_launch_fact = int(((fact_naive_stripped >= launch_naive) != fact["is_post_launch"]).sum())

    # Enrich with store_night_enabled & verify 0 night orders in non-night-enabled stores
    fact = fact.merge(
        stores[["store_id", "night_enabled"]].rename(columns={"night_enabled": "store_night_enabled"}),
        on="store_id",
        how="left",
        validate="many_to_one",
    )
    assert fact["store_night_enabled"].notna().all()
    night_in_disabled_store = int((fact["is_night"] & ~fact["store_night_enabled"]).sum())
    pre_launch_night = int((fact["is_night"] & ~fact["is_post_launch"]).sum())

    # Verify city alignment across stores and riders on clean fact
    assert (fact["city"] == fact["store_id"].map(store_city_map)).all()
    assert (fact["city"] == fact["rider_id"].map(rider_city_map)).all()
    assert (fact["city"] == fact["customer_id"].map(cust_city_map)).all()

    # Format timestamps cleanly (ISO with +05:30 offset and naive IST for MySQL DATETIME)
    fact["created_at_ist_iso"] = fact["created_at_ist"].dt.strftime("%Y-%m-%dT%H:%M:%S+05:30")
    fact["created_at_ist_str"] = fact["created_at_ist"].dt.strftime("%Y-%m-%d %H:%M:%S")
    fact["source_system_kept"] = fact["source_system"]

    # Sort deterministically and select final schema columns
    fact_cols = [
        "order_id",
        "customer_id",
        "store_id",
        "rider_id",
        "city",
        "city_raw",
        "store_night_enabled",
        "created_at_ist_str",
        "created_at_ist_iso",
        "created_at_raw",
        "source_system_kept",
        "is_utc_z",
        "order_date_ist",
        "hour_ist",
        "hour_band",
        "week_number",
        "launch_week",
        "is_night",
        "is_post_launch",
        "status",
        "gmv",
        "discount",
        "delivery_fee",
        "promo_code",
        "promised_minutes",
        "delivered_minutes",
        "is_on_time",
        "refund_amount",
        "refund_count",
        "has_refund",
        "net_gmv",
        "is_test",
    ]
    fact_out = fact[fact_cols].sort_values(["created_at_ist_str", "order_id"]).reset_index(drop=True)
    assert fact_out["order_id"].is_unique
    assert fact_out["week_number"].between(1, 16).all()

    # Add overlapping issue audit rows for clear separation from sequential removals
    overlapping_issues = [
        ("Raw UTC ('Z') timestamps", "created_at ends with 'Z' (legacy_pos)", raw_utc_z_count,
         f"100% legacy_pos; flips {changed_date_raw:,} dates, {changed_night_raw:,} night flags, {changed_launch_raw:,} launch flags on raw rows vs naive parsing."),
        ("Non-canonical city spellings", "raw city != canonical stores.csv city", raw_noncanonical_city_count,
         f"Includes {raw_city_whitespace_count:,} leading/trailing whitespace variants; mapped BLR/Bangalore, Bombay, Gurgaon, Hyd."),
        ("Exact duplicate raw rows", "All 15 raw columns identical (keep='first')", raw_exact_dup_count,
         "Matches expected regression check of 1,133 excess exact copies."),
        ("All repeated order_ids (raw)", "Duplicate order_id across raw file (keep='first')", raw_rep_oid_count,
         f"1,133 exact + {canon_removed:,} representation duplicates (post-normalization conflicts=0)."),
        ("Test orders (is_test=True)", "is_test == True (prefix 'T', gmv=1.0)", raw_test_count,
         f"Exact match to {raw_missing_cust:,} rows absent from customers.csv & experiment_assignment.csv."),
        ("Refund rows (status='REFUNDED')", "status == 'REFUNDED', negative gmv, '-R' suffix", raw_refund_count,
         f"Unique after dedup: {refunds_separated:,} (81 representation + 42 exact dups removed before aggregation to avoid 51 bogus over-refunds!)."),
        ("Cancelled orders (status='CANCELLED')", "status == 'CANCELLED', null delivered_minutes", raw_cancelled_count,
         f"Unique non-test after dedup: {cancelled_removed:,}."),
        ("Raw discount > gmv (non-refund)", "status != 'REFUNDED' and discount > gmv", raw_nonref_discount_gt_gmv,
         f"100% are test orders ({raw_nonref_test_discount_gt_gmv:,} test, {raw_nonref_nontest_discount_gt_gmv:,} non-test)."),
        ("Raw gmv <= 10 (non-refund)", "status != 'REFUNDED' and gmv <= 10", raw_gmv_le_10_nonref,
         "100% correspond to is_test=True (gmv=1.0)."),
        ("Raw gmv >= 3,000", "gmv >= 3000 (upper tail check)", raw_gmv_ge_3000,
         "Retained as plausible large grocery baskets; inspect in Day 2 sensitivity if desired."),
        ("Missing customer_id join (raw)", "customer_id not in customers.csv", raw_missing_cust,
         f"100% test orders ({raw_missing_cust_nontest} non-test missing)."),
        ("Order vs customer city mismatch (raw, non-test)", "city_clean != customer.city", raw_order_vs_cust_city_mismatch_nontest,
         "0 mismatches after canonicalization."),
        ("Order vs store city mismatch (raw)", "city_clean != store.city", raw_order_vs_store_city_mismatch,
         "0 mismatches after canonicalization."),
        ("Order vs rider city mismatch (raw)", "city_clean != rider.city", raw_order_vs_rider_city_mismatch,
         "0 mismatches after canonicalization."),
        ("Null delivered_minutes on DELIVERED", "status=='DELIVERED' & delivered_minutes is null", raw_deliv_min_null_on_delivered,
         "0 missing delivery times on delivered orders."),
        ("Impossible delivered_minutes <= 0", "delivered_minutes <= 0", raw_impossible_deliv_min,
         "0 impossible delivery durations."),
        ("Impossible promised_minutes <= 0", "promised_minutes <= 0", raw_impossible_prom_min,
         "0 impossible promised durations."),
        ("Over-refunds after canonical dedup", "aggregated refund_amount > parent gmv + 0.01", over_refunds,
         "0 over-refunds once the 123 duplicate refund rows are removed (naive exact-dedup leaves 81 dup refunds -> 51 false over-refunds)."),
    ]
    for idx, (issue, rule, count, note) in enumerate(overlapping_issues, start=1):
        add_audit(
            "overlapping_raw_check", idx, issue, rule, count, 0, raw_row_count, raw_row_count,
            "Diagnostic check only (may overlap other raw flags; see sequential rows for actual removals).",
            "", note,
        )

    audit_df = pd.DataFrame(audit_rows)

    # --- BUILD WALKTHROUGH EXAMPLES (REAL ROWS) ---
    # 1. Real midnight UTC->IST conversion crossing launch boundary + city alias
    mid_candidates = fact_out[
        (fact_out["source_system_kept"] == "legacy_pos")
        & (fact_out["is_post_launch"])
        & (fact_out["is_night"])
        & (fact_out["created_at_raw"].str.startswith("2026-09-27T"))
        & (fact_out["city_raw"] != fact_out["city"])
    ].sort_values("order_id")
    mid_row = mid_candidates.iloc[0]
    walkthrough_midnight = {
        "order_id": str(mid_row["order_id"]),
        "city_raw": str(mid_row["city_raw"]),
        "city_clean": str(mid_row["city"]),
        "source_system": str(mid_row["source_system_kept"]),
        "created_at_raw": str(mid_row["created_at_raw"]),
        "created_at_ist_iso": str(mid_row["created_at_ist_iso"]),
        "gmv": float(mid_row["gmv"]),
        "discount": float(mid_row["discount"]),
        "delivery_fee": float(mid_row["delivery_fee"]),
        "is_night_naive": bool(pd.Timestamp(mid_row["created_at_raw"].replace("Z", "")).hour < 4),
        "is_night_ist": bool(mid_row["is_night"]),
        "is_post_launch_naive": bool(pd.Timestamp(mid_row["created_at_raw"].replace("Z", "")) >= launch_naive),
        "is_post_launch_ist": bool(mid_row["is_post_launch"]),
    }

    # 2. Real refund flipping night->day if refund timestamp were used
    ref_walk_cand = refunds_df[
        (classify_is_night(refunds_df["parent_created_at_ist"]))
        & (~classify_is_night(refunds_df["refund_created_at_ist"]))
        & (refunds_df["parent_created_at_ist"] >= LAUNCH_IST)
    ].sort_values("order_id").iloc[0]
    walkthrough_refund = {
        "refund_order_id": str(ref_walk_cand["order_id"]),
        "parent_order_id": str(ref_walk_cand["parent_order_id"]),
        "city": str(ref_walk_cand["city_clean"]),
        "refund_created_at_ist": str(ref_walk_cand["refund_created_at_ist"]),
        "parent_created_at_ist": str(ref_walk_cand["parent_created_at_ist"]),
        "refund_row_gmv": float(ref_walk_cand["gmv"]),
        "refund_amount_positive": float(ref_walk_cand["refund_amount"]),
        "parent_gmv": float(ref_walk_cand["parent_gmv"]),
        "net_gmv": round(float(ref_walk_cand["parent_gmv"] - ref_walk_cand["refund_amount"]), 2),
        "lag_minutes": float((ref_walk_cand["refund_created_at_ist"] - ref_walk_cand["parent_created_at_ist"]).total_seconds() / 60.0),
    }

    # --- SAVE CLEANED LOCAL ARTIFACTS (GITIGNORED) ---
    fact_out.to_csv(clean_dir / "fact_delivered_orders.csv", index=False)

    refund_save_cols = [
        "order_id", "parent_order_id", "customer_id", "store_id", "rider_id",
        "city_clean", "created_at_raw", "source_system", "is_utc_z",
        "refund_amount", "parent_gmv", "parent_status",
    ]
    refunds_out = refunds_df[refund_save_cols].copy()
    refunds_out["refund_created_at_ist_str"] = refunds_df["refund_created_at_ist"].dt.strftime("%Y-%m-%d %H:%M:%S")
    refunds_out["parent_created_at_ist_str"] = refunds_df["parent_created_at_ist"].dt.strftime("%Y-%m-%d %H:%M:%S")
    refunds_out.to_csv(clean_dir / "orders_refunds.csv", index=False)

    cancelled_save_cols = [
        "order_id", "customer_id", "store_id", "rider_id", "city_clean",
        "created_at_raw", "source_system", "is_utc_z", "gmv", "discount",
        "delivery_fee", "promo_code", "promised_minutes",
    ]
    cancelled_out = cancelled_df[cancelled_save_cols].copy()
    cancelled_out["created_at_ist_str"] = cancelled_df["created_at_ist"].dt.strftime("%Y-%m-%d %H:%M:%S")
    cancelled_out.to_csv(clean_dir / "orders_cancelled.csv", index=False)

    test_out = test_df[["order_id", "customer_id", "store_id", "rider_id", "city_clean", "status", "gmv", "discount", "delivery_fee", "promo_code", "created_at_raw", "source_system"]].copy()
    test_out.to_csv(clean_dir / "orders_test.csv", index=False)

    # Save cleaned dimension CSVs
    customers.to_csv(clean_dir / "dim_customers.csv", index=False)
    stores.to_csv(clean_dir / "dim_stores.csv", index=False)
    riders.to_csv(clean_dir / "dim_riders.csv", index=False)
    exp.to_csv(clean_dir / "dim_experiment_assignment.csv", index=False)
    cost_rider.to_csv(clean_dir / "dim_cost_rider_by_hour.csv", index=False)

    # --- SAVE AUDIT CSVs & JSON PROFILE ---
    audit_df.to_csv(audit_dir / "cleaning_audit.csv", index=False)
    audit_df.to_csv(reports_dir / "cleaning_audit.csv", index=False)

    summary = {
        "random_seed": RANDOM_SEED,
        "data_dir_name": data_dir.name,
        "launch_ist": LAUNCH_IST_STR,
        "week_start_date": WEEK_START_DATE,
        "regression_checks": regression_status,
        "row_counts": {
            "raw_orders": raw_row_count,
            "after_exact_dedup": raw_row_count - exact_removed,
            "exact_duplicates_removed": exact_removed,
            "canonical_duplicates_removed": canon_removed,
            "total_duplicates_removed": total_dups_removed,
            "test_orders_removed": test_removed,
            "refund_rows_separated": refunds_separated,
            "cancelled_orders_separated": cancelled_removed,
            "final_delivered_fact_rows": int(len(fact_out)),
            "final_post_launch_delivered": int(fact_out["is_post_launch"].sum()),
            "final_post_launch_night": int((fact_out["is_post_launch"] & fact_out["is_night"]).sum()),
            "final_post_launch_day": int((fact_out["is_post_launch"] & ~fact_out["is_night"]).sum()),
            "final_pre_launch_delivered": int((~fact_out["is_post_launch"]).sum()),
            "pre_launch_night_orders": pre_launch_night,
            "night_orders_in_disabled_stores": night_in_disabled_store,
        },
        "duplicate_investigation": {
            "raw_exact_duplicates": exact_removed,
            "raw_repeated_order_ids": raw_rep_oid_count,
            "representation_duplicates_after_exact": canon_removed,
            "business_field_conflicts": conflict_counts,
            "raw_columns_differing_in_nonexact_dups": raw_diff_cols,
            "exact_dup_status_breakdown": {f"{k[0]}/test={k[1]}": int(v) for k, v in exact_dup_breakdown.items()},
            "canonical_dup_status_breakdown": {f"{k[0]}/test={k[1]}": int(v) for k, v in canon_dup_breakdown.items()},
        },
        "timezone_audit": {
            "source_system_vs_utc_z": source_utc_crosstab,
            "raw_utc_z_rows": raw_utc_z_count,
            "raw_naive_ist_rows": raw_row_count - raw_utc_z_count,
            "raw_changed_calendar_dates_vs_naive": changed_date_raw,
            "raw_changed_night_flags_vs_naive": changed_night_raw,
            "raw_changed_launch_flags_vs_naive": changed_launch_raw,
            "fact_changed_calendar_dates_vs_naive": changed_date_fact,
            "fact_changed_night_flags_vs_naive": changed_night_fact,
            "fact_changed_launch_flags_vs_naive": changed_launch_fact,
            "fact_min_ist": str(fact_out["created_at_ist_iso"].min()),
            "fact_max_ist": str(fact_out["created_at_ist_iso"].max()),
        },
        "refund_audit": {
            "raw_refund_rows": raw_refund_count,
            "deduped_refund_rows": refunds_separated,
            "unique_refund_parents": int(len(ref_agg)),
            "unmatched_refunds": unmatched_refunds,
            "excluded_parents_non_delivered": refunds_excluded_parent,
            "multi_refund_parents": multi_refund_parents,
            "over_refunds": over_refunds,
            "refund_lag_minutes_median": float(refund_ts_lag_minutes.median()),
            "refund_flipped_dates_if_own_ts": refund_flipped_date,
            "refund_flipped_night_if_own_ts": refund_flipped_night,
            "refund_city_mismatches_vs_parent": refund_city_mismatch,
            "total_refund_inr": round(refund_total_joined, 2),
        },
        "financial_conservation": {
            "fact_gross_gmv_inr": round(gmv_after_join, 2),
            "fact_total_refunds_inr": round(refund_total_joined, 2),
            "fact_net_gmv_inr": round(float(fact_out["net_gmv"].sum()), 2),
            "gmv_drift_on_refund_join": round(abs(gmv_before_join - gmv_after_join), 6),
            "refund_drift_on_join": round(abs(refund_total_source - refund_total_joined), 6),
        },
        "city_variants": raw_city_variants,
        "dimensions": _profile_dimensions(tables),
        "walkthrough_midnight": walkthrough_midnight,
        "walkthrough_refund": walkthrough_refund,
    }

    with open(reports_dir / "data_profile.json", "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)

    _write_markdown_report(summary, audit_df, reports_dir / "day1_data_quality_audit.md")
    return summary


def _write_markdown_report(summary: dict[str, Any], audit_df: pd.DataFrame, out_path: Path) -> None:
    rc = summary["row_counts"]
    tz = summary["timezone_audit"]
    rf = summary["refund_audit"]
    di = summary["duplicate_investigation"]
    wm = summary["walkthrough_midnight"]
    wr = summary["walkthrough_refund"]
    fc = summary["financial_conservation"]

    seq = audit_df[audit_df["audit_type"] == "sequential"]
    ovl = audit_df[audit_df["audit_type"] == "overlapping_raw_check"]

    lines = [
        "# Day 1 Data Quality & Cleaning Audit",
        "",
        "## 1. Executive Summary",
        "",
        f"- **Raw order rows ingested:** `{rc['raw_orders']:,}`",
        f"- **Final delivered fact rows (all 16 weeks):** `{rc['final_delivered_fact_rows']:,}` (one row per delivered `order_id`)",
        f"- **Post-launch delivered orders (≥ 2026-09-28 00:00 IST):** `{rc['final_post_launch_delivered']:,}` "
        f"(`{rc['final_post_launch_night']:,}` night `[00:00, 04:00)` IST + `{rc['final_post_launch_day']:,}` day)",
        f"- **Pre-launch delivered orders:** `{rc['final_pre_launch_delivered']:,}` (`{rc['pre_launch_night_orders']}` night orders)",
        f"- **Night deliveries in non-night-enabled stores:** `{rc['night_orders_in_disabled_stores']}`",
        f"- **Gross GMV (all 16 weeks, delivered):** ₹`{fc['fact_gross_gmv_inr']:,.2f}` | "
        f"**Refunds joined:** ₹`{fc['fact_total_refunds_inr']:,.2f}` | "
        f"**Net GMV:** ₹`{fc['fact_net_gmv_inr']:,.2f}`",
        f"- **Date coverage (IST, delivered):** `{tz['fact_min_ist']}` to `{tz['fact_max_ist']}`",
        "",
        "## 2. Raw Regression Checks",
        "",
        "| Check | Expected | Actual | Match |",
        "|---|---:|---:|:---:|",
    ]
    for k, v in summary["regression_checks"].items():
        lines.append(f"| `{k}` | {v['expected']:,} | {v['actual']:,} | {'PASS' if v['matched'] else 'FAIL'} |")

    lines += [
        "",
        "## 3. Critical Discovery: Exact Duplicates (1,133) vs Canonical Duplicates (3,702)",
        "",
        "A naive `df.drop_duplicates()` removes only **`1,133`** rows. Checking `order_id` uniqueness revealed "
        f"**`{di['representation_duplicates_after_exact']:,}` additional repeated `order_id` rows** "
        f"(total **`{rc['total_duplicates_removed']:,}`** duplicate rows across raw `orders.csv`).",
        "",
        "- **Root cause:** Duplicates were injected *before* city-spelling aliases and UTC/IST `source_system` representation varied. "
        "Across all 2,569 non-exact repeated `order_id` pairs, **only raw `city`, `created_at` string format, and `source_system` differed**; "
        "**0 conflicts** existed on any business field (`customer_id`, `store_id`, `rider_id`, canonical city, IST timestamp, `status`, `gmv`, `discount`, `delivery_fee`, `promo_code`, `promised_minutes`, `delivered_minutes`, `is_test`).",
        "- **Why this matters critically:** Leaving the 2,569 representation duplicates in would inflate delivered orders by **2,413** and leave **81 duplicate refund rows** — creating **51 false over-refunds** where refunded rupees exceed parent GMV!",
        "- **Exact breakdown of removed duplicates:**",
        f"  - Exact raw duplicates (step 4): `{di['exact_dup_status_breakdown']}`",
        f"  - Representation duplicates (step 5): `{di['canonical_dup_status_breakdown']}`",
        "",
        "## 4. Sequential Cleaning Waterfall (Non-Overlapping Removals)",
        "",
        "| Step | Issue | Rows Before | Affected | Removed | Rows After | Fix Applied |",
        "|---:|---|---:|---:|---:|---:|---|",
    ]
    for _, r in seq.iterrows():
        lines.append(
            f"| {r['step_order']} | {r['issue']} | {r['rows_before']:,} | {r['affected_count']:,} | "
            f"{r['rows_removed']:,} | {r['rows_after']:,} | {r['fix_applied']} |"
        )

    lines += [
        "",
        "## 5. Overlapping Raw Diagnostic Checks (Do Not Sum)",
        "",
        "| # | Check | Affected Raw Rows | Notes |",
        "|---:|---|---:|---|",
    ]
    for _, r in ovl.iterrows():
        lines.append(f"| {r['step_order']} | {r['issue']} | {r['affected_count']:,} | {r['notes']} |")

    lines += [
        "",
        "## 6. Timezone Conversion Audit (UTC vs IST)",
        "",
        f"- Raw timestamps stamped in UTC (`...Z`): **`{tz['raw_utc_z_rows']:,}`** (100% `legacy_pos`)",
        f"- Raw naive IST timestamps: **`{tz['raw_naive_ist_rows']:,}`** (100% `app`)",
        "- **Impact of naive parsing (ignoring `Z`) vs proper UTC → `Asia/Kolkata` conversion:**",
        f"  - All raw rows: **{tz['raw_changed_calendar_dates_vs_naive']:,}** calendar dates changed, "
        f"**{tz['raw_changed_night_flags_vs_naive']:,}** night `[00:00, 04:00)` flags flipped, "
        f"**{tz['raw_changed_launch_flags_vs_naive']:,}** launch-eligibility flags flipped.",
        f"  - Final delivered fact: **{tz['fact_changed_calendar_dates_vs_naive']:,}** dates changed, "
        f"**{tz['fact_changed_night_flags_vs_naive']:,}** night flags flipped, "
        f"**{tz['fact_changed_launch_flags_vs_naive']:,}** launch-eligibility flags flipped.",
        "",
        "## 7. City Normalization Audit",
        "",
        "| Raw City | Canonical City | Raw Rows |",
        "|---|---|---:|",
    ]
    for row in summary["city_variants"]:
        lines.append(f"| `{row['city']}` | `{row['city_clean']}` | {row['raw_rows']:,} |")

    lines += [
        "",
        "## 8. Refund Linkage Audit",
        "",
        f"- Raw refund rows: `{rf['raw_refund_rows']:,}` → after exact + canonical dedup: **`{rf['deduped_refund_rows']:,}`**",
        f"- Unique parent orders refunded: **`{rf['unique_refund_parents']:,}`**",
        f"- Unmatched refunds: `{rf['unmatched_refunds']}` | Excluded (non-delivered/test) parents: `{rf['excluded_parents_non_delivered']}`",
        f"- Multi-refund parents (after dedup): `{rf['multi_refund_parents']}` | Over-refunds: `{rf['over_refunds']}`",
        f"- City mismatches (refund vs parent): `{rf['refund_city_mismatches_vs_parent']}`",
        f"- Refund timestamp lag vs parent: **{rf['refund_lag_minutes_median']:.0f} minutes (+6 hours)**",
        f"- If refund's own timestamp were used instead of parent's: **{rf['refund_flipped_dates_if_own_ts']:,}** dates and **{rf['refund_flipped_night_if_own_ts']:,}** night classifications would be wrong.",
        f"- Conservation check: GMV drift = `₹{fc['gmv_drift_on_refund_join']:.6f}`, refund drift = `₹{fc['refund_drift_on_join']:.6f}`.",
        "",
        "## 9. Worked Walkthroughs (Real Dataset Rows)",
        "",
        "### A. Midnight UTC → IST Conversion (Crosses Launch & City Alias)",
        f"- **Order ID:** `{wm['order_id']}` (`{wm['source_system']}`)",
        f"- **City:** `{wm['city_raw']}` → `{wm['city_clean']}`",
        f"- **Raw timestamp:** `{wm['created_at_raw']}` (UTC)",
        f"- **Converted IST:** `{wm['created_at_ist_iso']}` (+05:30)",
        f"- **Effect:** Under naive parsing it looks like **pre-launch day** (`is_night={wm['is_night_naive']}`, `is_post_launch={wm['is_post_launch_naive']}`). "
        f"After converting to IST it is **post-launch night** (`is_night={wm['is_night_ist']}`, `is_post_launch={wm['is_post_launch_ist']}`).",
        f"- **Order value:** GMV ₹{wm['gmv']:.2f}, discount ₹{wm['discount']:.2f}, delivery fee ₹{wm['delivery_fee']:.2f}.",
        "",
        "### B. Refund Event Linkage (Night → Day Flip Prevented)",
        f"- **Refund row ID:** `{wr['refund_order_id']}` → stripped terminal `-R` → parent **`{wr['parent_order_id']}`** ({wr['city']})",
        f"- **Refund row timestamp:** `{wr['refund_created_at_ist']}` (daytime, +{wr['lag_minutes']:.0f} min after order)",
        f"- **Parent order timestamp:** `{wr['parent_created_at_ist']}` (**night** `[00:00, 04:00)` IST)",
        f"- **Amounts:** Refund row GMV = ₹{wr['refund_row_gmv']:.2f} → positive refund = ₹{wr['refund_amount_positive']:.2f}; "
        f"parent GMV = ₹{wr['parent_gmv']:.2f} → net GMV = **₹{wr['net_gmv']:.2f}**.",
        "- **Why it matters:** Attributing the refund to the refund row's own timestamp would misclassify a **night** refund as a **day** refund.",
        "",
        "## 10. Dimension & Cost File Readiness",
        "",
        f"- `customers.csv`: `{summary['dimensions']['customers']['rows']:,}` rows, unique PK, 0 nulls, signups `{summary['dimensions']['customers']['signup_date_min']}` to `{summary['dimensions']['customers']['signup_date_max']}`.",
        f"- `stores.csv`: `{summary['dimensions']['stores']['rows']}` stores (`{summary['dimensions']['stores']['night_enabled_total']}` night-enabled = 4 per city).",
        f"- `riders.csv`: `{summary['dimensions']['riders']['rows']}` riders (60 per city), unique PK, 0 nulls.",
        f"- `experiment_assignment.csv`: `{summary['dimensions']['experiment_assignment']['rows']:,}` rows (`{summary['dimensions']['experiment_assignment']['groups']}`), all assigned `2026-09-28`, 1:1 with `customers.csv`.",
        f"- `cost_rider_by_hour.csv`: 24 complete hours (0–23), rates `{summary['dimensions']['cost_rider_by_hour']['unique_rates']}`.",
        f"- `cost_sheet.json`: gross margin `22%`, packaging `₹7.0/order`, night store cost `₹2,300/store-night`.",
        "",
    ]
    out_path.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    result = run_pipeline()
    print(
        f"Day 1 cleaning complete: {result['row_counts']['raw_orders']:,} raw -> "
        f"{result['row_counts']['final_delivered_fact_rows']:,} delivered fact rows "
        f"(total dups removed={result['row_counts']['total_duplicates_removed']:,}: "
        f"exact={result['row_counts']['exact_duplicates_removed']:,} + "
        f"canonical={result['row_counts']['canonical_duplicates_removed']:,})."
    )
