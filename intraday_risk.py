"""Market regime, risk sizing and cost-sensitivity helpers for intraday research.

All calculations are decision-support only. No broker or order execution is performed.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def _clean_ohlcv(frame: pd.DataFrame) -> pd.DataFrame:
    required = ["Open", "High", "Low", "Close", "Volume"]
    if frame is None or frame.empty or not set(required).issubset(frame.columns):
        return pd.DataFrame()
    d = frame[required].copy()
    for col in required:
        d[col] = pd.to_numeric(d[col], errors="coerce")
    d = d.replace([np.inf, -np.inf], np.nan).dropna()
    d = d[(d["Close"] > 0) & (d["High"] >= d["Low"]) & (d["Volume"] >= 0)]
    return d.sort_index()


def classify_regime(nifty: pd.DataFrame, lookback: int = 20) -> dict:
    """Classify the latest NIFTY session as bullish, bearish, sideways or volatile.

    Uses only supplied completed candles. Volatility is the median true-range
    percentage over the lookback window; trend requires price/EMA alignment.
    """
    d = _clean_ohlcv(nifty)
    if len(d) < max(lookback, 25):
        return {"regime": "Unavailable", "bias": 0, "volatility_pct": None,
                "reason": f"Need at least {max(lookback, 25)} valid candles; got {len(d)}."}
    close = d["Close"]
    ema9 = close.ewm(span=9, adjust=False).mean()
    ema20 = close.ewm(span=20, adjust=False).mean()
    prev_close = close.shift(1)
    tr = pd.concat([d["High"] - d["Low"],
                    (d["High"] - prev_close).abs(),
                    (d["Low"] - prev_close).abs()], axis=1).max(axis=1)
    atr_pct = (tr / close * 100).rolling(lookback).median().iloc[-1]
    spread_pct = abs(float(ema9.iloc[-1] - ema20.iloc[-1])) / float(close.iloc[-1]) * 100
    slope_pct = (float(ema20.iloc[-1]) / float(ema20.iloc[-6]) - 1) * 100
    if not np.isfinite(atr_pct):
        return {"regime": "Unavailable", "bias": 0, "volatility_pct": None,
                "reason": "Volatility calculation is incomplete."}
    if atr_pct >= 0.45:
        regime, bias = "Volatile", 0
        reason = f"Median true range is elevated at {atr_pct:.2f}%."
    elif close.iloc[-1] > ema9.iloc[-1] > ema20.iloc[-1] and slope_pct > 0.03 and spread_pct >= 0.025:
        regime, bias = "Bullish trend", 1
        reason = "NIFTY is above rising EMA 9/20 with positive separation."
    elif close.iloc[-1] < ema9.iloc[-1] < ema20.iloc[-1] and slope_pct < -0.03 and spread_pct >= 0.025:
        regime, bias = "Bearish trend", -1
        reason = "NIFTY is below falling EMA 9/20 with negative separation."
    else:
        regime, bias = "Sideways / mixed", 0
        reason = "Trend alignment or EMA separation is too weak."
    return {"regime": regime, "bias": bias, "volatility_pct": float(atr_pct),
            "spread_pct": float(spread_pct), "ema20_slope_pct": float(slope_pct),
            "reason": reason}


def position_size(capital: float, risk_pct: float, entry: float, stop: float,
                  max_notional_pct: float = 100.0) -> dict:
    """Calculate whole-share size from a fixed rupee risk budget and stop distance."""
    vals = [capital, risk_pct, entry, stop, max_notional_pct]
    if not all(np.isfinite(float(v)) for v in vals):
        raise ValueError("All sizing inputs must be finite numbers.")
    if capital <= 0 or entry <= 0 or stop <= 0 or risk_pct <= 0 or max_notional_pct <= 0:
        raise ValueError("Capital, prices, risk and notional cap must be positive.")
    distance = abs(float(entry) - float(stop))
    if distance <= 0:
        raise ValueError("Entry and stop must be different.")
    risk_budget = float(capital) * float(risk_pct) / 100
    shares_by_risk = int(risk_budget // distance)
    max_shares = int((float(capital) * float(max_notional_pct) / 100) // float(entry))
    shares = max(0, min(shares_by_risk, max_shares))
    return {"shares": shares, "risk_budget": risk_budget,
            "estimated_risk": shares * distance, "notional": shares * float(entry),
            "stop_distance_pct": distance / float(entry) * 100,
            "capped_by_notional": shares == max_shares and max_shares < shares_by_risk}


def cost_sensitivity(trades: pd.DataFrame, costs_pct=(0.10, 0.15, 0.20, 0.25)) -> pd.DataFrame:
    """Recalculate net trade metrics under alternative round-trip cost assumptions."""
    if trades is None or trades.empty or "Gross %" not in trades:
        return pd.DataFrame(columns=["Cost %", "Trades", "Win rate %", "Expectancy %", "Profit factor"])
    gross = pd.to_numeric(trades["Gross %"], errors="coerce").dropna()
    rows = []
    for cost in costs_pct:
        net = gross - float(cost)
        wins, losses = net[net > 0], net[net <= 0]
        loss_total = abs(float(losses.sum()))
        rows.append({"Cost %": float(cost), "Trades": int(len(net)),
                     "Win rate %": float((net > 0).mean() * 100) if len(net) else 0.0,
                     "Expectancy %": float(net.mean()) if len(net) else 0.0,
                     "Profit factor": float(wins.sum() / loss_total) if loss_total else None})
    return pd.DataFrame(rows)
