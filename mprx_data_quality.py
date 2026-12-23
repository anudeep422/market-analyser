"""Transparent 5-minute OHLCV quality checks for MPR-X research.

The checks identify structural problems and gaps between observed bars. They
never infer missing sessions from weekends/holidays and never synthesize bars.
"""
from __future__ import annotations

from datetime import time

import numpy as np
import pandas as pd

REQUIRED_COLUMNS = ("Open", "High", "Low", "Close", "Volume")


def _normalise_index(frame: pd.DataFrame) -> pd.DatetimeIndex:
    idx = pd.DatetimeIndex(pd.to_datetime(frame.index, errors="coerce"))
    if idx.isna().any():
        raise ValueError("One or more timestamps are invalid.")
    if idx.tz is not None:
        idx = idx.tz_convert("Asia/Kolkata").tz_localize(None)
    return idx


def assess_frame(
    frame: pd.DataFrame,
    label: str = "Instrument",
    interval_minutes: int = 5,
    session_start: time = time(9, 15),
    session_last_bar: time = time(15, 25),
) -> dict:
    """Assess one intraday OHLCV frame without changing it.

    A partial first or last session is not automatically treated as incomplete:
    this function reports observed gaps only, because a selected date range may
    intentionally start or end mid-session. Exchange holidays are not inferred.
    """
    issues: list[str] = []
    if not isinstance(frame, pd.DataFrame) or frame.empty:
        return {
            "label": label, "status": "REJECT", "rows": 0, "sessions": 0,
            "duplicates": 0, "invalid_values": 0, "invalid_ohlc": 0,
            "out_of_session": 0, "weekend_rows": 0, "off_grid": 0,
            "gap_count": 0, "missing_intervals": 0, "alignment_pct": None,
            "first_timestamp": None, "last_timestamp": None,
            "issues": ["No candles returned."],
        }
    if interval_minutes <= 0:
        raise ValueError("interval_minutes must be positive.")

    missing = [c for c in REQUIRED_COLUMNS if c not in frame.columns]
    if missing:
        return {
            "label": label, "status": "REJECT", "rows": int(len(frame)),
            "sessions": 0, "duplicates": int(frame.index.duplicated(keep="last").sum()),
            "invalid_values": 0, "invalid_ohlc": 0, "out_of_session": 0,
            "weekend_rows": 0, "off_grid": 0, "gap_count": 0,
            "missing_intervals": 0, "alignment_pct": None,
            "first_timestamp": str(frame.index[0]), "last_timestamp": str(frame.index[-1]),
            "issues": [f"Missing required columns: {', '.join(missing)}."],
        }

    try:
        idx = _normalise_index(frame)
    except (TypeError, ValueError) as exc:
        return {
            "label": label, "status": "REJECT", "rows": int(len(frame)),
            "sessions": 0, "duplicates": 0, "invalid_values": 0,
            "invalid_ohlc": 0, "out_of_session": 0, "weekend_rows": 0,
            "off_grid": 0, "gap_count": 0, "missing_intervals": 0,
            "alignment_pct": None, "first_timestamp": None,
            "last_timestamp": None, "issues": [str(exc)],
        }

    d = frame.loc[:, list(REQUIRED_COLUMNS)].copy()
    d.index = idx
    duplicates = int(idx.duplicated(keep="last").sum())
    if duplicates:
        issues.append(f"{duplicates} duplicate timestamp row(s).")

    numeric = d.apply(pd.to_numeric, errors="coerce")
    invalid_values = int((~np.isfinite(numeric.to_numpy(dtype=float))).any(axis=1).sum())
    if invalid_values:
        issues.append(f"{invalid_values} row(s) contain missing, non-numeric or non-finite OHLCV values.")

    valid = numeric.loc[np.isfinite(numeric.to_numpy(dtype=float)).all(axis=1)]
    if valid.empty:
        invalid_ohlc = 0
    else:
        prices = valid[["Open", "High", "Low", "Close"]]
        bad = (
            (prices["Low"] > prices[["Open", "Close"]].min(axis=1))
            | (prices["High"] < prices[["Open", "Close"]].max(axis=1))
            | (prices[["Open", "High", "Low", "Close"]] <= 0).any(axis=1)
            | (valid["Volume"] < 0)
        )
        invalid_ohlc = int(bad.sum())
    if invalid_ohlc:
        issues.append(f"{invalid_ohlc} row(s) have invalid OHLC relationships, non-positive prices or negative volume.")

    times = idx.time
    out_mask = np.array([(t < session_start or t > session_last_bar) for t in times], dtype=bool)
    out_of_session = int(out_mask.sum())
    if out_of_session:
        issues.append(f"{out_of_session} candle(s) fall outside the configured NSE 5-minute session window.")

    weekend_rows = int((idx.dayofweek >= 5).sum())
    if weekend_rows:
        issues.append(f"{weekend_rows} candle(s) are dated on a weekend; verify the source timestamps.")

    minute_of_day = idx.hour * 60 + idx.minute
    start_minute = session_start.hour * 60 + session_start.minute
    off_grid_mask = (((minute_of_day - start_minute) % interval_minutes) != 0) | (idx.second != 0) | (idx.microsecond != 0)
    off_grid = int(off_grid_mask.sum())
    if off_grid:
        issues.append(f"{off_grid} timestamp(s) do not align to the {interval_minutes}-minute grid from {session_start:%H:%M}.")

    # Only compare adjacent bars within the same trading date. Overnight,
    # weekend and holiday boundaries are not intraday missing-candle gaps.
    ordered = pd.DatetimeIndex(idx).sort_values().unique()
    gaps = 0
    missing_intervals = 0
    if len(ordered) > 1:
        same_session = ordered.normalize()[1:] == ordered.normalize()[:-1]
        intraday_diffs = ordered[1:][same_session] - ordered[:-1][same_session]
        gap_diffs = intraday_diffs[intraday_diffs > pd.Timedelta(minutes=interval_minutes)]
        gaps = int(len(gap_diffs))
        for delta in gap_diffs:
            steps = delta / pd.Timedelta(minutes=interval_minutes)
            if float(steps).is_integer():
                missing_intervals += max(0, int(steps) - 1)
            else:
                issues.append("One or more timestamp gaps are not exact multiples of the candle interval.")
    if missing_intervals:
        issues.append(f"{missing_intervals} expected 5-minute candle(s) are missing between observed bars.")
    elif gaps:
        issues.append(f"{gaps} timestamp gap(s) found; inspect the session boundary and source data.")

    fatal = bool(missing or duplicates or invalid_values or invalid_ohlc or out_of_session or weekend_rows or off_grid)
    status = "REJECT" if fatal else "WARNING" if gaps else "PASS"
    if not issues:
        issues.append("Structural checks passed; full-session completeness and source-price accuracy are not guaranteed.")

    return {
        "label": label, "status": status, "rows": int(len(frame)),
        "sessions": int(pd.Index(idx.normalize()).nunique()),
        "duplicates": duplicates, "invalid_values": invalid_values,
        "invalid_ohlc": invalid_ohlc, "out_of_session": out_of_session,
        "weekend_rows": weekend_rows, "off_grid": off_grid,
        "gap_count": gaps, "missing_intervals": int(missing_intervals),
        "alignment_pct": None,
        "first_timestamp": str(idx.min()), "last_timestamp": str(idx.max()),
        "issues": issues,
    }


def assess_pair(
    stock: pd.DataFrame,
    benchmark: pd.DataFrame,
    stock_label: str = "Stock",
    benchmark_label: str = "NIFTY",
    interval_minutes: int = 5,
) -> dict:
    """Assess stock and benchmark independently, then report timestamp overlap."""
    left = assess_frame(stock, stock_label, interval_minutes)
    right = assess_frame(benchmark, benchmark_label, interval_minutes)
    if left["status"] == "REJECT" or right["status"] == "REJECT":
        status = "REJECT"
    else:
        status = "WARNING" if left["status"] == "WARNING" or right["status"] == "WARNING" else "PASS"

    issues = [f"{item['label']}: {issue}" for item in (left, right) for issue in item["issues"]]
    if left["rows"] and right["rows"]:
        try:
            li = _normalise_index(stock)
            ri = _normalise_index(benchmark)
            lset, rset = set(li), set(ri)
            shared = len(lset & rset)
            union = len(lset | rset)
            alignment_pct = (shared / union * 100.0) if union else 0.0
            unmatched_stock, unmatched_benchmark = len(lset - rset), len(rset - lset)
            if unmatched_stock or unmatched_benchmark:
                status = "REJECT" if status == "REJECT" else "WARNING"
                issues.append(
                    f"Timestamp mismatch: {unmatched_stock} stock-only and "
                    f"{unmatched_benchmark} NIFTY-only candle(s); only exact matches are aligned."
                )
        except (TypeError, ValueError):
            shared, union, alignment_pct = 0, 0, 0.0
    else:
        shared, union, alignment_pct = 0, 0, 0.0
        status = "REJECT"
        issues.append("Both instruments must contain candles.")

    return {
        "status": status, "stock": left, "benchmark": right,
        "shared_timestamps": int(shared), "union_timestamps": int(union),
        "alignment_pct": float(alignment_pct), "issues": issues,
    }
