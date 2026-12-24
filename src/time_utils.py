"""Timestamp parsing, timezone conversion, city normalization, and ID helpers."""

from __future__ import annotations

import pandas as pd

from src.config import CITY_MAP, LAUNCH_IST_STR, NIGHT_END_HOUR, NIGHT_START_HOUR

LAUNCH_IST = pd.Timestamp(LAUNCH_IST_STR, tz="Asia/Kolkata")


def parse_created_at_to_ist(series: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Parse mixed UTC ('...Z') and naive IST timestamps into Asia/Kolkata.

    Returns
    -------
    ist_series : pd.Series
        Timezone-aware pandas Series in Asia/Kolkata (datetime64[us, Asia/Kolkata]).
    is_utc_z : pd.Series
        Boolean Series marking rows whose raw string ended with 'Z'.
    """
    if not isinstance(series, pd.Series):
        series = pd.Series(series)

    raw = series.astype("string").str.strip()
    if raw.isna().any():
        raise ValueError(f"Found {int(raw.isna().sum())} null created_at values.")

    is_utc_z = raw.str.endswith("Z").fillna(False).astype(bool)
    out = pd.Series(pd.NaT, index=series.index, dtype="datetime64[us, Asia/Kolkata]")

    if is_utc_z.any():
        utc_parsed = pd.to_datetime(raw.loc[is_utc_z], utc=True, errors="raise", format="ISO8601")
        out.loc[is_utc_z] = utc_parsed.dt.tz_convert("Asia/Kolkata")

    if (~is_utc_z).any():
        ist_str = raw.loc[~is_utc_z]
        # Guard against unexpected explicit offsets such as +05:30 or +00:00
        has_offset = ist_str.str.contains(r"[+-]\d{2}:?\d{2}$", regex=True, na=False)
        if has_offset.any():
            raise ValueError(
                f"Found {int(has_offset.sum())} non-Z timestamps with explicit timezone offsets."
            )
        naive_parsed = pd.to_datetime(ist_str, errors="raise", format="ISO8601")
        out.loc[~is_utc_z] = naive_parsed.dt.tz_localize("Asia/Kolkata")

    if out.isna().any():
        raise ValueError(f"Failed to parse {int(out.isna().sum())} timestamps to IST.")

    return out, is_utc_z


def classify_is_night(ts_ist: pd.Series) -> pd.Series:
    """Return True iff IST hour is in [00:00, 04:00), i.e. hours 0, 1, 2, 3."""
    if getattr(ts_ist.dt, "tz", None) is None:
        raise ValueError("ts_ist must be timezone-aware in Asia/Kolkata.")
    local = ts_ist.dt.tz_convert("Asia/Kolkata")
    return (local.dt.hour >= NIGHT_START_HOUR) & (local.dt.hour < NIGHT_END_HOUR)


def classify_is_post_launch(ts_ist: pd.Series) -> pd.Series:
    """Return True iff IST timestamp >= 2026-09-28 00:00:00 IST."""
    if getattr(ts_ist.dt, "tz", None) is None:
        raise ValueError("ts_ist must be timezone-aware in Asia/Kolkata.")
    return ts_ist.dt.tz_convert("Asia/Kolkata") >= LAUNCH_IST


def classify_hour_band(hour_ist: pd.Series) -> pd.Series:
    """Map IST hour (0..23) to analysis hour bands."""
    h = hour_ist.astype(int)
    bands = pd.Series("day_06_22", index=hour_ist.index, dtype="object")
    bands.loc[(h >= 0) & (h < 4)] = "night_00_04"
    bands.loc[(h >= 4) & (h < 6)] = "early_morning_04_06"
    bands.loc[(h >= 22) & (h <= 23)] = "late_evening_22_24"
    return bands


def canonicalize_city(series: pd.Series, valid_cities: set[str] | None = None) -> pd.Series:
    """Trim whitespace, lowercase, and map known aliases to canonical store cities."""
    cleaned = series.astype("string").str.strip().str.lower().map(CITY_MAP)
    unmapped_mask = cleaned.isna()
    if unmapped_mask.any():
        bad = sorted(series.loc[unmapped_mask].dropna().unique().tolist())
        raise ValueError(f"Unmapped city values found: {bad}")
    if valid_cities is not None:
        unexpected = set(cleaned.unique()) - set(valid_cities)
        if unexpected:
            raise ValueError(f"Canonical cities not in stores.csv: {sorted(unexpected)}")
    return cleaned


def strip_terminal_refund_suffix(order_id: pd.Series, is_refund: pd.Series) -> pd.Series:
    """Strip a single terminal '-R' suffix from refund order IDs only."""
    ids = order_id.astype("string").str.strip()
    ref_mask = is_refund.astype(bool)
    if ref_mask.any():
        missing_suffix = ref_mask & ~ids.str.endswith("-R")
        if missing_suffix.any():
            samples = ids.loc[missing_suffix].head(5).tolist()
            raise ValueError(f"Refund rows without terminal '-R' suffix: {samples}")
    non_ref_with_suffix = (~ref_mask) & ids.str.endswith("-R")
    if non_ref_with_suffix.any():
        samples = ids.loc[non_ref_with_suffix].head(5).tolist()
        raise ValueError(f"Non-refund rows unexpectedly ending with '-R': {samples}")

    parent = ids.copy()
    parent.loc[ref_mask] = ids.loc[ref_mask].str.removesuffix("-R")
    return parent
