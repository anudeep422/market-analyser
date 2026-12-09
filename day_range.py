"""Expected range for the day: how far a stock normally travels in one session, measured from today's open."""

from __future__ import annotations

import pandas as pd


def expected_range(daily: pd.DataFrame, day, day_open: float, day_high: float, day_low: float, n: int = 20) -> dict | None:
    """Average (high - low) / close over the last n sessions before `day`, projected from today's open.
    Returns {"avg_pct", "points", "low", "high", "used_pct"} or None when there is too little history."""
    if daily is None or daily.empty or not (day_open > 0):
        return None
    idx = pd.DatetimeIndex(daily.index)
    if idx.tz is not None:
        idx = idx.tz_convert("Asia/Kolkata").tz_localize(None)
    d = daily.set_axis(idx.normalize())
    d = d[d.index < pd.Timestamp(day).normalize()].dropna(subset=["High", "Low", "Close"]).tail(n)
    if len(d) < 10:
        return None
    avg = float(((d.High - d.Low) / d.Close).mean())
    pts = avg * day_open
    return {"avg_pct": avg * 100, "points": pts, "low": day_open - pts, "high": day_open + pts,
            "used_pct": (day_high - day_low) / pts * 100 if pts else float("nan")}
