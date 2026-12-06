""""Can I buy this?" — one verdict from many checks, for intraday and swing trades.

Long (buy) trades only: shorting in the cash market is intraday-only and riskier.

Each check: {"group", "name", "ok" (True/False/None=unknown), "hard", "detail"}.
Verdict:
  BUY OK    — every hard check passes
  WAIT      — market, trend and safety pass; only timing-type checks fail
              (things that can change within the day)
  DON'T BUY — a market, trend or safety check fails

The same rules are vectorised (intraday_mask / swing_mask) for backtesting,
using only data available at each candle's close.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import time

import numpy as np
import pandas as pd

import analysis as A

# ------------------------------------------------------------ thresholds

@dataclass(frozen=True)
class IntraRules:
    nbp_min: float = 60.0
    sps_min: float = 40.0
    rsi_lo: float = 50.0
    rsi_hi: float = 75.0
    rvol_min: float = 1.0
    start: time = time(9, 45)
    end: time = time(13, 30)
    stop_atr: float = 1.5
    min_risk_pct: float = 0.25
    max_risk_pct: float = 1.0
    reward: float = 2.0


@dataclass(frozen=True)
class SwingRules:
    score_min: float = 60.0
    max_above_sma20_pct: float = 8.0
    stop_atr: float = 2.0
    max_risk_pct: float = 8.0
    reward: float = 2.0


WAITABLE_INTRA = {"Time window", "Broke above opening range", "RSI in healthy zone",
                  "Volume above usual", "Stock Pulse Score strong"}
WAITABLE_SWING: set[str] = set()
# Swing checks that DECIDE the verdict: in the 15-year test (before and after 2021) the simple
# trend rules beat the full checklist; setup score, extension, room and stop size removed good
# trades in both periods, so they are shown as information only.


def _verdict(checks: list[dict], waitable: set[str]) -> str:
    hard_fail = [c for c in checks if c["hard"] and c["ok"] is False]
    if not hard_fail:
        return "BUY OK"
    if all(c["name"] in waitable for c in hard_fail):
        return "WAIT"
    return "DON'T BUY"


def _add(checks, group, name, ok, detail, hard=True):
    checks.append({"group": group, "name": name, "ok": None if ok is None else bool(ok),
                   "hard": hard, "detail": detail})


def nearest_above(price: float, levels: list[float]) -> float | None:
    above = [x for x in levels if x is not None and not pd.isna(x) and x > price * 1.0005]
    return min(above) if above else None


# ------------------------------------------------------------- intraday

def intraday_plan(row: pd.Series, atr: float, r: IntraRules = IntraRules()) -> dict:
    entry = float(row["Close"])
    stop = max(float(row["VWAP"]), entry - r.stop_atr * atr) if not pd.isna(atr) else float(row["VWAP"])
    stop = min(stop, entry * (1 - r.min_risk_pct / 100))      # never tighter than the minimum
    risk = entry - stop
    return {"entry": entry, "stop": stop, "target": entry + r.reward * risk,
            "risk": risk, "risk_pct": risk / entry * 100}


def intraday_checks(row: pd.Series, sps_row: pd.Series, nifty_row: pd.Series, nbp_now: float | None,
                    daily: dict, r: IntraRules = IntraRules(), days_to_results: int | None = None,
                    limits: dict | None = None) -> dict:
    """row: stock 5-min features (intraday.features) at the latest candle.
    daily: {"close", "sma50", "sma200", "nifty_regime"} from daily data (previous close)."""
    ch: list[dict] = []
    t = row.name.time() if hasattr(row.name, "time") else time(12, 0)
    # market
    _add(ch, "Market", "Market breadth (India Pulse) strong",
         None if nbp_now is None else nbp_now >= r.nbp_min,
         f"NBP {nbp_now:.0f} (need ≥ {r.nbp_min:g})" if nbp_now is not None else "Breadth unavailable")
    _add(ch, "Market", "NIFTY above its VWAP today", nifty_row["Close"] > nifty_row["VWAP"],
         f"NIFTY {nifty_row['Close']:,.0f} vs VWAP {nifty_row['VWAP']:,.0f}")
    reg = daily.get("nifty_regime")
    _add(ch, "Market", "NIFTY longer trend not falling", None if reg is None else reg >= 0,
         {1: "Uptrend", 0: "Mixed", -1: "Downtrend"}.get(reg, "Unknown"))
    # trend
    c, s50, s200 = daily.get("close"), daily.get("sma50"), daily.get("sma200")
    ok_tr = None if None in (c, s50, s200) or any(pd.isna(x) for x in (c, s50, s200)) else (c > s50 and c > s200)
    _add(ch, "Stock trend", "Stock in a long-term uptrend", ok_tr,
         f"Close ₹{c:,.1f} · 50-day ₹{s50:,.1f} · 200-day ₹{s200:,.1f}" if ok_tr is not None else "Daily data unavailable")
    sps_v = float(sps_row["SPS"]) if sps_row is not None and not pd.isna(sps_row["SPS"]) else None
    _add(ch, "Stock trend", "Stock Pulse Score strong", None if sps_v is None else sps_v >= r.sps_min,
         f"SPS {sps_v:+.0f} (need ≥ {r.sps_min:g})" if sps_v is not None else "Unavailable")
    _add(ch, "Stock trend", "Above VWAP with short-term uptrend",
         row["Close"] > row["VWAP"] and row["EMA9"] > row["EMA20"],
         f"Price ₹{row['Close']:,.2f} · VWAP ₹{row['VWAP']:,.2f} · EMA9 {'>' if row['EMA9'] > row['EMA20'] else '<'} EMA20")
    # timing
    _add(ch, "Timing", "Time window", r.start <= t <= r.end,
         f"Now {t:%H:%M} (trade {r.start:%H:%M}–{r.end:%H:%M})")
    _add(ch, "Timing", "Broke above opening range",
         None if pd.isna(row["ORH"]) else row["Close"] > row["ORH"],
         f"Opening-range high ₹{row['ORH']:,.2f}" if not pd.isna(row["ORH"]) else "Not formed yet")
    rsi = row["RSI"]
    _add(ch, "Timing", "RSI in healthy zone", None if pd.isna(rsi) else r.rsi_lo <= rsi <= r.rsi_hi,
         f"RSI {rsi:.0f} (want {r.rsi_lo:g}–{r.rsi_hi:g})" if not pd.isna(rsi) else "Unavailable")
    rv = sps_row.get("RVOL") if sps_row is not None else None
    _add(ch, "Timing", "Volume above usual", None if rv is None or pd.isna(rv) else rv >= r.rvol_min,
         f"{rv:.1f}× usual for this time" if rv is not None and not pd.isna(rv) else "Not enough history",
         hard=False)
    # safety
    atr = float(sps_row["ATR5"]) if sps_row is not None and not pd.isna(sps_row.get("ATR5", np.nan)) else np.nan
    plan = intraday_plan(row, atr, r)
    piv = A.pivot_levels(row["PDH"], row["PDL"], row["PDC"]) if not pd.isna(row["PDH"]) else {}
    res = nearest_above(plan["entry"], [row["PDH"], piv.get("R1"), piv.get("R2"), piv.get("R3")])
    room_ok = True if res is None else (res - plan["entry"]) >= r.reward * plan["risk"]
    _add(ch, "Safety", f"Room to next resistance ≥ {r.reward:g}× risk", room_ok,
         "Clear above (no level overhead)" if res is None else
         f"Next resistance ₹{res:,.2f} · room {(res - plan['entry']) / plan['risk']:.1f}× risk")
    _add(ch, "Safety", "Stop-loss size sensible", plan["risk_pct"] <= r.max_risk_pct,
         f"Risk {plan['risk_pct']:.2f}% per share (max {r.max_risk_pct:g}%)")
    _add(ch, "Safety", "No company results in next 5 days",
         None if days_to_results is None else not (0 <= days_to_results <= 5),
         "Results date unknown — check yourself" if days_to_results is None else f"Results in {days_to_results} days",
         hard=days_to_results is not None)
    if limits is not None:
        _add(ch, "Safety", "Your daily limits OK (Risk Manager)", limits.get("ok", True), limits.get("detail", ""))
    return {"checks": ch, "verdict": _verdict(ch, WAITABLE_INTRA), "plan": plan}


def intraday_mask(d: pd.DataFrame, s: pd.DataFrame, nifty_above_vwap: pd.Series, nbp: pd.Series,
                  daily_ok: pd.Series, regime_ok: pd.Series, r: IntraRules = IntraRules(),
                  use: set[str] | None = None) -> pd.Series:
    """Vectorised hard checks (results date excluded). `use` = subset of check keys
    for ablation: market, nifty, regime, trend, sps, vwap, time, orb, rsi, room, risk."""
    keys = use or {"market", "nifty", "regime", "trend", "sps", "vwap", "time", "orb", "rsi", "room", "risk"}
    t = pd.Series([x.time() for x in d.index], index=d.index)
    entry = d["Close"]
    stop = np.maximum(d["VWAP"], entry - r.stop_atr * s["ATR5"])
    stop = np.minimum(stop, entry * (1 - r.min_risk_pct / 100))
    risk = entry - stop
    pivR1 = 2 * (d["PDH"] + d["PDL"] + d["PDC"]) / 3 - d["PDL"]
    cands = pd.concat([d["PDH"], pivR1], axis=1)
    above = cands.where(cands.gt(entry * 1.0005, axis=0))
    res = above.min(axis=1)
    room = res.isna() | ((res - entry) >= r.reward * risk)
    parts = {
        "market": nbp.reindex(d.index).ffill() >= r.nbp_min,
        "nifty": nifty_above_vwap.reindex(d.index).ffill().fillna(False).astype(bool),
        "regime": regime_ok.reindex(d.index).ffill().fillna(False).astype(bool),
        "trend": daily_ok.reindex(d.index).ffill().fillna(False).astype(bool),
        "sps": s["SPS"] >= r.sps_min,
        "vwap": (d["Close"] > d["VWAP"]) & (d["EMA9"] > d["EMA20"]),
        "time": (t >= r.start) & (t <= r.end),
        "orb": d["Close"] > d["ORH"],
        "rsi": (d["RSI"] >= r.rsi_lo) & (d["RSI"] <= r.rsi_hi),
        "room": room,
        "risk": (risk / entry * 100) <= r.max_risk_pct,
    }
    m = pd.Series(True, index=d.index)
    for k in keys:
        m &= parts[k].fillna(False)
    return m


# ---------------------------------------------------------------- swing

def swing_plan(last: pd.Series, r: SwingRules = SwingRules()) -> dict:
    entry = float(last["Close"])
    stop = entry - r.stop_atr * float(last["ATR"])
    risk = entry - stop
    return {"entry": entry, "stop": stop, "target": entry + r.reward * risk,
            "risk": risk, "risk_pct": risk / entry * 100}


def swing_checks(d: pd.DataFrame, score_now: float | None, r: SwingRules = SwingRules(),
                 days_to_results: int | None = None, limits: dict | None = None) -> dict:
    """d: pro.features(stock_daily, nifty_daily)."""
    last = d.iloc[-1]
    ch: list[dict] = []
    _add(ch, "Market", "NIFTY longer trend not falling", last["Regime"] >= 0,
         {1: "NIFTY uptrend", 0: "NIFTY mixed", -1: "NIFTY downtrend"}[int(last["Regime"])])
    _add(ch, "Stock trend", "Strong uptrend (price > 50-day > 200-day, 200-day rising)",
         last["Close"] > last["SMA50"] > last["SMA200"] and bool(last["SMA200_up"]),
         f"₹{last['Close']:,.1f} · 50-day ₹{last['SMA50']:,.1f} · 200-day ₹{last['SMA200']:,.1f}")
    _add(ch, "Stock trend", "Beating NIFTY over 3 months", last["RS63"] > 0,
         f"{last['RS63']:+.1f}% vs NIFTY")
    _add(ch, "Information", "Setup quality (pro score)", None if score_now is None else score_now >= r.score_min,
         f"Score {score_now:.0f}/100 (≥ {r.score_min:g} is good)" if score_now is not None else "Unavailable",
         hard=False)
    ext = (last["Close"] / last["SMA20"] - 1) * 100
    _add(ch, "Information", "Not over-extended", ext <= r.max_above_sma20_pct,
         f"{ext:+.1f}% above 20-day average", hard=False)
    plan = swing_plan(last, r)
    sw = A.swing_levels(d)
    res = nearest_above(plan["entry"], [x for x, _ in sw["resistance"]])
    _add(ch, "Information", f"Room to next resistance ≥ {r.reward:g}× risk",
         True if res is None else (res - plan["entry"]) >= r.reward * plan["risk"],
         "Clear above (near yearly high)" if res is None else
         f"Next resistance ₹{res:,.1f} · room {(res - plan['entry']) / plan['risk']:.1f}× risk", hard=False)
    _add(ch, "Information", "Stop-loss distance", plan["risk_pct"] <= r.max_risk_pct,
         f"Stop is {plan['risk_pct']:.1f}% below the price — the share count keeps your loss at 1%", hard=False)
    _add(ch, "Safety", "No company results in next 5 days",
         None if days_to_results is None else not (0 <= days_to_results <= 5),
         "Results date unknown — check yourself" if days_to_results is None else f"Results in {days_to_results} days",
         hard=days_to_results is not None)
    if limits is not None:
        _add(ch, "Safety", "Your daily limits OK (Risk Manager)", limits.get("ok", True), limits.get("detail", ""))
    return {"checks": ch, "verdict": _verdict(ch, WAITABLE_SWING), "plan": plan}


def swing_mask(d: pd.DataFrame, score: pd.Series, r: SwingRules = SwingRules(),
               use: set[str] | None = None) -> pd.Series:
    """Vectorised swing hard checks. Resistance = highest high of the last 60 days
    (if above price) as a fast stand-in for swing levels."""
    keys = use or {"regime", "trend", "rs", "score", "ext", "room", "risk"}
    entry = d["Close"]
    risk = r.stop_atr * d["ATR"]
    hi60 = d["High"].rolling(60).max().shift()
    room = (hi60 <= entry * 1.0005) | ((hi60 - entry) >= r.reward * risk)
    parts = {
        "regime": d["Regime"] >= 0,
        "trend": (d["Close"] > d["SMA50"]) & (d["SMA50"] > d["SMA200"]) & d["SMA200_up"].astype(bool),
        "rs": d["RS63"] > 0,
        "score": score >= r.score_min,
        "ext": (d["Close"] / d["SMA20"] - 1) * 100 <= r.max_above_sma20_pct,
        "room": room,
        "risk": risk / entry * 100 <= r.max_risk_pct,
    }
    m = pd.Series(True, index=d.index)
    for k in keys:
        m &= parts[k].fillna(False)
    return m
