"""Data-quality checks and explainable daily-universe scanner metrics.

These helpers are deliberately read-only: they analyse OHLCV frames and never
place orders. Daily volume ratio is not intraday same-slot relative volume.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

REQUIRED = ("Open", "High", "Low", "Close", "Volume")


def quality_report(df: pd.DataFrame | None) -> dict:
    """Return transparent OHLCV validation diagnostics without modifying input."""
    if df is None or df.empty:
        return {"ok": False, "rows": 0, "issues": ["No candles returned"],
                "last_bar": None, "duplicates": 0, "invalid_ohlc": 0}
    issues: list[str] = []
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        return {"ok": False, "rows": len(df), "issues": [f"Missing columns: {', '.join(missing)}"],
                "last_bar": str(df.index[-1]), "duplicates": int(df.index.duplicated().sum()),
                "invalid_ohlc": 0}
    d = df.loc[:, REQUIRED].copy()
    numeric = d.apply(pd.to_numeric, errors="coerce")
    null_rows = int(numeric.isna().any(axis=1).sum())
    if null_rows:
        issues.append(f"{null_rows} row(s) contain missing or non-numeric OHLCV values")
    duplicates = int(df.index.duplicated().sum())
    if duplicates:
        issues.append(f"{duplicates} duplicate timestamp(s)")
    valid = numeric.dropna()
    bad = ((valid["High"] < valid[["Open", "Close", "Low"]].max(axis=1)) |
           (valid["Low"] > valid[["Open", "Close", "High"]].min(axis=1)) |
           (valid[["Open", "High", "Low", "Close"]] <= 0).any(axis=1) |
           (valid["Volume"] < 0))
    invalid = int(bad.sum())
    if invalid:
        issues.append(f"{invalid} row(s) have impossible OHLC prices or negative volume")
    if not issues:
        issues.append("OHLCV structure checks passed")
    return {"ok": not any(x for x in issues if "passed" not in x),
            "rows": int(len(df)), "issues": issues,
            "last_bar": str(df.index[-1]), "duplicates": duplicates,
            "invalid_ohlc": invalid}


def scan_metrics(df: pd.DataFrame, benchmark: pd.DataFrame | None = None) -> dict:
    """Explainable daily trend/momentum/liquidity snapshot for scanner ranking."""
    import analysis as A

    if df is None or df.empty or len(df) < 200:
        return {"quality_score": None, "setup": "Insufficient history", "daily_rvol": None,
                "atr_pct": None, "avg_traded_value": None, "ema9": None,
                "ema20": None, "relative_strength_20d": None, "reasons": []}
    d = A.add_indicators(df)
    last = d.iloc[-1]
    close = float(last["Close"])
    s20, s50, s200 = (last.get("SMA20"), last.get("SMA50"), last.get("SMA200"))
    e9 = d["Close"].ewm(span=9, adjust=False, min_periods=9).mean().iloc[-1]
    e20 = d["Close"].ewm(span=20, adjust=False, min_periods=20).mean().iloc[-1]
    rsi = last.get("RSI")
    volavg = last.get("VolAvg20")
    prior_volume_avg = d["Volume"].shift(1).rolling(20, min_periods=10).mean().iloc[-1]
    rvol = (float(last["Volume"] / prior_volume_avg)
            if pd.notna(prior_volume_avg) and prior_volume_avg > 0 else np.nan)
    atr_pct = float(last["ATR"] / close * 100) if pd.notna(last.get("ATR")) and close else np.nan
    avg_value = float((d["Close"] * d["Volume"]).tail(20).mean())
    relative_strength = np.nan
    if benchmark is not None and not benchmark.empty and "Close" in benchmark:
        joined = pd.concat([d["Close"].rename("stock"),
                            benchmark["Close"].rename("benchmark")], axis=1).dropna()
        if len(joined) >= 21:
            stock_return = (joined["stock"].iloc[-1] / joined["stock"].iloc[-21] - 1) * 100
            market_return = (joined["benchmark"].iloc[-1] / joined["benchmark"].iloc[-21] - 1) * 100
            relative_strength = float(stock_return - market_return)
    score = 0
    reasons = []
    if pd.notna(s20) and pd.notna(s50) and pd.notna(s200) and close > s20 > s50 > s200:
        score += 30
        reasons.append("Price > 20 > 50 > 200 DMA")
    elif pd.notna(s50) and pd.notna(s200) and close > s50 > s200:
        score += 20
        reasons.append("Price > 50 > 200 DMA")
    if pd.notna(e9) and pd.notna(e20) and e9 > e20:
        score += 20
        reasons.append("EMA 9 above EMA 20")
    if pd.notna(rsi) and 50 <= float(rsi) <= 68:
        score += 15
        reasons.append("RSI in bullish momentum zone")
    if pd.notna(rvol) and rvol >= 1.2:
        score += 15
        reasons.append("Daily volume ≥ 1.2× 20-day average")
    if pd.notna(atr_pct) and 1 <= atr_pct <= 5:
        score += 10
        reasons.append("ATR within 1–5%")
    if pd.notna(relative_strength) and relative_strength > 0.5:
        score += 10
        reasons.append(f"Outperforming NIFTY by {relative_strength:+.2f}% over 20 sessions")
    setup = "Momentum watch" if score >= 70 else "Developing" if score >= 45 else "No clear setup"
    return {"quality_score": score, "setup": setup, "daily_rvol": rvol,
            "atr_pct": atr_pct, "avg_traded_value": avg_value,
            "ema9": float(e9) if pd.notna(e9) else None,
            "ema20": float(e20) if pd.notna(e20) else None,
            "relative_strength_20d": relative_strength, "reasons": reasons}
