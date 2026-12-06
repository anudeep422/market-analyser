"""Indicator lab — every classic indicator signal tested the same honest way.

Rules are the textbook defaults, written down BEFORE testing and never tuned:
  rsi          RSI(14): buy when it crosses up through 30, sell when it crosses down through 70; exit at 50
  macd         MACD(12,26,9): long while MACD > signal, short while below
  ema_cross    EMA 9 vs EMA 21: long while 9 > 21, short while below
  supertrend   Supertrend(10, 3): long while up, short while down
  bollinger    Bollinger(20, 2): buy a close below the lower band, sell above the upper; exit at the middle
  stochastic   Stochastic %K(14) %D(3): buy %K crossing up through 20, sell crossing down through 80; exit at 50
  orb          30-min opening range: first close above the high = long, below the low = short; one trade a day,
               stop at the other side of the range
  vwap         Price vs session TWAP (NIFTY has no volume): long above, short below
  heikin_ashi  Heikin Ashi colour: long on green, short on red
Every signal is tested plain and with the narrow-CPR "trend day" filter (only trade when today's CPR width is in
the narrowest half of the last 60 days). Intraday only: signal at a 5-minute close, fill at the next open, no new
positions from 15:05, everything flat from 15:10 and at the day's last bar. Cost 0.03% per round trip (NIFTY futures).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import time

import numpy as np
import pandas as pd

import srt as SRT

FLAT_FROM = time(15, 10)
NO_NEW_FROM = time(15, 5)     # last new entry is decided at the 15:00 bar and filled at 15:05


@dataclass(frozen=True)
class Signal:
    key: str
    name: str
    concept: str          # concept page slug on the public site
    rule: str             # plain-English rule


SIGNALS = [
    Signal("rsi", "RSI 30/70", "relative-strength-index",
           "Buy when RSI(14) rises back above 30, sell when it falls back below 70; exit when RSI reaches 50."),
    Signal("macd", "MACD crossover", "macd", "Long while MACD(12,26) is above its 9-period signal line, short while below."),
    Signal("ema_cross", "EMA 9/21 crossover", "moving-average", "Long while EMA 9 is above EMA 21, short while below."),
    Signal("supertrend", "Supertrend (10, 3)", "supertrend", "Long while Supertrend is up, short while it is down."),
    Signal("bollinger", "Bollinger Bands (20, 2)", "bollinger-bands",
           "Buy a close below the lower band, sell a close above the upper band; exit at the middle band."),
    Signal("stochastic", "Stochastic 20/80", "stochastic-oscillator",
           "Buy when %K(14) rises back above 20, sell when it falls back below 80; exit at 50."),
    Signal("orb", "Opening range breakout (30 min)", "opening-range",
           "First close above the 09:15–09:45 high = long, below the low = short; one trade a day, stop at the other side."),
    Signal("vwap", "Price vs VWAP/TWAP", "vwap", "Long while price is above the session average price, short while below."),
    Signal("heikin_ashi", "Heikin Ashi colour", "heikin-ashi", "Long while the Heikin Ashi candle is green, short while red."),
]
BY_KEY = {s.key: s for s in SIGNALS}


# --------------------------------------------------------------------------- indicators

def _ema(x: pd.Series, n: int) -> pd.Series:
    return x.ewm(span=n, adjust=False).mean()


def rsi(c: pd.Series, n: int = 14) -> pd.Series:
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def supertrend_dir(d: pd.DataFrame, n: int = 10, k: float = 3.0) -> np.ndarray:
    h, l, c = d.High.values, d.Low.values, d.Close.values
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum.reduce([h - l, np.abs(h - pc), np.abs(l - pc)])
    atr = pd.Series(tr).ewm(alpha=1 / n, adjust=False).mean().values
    mid = (h + l) / 2
    ub, lb = mid + k * atr, mid - k * atr
    fu, fl = ub.copy(), lb.copy()
    dirn = np.ones(len(c), int)
    for i in range(1, len(c)):
        fu[i] = ub[i] if (ub[i] < fu[i - 1] or c[i - 1] > fu[i - 1]) else fu[i - 1]
        fl[i] = lb[i] if (lb[i] > fl[i - 1] or c[i - 1] < fl[i - 1]) else fl[i - 1]
        if dirn[i - 1] == 1 and c[i] < fl[i]:
            dirn[i] = -1
        elif dirn[i - 1] == -1 and c[i] > fu[i]:
            dirn[i] = 1
        else:
            dirn[i] = dirn[i - 1]
    return dirn


def _mean_revert(osc: np.ndarray, lo: float, hi: float, mid: float, dates: np.ndarray) -> np.ndarray:
    """Enter long when osc rises back above lo, short when it falls back below hi; exit at mid; reset each day."""
    pos = np.zeros(len(osc), int)
    p, day = 0, None
    for i in range(1, len(osc)):
        if dates[i] != day:
            day, p = dates[i], 0
        a, b = osc[i - 1], osc[i]
        if np.isnan(a) or np.isnan(b):
            pos[i] = p
            continue
        if p == 1 and b >= mid or p == -1 and b <= mid:
            p = 0
        if p == 0:
            if a < lo <= b:
                p = 1
            elif a > hi >= b:
                p = -1
        pos[i] = p
    return pos


def _band_revert(c: np.ndarray, lower: np.ndarray, upper: np.ndarray, mid: np.ndarray, dates: np.ndarray) -> np.ndarray:
    pos = np.zeros(len(c), int)
    p, day = 0, None
    for i in range(len(c)):
        if dates[i] != day:
            day, p = dates[i], 0
        if np.isnan(mid[i]):
            continue
        if p == 1 and c[i] >= mid[i] or p == -1 and c[i] <= mid[i]:
            p = 0
        if p == 0:
            if c[i] < lower[i]:
                p = 1
            elif c[i] > upper[i]:
                p = -1
        pos[i] = p
    return pos


def _orb(d: pd.DataFrame, bars: int = 6) -> np.ndarray:
    pos = np.zeros(len(d), int)
    C, dates = d.Close.values, d.date.values
    g = d.groupby("date")
    bn = g.cumcount().values
    orh = g.High.transform(lambda x: x.iloc[:bars].max()).values
    orl = g.Low.transform(lambda x: x.iloc[:bars].min()).values
    p, done, day = 0, False, None
    for i in range(len(d)):
        if dates[i] != day:
            day, p, done = dates[i], 0, False
        if p == 1 and C[i] < orl[i] or p == -1 and C[i] > orh[i]:
            p = 0
        if p == 0 and not done and bn[i] >= bars:
            if C[i] > orh[i]:
                p, done = 1, True
            elif C[i] < orl[i]:
                p, done = -1, True
        pos[i] = p
    return pos


def positions(d: pd.DataFrame, key: str) -> np.ndarray:
    """Desired position (+1/0/-1) at each bar close for one signal."""
    c, dates = d.Close, d.date.values
    if key == "rsi":
        return _mean_revert(rsi(c).values, 30, 70, 50, dates)
    if key == "macd":
        m = _ema(c, 12) - _ema(c, 26)
        return np.sign(m - _ema(m, 9)).fillna(0).astype(int).values
    if key == "ema_cross":
        return np.sign(_ema(c, 9) - _ema(c, 21)).fillna(0).astype(int).values
    if key == "supertrend":
        return supertrend_dir(d)
    if key == "bollinger":
        mid = c.rolling(20).mean()
        sd = c.rolling(20).std(ddof=0)
        return _band_revert(c.values, (mid - 2 * sd).values, (mid + 2 * sd).values, mid.values, dates)
    if key == "stochastic":
        ll, hh = d.Low.rolling(14).min(), d.High.rolling(14).max()
        k = (100 * (c - ll) / (hh - ll).replace(0, np.nan)).rolling(3).mean()
        return _mean_revert(k.values, 20, 80, 50, dates)
    if key == "orb":
        return _orb(d)
    if key == "vwap":
        tp = (d.High + d.Low + c) / 3
        twap = tp.groupby(d.date).cumsum() / (d.groupby("date").cumcount() + 1)
        return np.sign(c - twap).astype(int).values
    if key == "heikin_ashi":
        hc = ((d.Open + d.High + d.Low + c) / 4).values
        ho = np.empty(len(d))
        ho[0] = (d.Open.iloc[0] + c.iloc[0]) / 2
        for i in range(1, len(d)):
            ho[i] = (ho[i - 1] + hc[i - 1]) / 2
        return np.sign(hc - ho).astype(int)
    raise KeyError(key)


def run(d: pd.DataFrame, key: str, ctx: pd.DataFrame | None = None, day_filter: bool = False,
        cost: float = 0.0003) -> pd.DataFrame:
    """Trades for one signal. d: 5-minute bars from srt.to_5min()."""
    pos = positions(d, key).astype(int)
    times = d.index.time
    for i in np.flatnonzero([t >= NO_NEW_FROM for t in times]):
        if i and pos[i] != pos[i - 1]:
            pos[i] = 0 if pos[i - 1] == 0 or np.sign(pos[i]) != np.sign(pos[i - 1]) else pos[i - 1]
    late = np.array([t >= FLAT_FROM for t in times])
    pos[late] = 0
    if day_filter:
        if ctx is None:
            ctx = SRT.daily_context(d)
        narrow = (ctx.cpr_rank.reindex(d.date.values).values <= 0.5) & ctx.cpr_valid.reindex(d.date.values).values
        pos[~narrow.astype(bool)] = 0
    x = d.copy()
    x["pos"] = pos
    return SRT.trades_from(x, SRT.Params(cost=cost))


def stats(t: pd.DataFrame, days: int) -> dict:
    t = t[~t.open] if len(t) else t
    if t.empty:
        return {"trades": 0}
    x = t.pct
    w, l = x[x > 0], x[x <= 0]
    daily = t.groupby("date").pct.sum()
    eq = daily.cumsum()
    return {"trades": int(len(t)), "trades_per_day": round(len(t) / max(days, 1), 2),
            "win_rate": round(float((x > 0).mean() * 100), 1), "avg_net_pct": round(float(x.mean()), 4),
            "total_net_pct": round(float(x.sum()), 2),
            "profit_factor": round(float(w.sum() / abs(l.sum())), 3) if len(l) and l.sum() else None,
            "max_dd_pct": round(float((eq - eq.cummax()).min()), 2),
            "losing_days_pct": round(float((daily < 0).sum() / max(days, 1) * 100), 1)}


def verdict(s: dict) -> str:
    pf = s.get("profit_factor")
    if not s.get("trades") or pf is None:
        return "No trades"
    if pf < 0.95:
        return "Lost money"
    if pf <= 1.05:
        return "Break-even"
    return "Made money"
