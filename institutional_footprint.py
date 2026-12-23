"""Institutional footprint proxy for NSE cash-stock intraday research.

Public OHLCV candles cannot identify the beneficial owner or prove institutional
orders. This module highlights unusual participation and price/volume behaviour
that may be consistent with accumulation or distribution. It is read-only.
"""
from __future__ import annotations
import numpy as np
import pandas as pd

REQUIRED = ("Open", "High", "Low", "Close", "Volume")

def analyse_footprint(frame: pd.DataFrame, volume_window: int = 20,
                      volume_multiple: float = 2.0, min_bars: int = 25) -> dict:
    """Return explainable price/volume proxies, never institutional identity.

    Volume is compared with the preceding rolling median, not the same time
    slot across prior sessions. Supply several sessions for better context.
    """
    empty = {"status": "INSUFFICIENT DATA", "classification": "NO CLEAR EVIDENCE",
             "score": 0, "bars": 0, "volume_surge_bars": 0,
             "buy_pressure_bars": 0, "sell_pressure_bars": 0,
             "above_vwap_pct": None, "session_vwap": None, "last_close": None,
             "last_volume_multiple": None, "reasons": ["Not enough valid OHLCV bars."],
             "limitations": ["OHLCV cannot identify the buyer, seller or institution."]}
    if not isinstance(frame, pd.DataFrame) or frame.empty:
        return empty
    missing = [c for c in REQUIRED if c not in frame.columns]
    if missing:
        return {**empty, "reasons": [f"Missing columns: {', '.join(missing)}."]}
    if volume_window < 2 or volume_multiple <= 0:
        raise ValueError("volume_window must be >= 2 and volume_multiple must be positive.")
    d = frame.loc[:, REQUIRED].copy().apply(pd.to_numeric, errors="coerce")
    d = d.replace([np.inf, -np.inf], np.nan).dropna().sort_index()
    d = d.loc[~d.index.duplicated(keep="last")]
    needed = max(min_bars, volume_window + 1)
    if len(d) < needed:
        return {**empty, "bars": int(len(d)),
                "reasons": [f"Need at least {needed} clean bars; found {len(d)}."]}
    p = d[["Open", "High", "Low", "Close"]]
    valid = ((p["Low"] <= p[["Open", "Close"]].min(axis=1)) &
             (p["High"] >= p[["Open", "Close"]].max(axis=1)) &
             (p > 0).all(axis=1) & (d["Volume"] >= 0))
    d = d.loc[valid]
    if len(d) < needed:
        return {**empty, "bars": int(len(d)),
                "reasons": ["Too few structurally valid bars after OHLCV checks."]}
    typical = (d["High"] + d["Low"] + d["Close"]) / 3.0
    total_volume = float(d["Volume"].sum())
    vwap = float((typical * d["Volume"]).sum() / total_volume) if total_volume > 0 else float(d["Close"].mean())
    spread = (d["High"] - d["Low"]).replace(0, np.nan)
    close_location = ((d["Close"] - d["Low"]) / spread).clip(0, 1).fillna(0.5)
    prior_volume = d["Volume"].shift(1).rolling(volume_window, min_periods=volume_window).median()
    mult = d["Volume"] / prior_volume.replace(0, np.nan)
    surge = mult >= volume_multiple
    buy = surge & (close_location >= 0.65) & (d["Close"] >= d["Open"])
    sell = surge & (close_location <= 0.35) & (d["Close"] <= d["Open"])
    above = float((d["Close"] >= vwap).mean() * 100)
    surge_n, buy_n, sell_n = int(surge.fillna(False).sum()), int(buy.fillna(False).sum()), int(sell.fillna(False).sum())
    last_mult = float(mult.iloc[-1]) if pd.notna(mult.iloc[-1]) else None
    net = float((d["Close"].iloc[-1] / d["Open"].iloc[0] - 1) * 100)
    raw = 0
    reasons = []
    if surge_n:
        raw += min(30, surge_n * 10)
        reasons.append(f"{surge_n} bar(s) had volume at least {volume_multiple:.1f}x the preceding rolling median.")
    if buy_n > sell_n:
        raw += min(30, (buy_n - sell_n) * 10)
        reasons.append("More high-volume bars closed near their highs than near their lows.")
    elif sell_n > buy_n:
        raw -= min(30, (sell_n - buy_n) * 10)
        reasons.append("More high-volume bars closed near their lows than near their highs.")
    if above >= 65:
        raw += 20
        reasons.append(f"{above:.0f}% of closes were at or above session VWAP.")
    elif above <= 35:
        raw -= 20
        reasons.append(f"Only {above:.0f}% of closes were at or above session VWAP.")
    if net > 0:
        raw += 10
        reasons.append(f"Session price change was positive ({net:+.2f}%).")
    elif net < 0:
        raw -= 10
        reasons.append(f"Session price change was negative ({net:+.2f}%).")
    score = int(max(0, min(100, 50 + raw)))
    if score >= 70 and buy_n > sell_n:
        label = "POSSIBLE ACCUMULATION"
    elif score <= 30 and sell_n > buy_n:
        label = "POSSIBLE DISTRIBUTION"
    else:
        label = "NO CLEAR EVIDENCE"
    return {"status": "PROXY ONLY", "classification": label, "score": score,
            "bars": int(len(d)), "volume_surge_bars": surge_n,
            "buy_pressure_bars": buy_n, "sell_pressure_bars": sell_n,
            "above_vwap_pct": above, "session_vwap": vwap,
            "last_close": float(d["Close"].iloc[-1]),
            "last_volume_multiple": last_mult, "session_change_pct": net,
            "reasons": reasons or ["No strong volume/VWAP footprint detected."],
            "limitations": [
                "This is a price/volume proxy, not proof of institutional activity.",
                "Ordinary OHLCV candles do not separate aggressive buyer and seller volume.",
                "Rolling-volume comparison is not same-time-of-day relative volume.",
                "Yahoo data may be delayed or incomplete; validate against exchange/broker data.",
            ]}
