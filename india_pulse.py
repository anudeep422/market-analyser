"""India Pulse — an intraday indicator built for the NSE.

Two parts, both on completed 5-minute candles (IST):

NBP (Nifty Breadth Pulse), 0..100
    Weighted % of NIFTY 50 stocks trading above their own intraday VWAP.
    Weights = each stock's median daily traded value (a liquidity proxy for
    index weight), so heavyweights count more. NBP Pulse = change over the
    last 3 candles (15 minutes).
      > 70 and rising  : broad buying (real up day)
      < 30 and falling : broad selling (real down day)
      30..70           : mixed / choppy day
      index up, NBP down: a few heavyweights holding the index up (warning)

SPS (Stock Pulse Score), -100..+100, for one stock
    0.30 × relative strength vs NIFTY today (in units of 1%)
  + 0.30 × distance from VWAP (in units of 5-minute ATR)
  + 0.20 × NBP agreement ((NBP - 50) / 50)
  + 0.20 × volume confirmation (cumulative volume vs the same time on the
           previous 20 days, signed by which side of VWAP the stock is on)
    each part clipped to -1..+1.

All values at a candle use only data up to that candle's close.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import time

import numpy as np
import pandas as pd

import intraday as I

EXIT = time(15, 10)


# --------------------------------------------------------------------- NBP

def weights_from(frames: dict[str, pd.DataFrame]) -> dict[str, float]:
    """Median daily traded value per stock, normalised to sum to 1."""
    w = {}
    for s, d in frames.items():
        if d.empty:
            continue
        tv = (d["Close"] * d["Volume"]).groupby(d.index.normalize()).sum()
        w[s] = float(tv.median()) if len(tv) else 0.0
    total = sum(w.values()) or 1.0
    return {s: v / total for s, v in w.items()}


def nbp(feats: dict[str, pd.DataFrame], weights: dict[str, float] | None = None) -> pd.DataFrame:
    """NBP and NBP Pulse per 5-minute timestamp. `feats` come from intraday.features."""
    above, wts = {}, {}
    for s, d in feats.items():
        if d.empty:
            continue
        above[s] = (d["Close"] > d["VWAP"]).astype(float)
        wts[s] = (weights or {}).get(s, 1.0)
    if not above:
        return pd.DataFrame(columns=["NBP", "NBP_Pulse", "Count"])
    a = pd.DataFrame(above)
    w = pd.Series(wts)
    present = a.notna()
    num = (a.fillna(0) * w).sum(axis=1)
    den = (present * w).sum(axis=1).replace(0, np.nan)
    out = pd.DataFrame({"NBP": (num / den * 100), "Count": present.sum(axis=1)})
    day = out.index.normalize()
    out["NBP_Pulse"] = out["NBP"] - out.groupby(day)["NBP"].shift(3)
    return out


def nbp_label(v: float | None, pulse: float | None = None) -> str:
    if v is None or pd.isna(v):
        return "—"
    if v >= 70:
        return "Broad buying" + (" (strengthening)" if pulse and pulse > 0 else "")
    if v <= 30:
        return "Broad selling" + (" (strengthening)" if pulse and pulse < 0 else "")
    return "Mixed / choppy — intraday edge is weakest here"


# --------------------------------------------------------------------- SPS

def tod_rvol(d: pd.DataFrame, lookback: int = 20) -> pd.Series:
    """Cumulative volume so far today ÷ average cumulative volume at the same
    clock time over the previous `lookback` days (no look-ahead)."""
    cum = d["Volume"].groupby(d["Day"]).cumsum()
    key = d.index.strftime("%H:%M")
    tab = pd.DataFrame({"cum": cum.values, "day": d["Day"].values, "t": key}, index=d.index)
    piv = tab.pivot_table(index="day", columns="t", values="cum", aggfunc="last")
    hist = piv.shift(1).rolling(lookback, min_periods=5).mean()      # previous days only
    look = hist.stack()
    base = pd.Series(look.values, index=pd.MultiIndex.from_tuples(look.index))
    idx = pd.MultiIndex.from_arrays([tab["day"].values, tab["t"].values])
    b = base.reindex(idx).to_numpy()
    return pd.Series(np.where(b > 0, tab["cum"].to_numpy() / b, np.nan), index=d.index)


def atr5(d: pd.DataFrame, n: int = 14) -> pd.Series:
    pc = d["Close"].shift()
    tr = pd.concat([d["High"] - d["Low"], (d["High"] - pc).abs(), (d["Low"] - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()


def sps(d: pd.DataFrame, nifty_chg: pd.Series | None, nbp_s: pd.Series | None) -> pd.DataFrame:
    """Stock Pulse Score and its parts for every candle of one stock."""
    out = pd.DataFrame(index=d.index)
    chg = (d["Close"] / d["PDC"] - 1) * 100
    nc = nifty_chg.reindex(d.index).ffill() if nifty_chg is not None else 0.0
    out["RS"] = (chg - nc).clip(-1, 1)
    a = atr5(d)
    out["VWAPd"] = ((d["Close"] - d["VWAP"]) / a / 2).clip(-1, 1)
    nb = nbp_s.reindex(d.index).ffill() if nbp_s is not None else pd.Series(50.0, index=d.index)
    out["Breadth"] = ((nb - 50) / 50).clip(-1, 1)
    rv = tod_rvol(d)
    side = np.sign(d["Close"] - d["VWAP"])
    out["Volume"] = ((rv - 1).clip(-1, 1) * side).fillna(0)
    out["SPS"] = 100 * (0.30 * out["RS"].fillna(0) + 0.30 * out["VWAPd"].fillna(0)
                        + 0.20 * out["Breadth"].fillna(0) + 0.20 * out["Volume"])
    out["ATR5"] = a
    out["NBP"] = nb
    out["RVOL"] = rv
    return out


# ------------------------------------------------------------- strategies

@dataclass(frozen=True)
class PulseParams:
    kind: str = "stock"          # "stock" (SPS) or "nifty" (NBP)
    entry: float = 60.0          # SPS threshold (stock) or NBP threshold (nifty)
    nbp_gate: float = 60.0       # stock trades need NBP ≥ gate (long) or ≤ 100-gate (short)
    rr: float = 2.0
    stop_atr: float = 1.5
    cost_pct: float = 0.15       # stocks; use ~0.05 for NIFTY futures

    def label(self) -> str:
        if self.kind == "nifty":
            return f"NIFTY on NBP · enter ≥{self.entry:g}/≤{100 - self.entry:g} · target {self.rr:g}R"
        return f"Stocks on SPS ≥{self.entry:g} · NBP gate {self.nbp_gate:g} · target {self.rr:g}R"


def _t(g):
    return np.array([x.time() for x in g.index])


def entries_stock(g: pd.DataFrame, s: pd.DataFrame, p: PulseParams) -> list:
    """First candle each side per day where SPS crosses the threshold with NBP agreeing."""
    out, t, done = [], _t(g), set()
    v, nb, a, c = s["SPS"].to_numpy(), s["NBP"].to_numpy(), s["ATR5"].to_numpy(), g["Close"].to_numpy()
    for k in range(1, len(g) - 1):
        if not (time(9, 45) <= t[k] <= time(13, 30)) or np.isnan(a[k]):
            continue
        if 1 not in done and v[k] >= p.entry and v[k - 1] < p.entry and nb[k] >= p.nbp_gate:
            stop = c[k] - p.stop_atr * a[k]
            out.append((k, 1, stop, c[k] + p.rr * (c[k] - stop))); done.add(1)
        if -1 not in done and v[k] <= -p.entry and v[k - 1] > -p.entry and nb[k] <= 100 - p.nbp_gate:
            stop = c[k] + p.stop_atr * a[k]
            out.append((k, -1, stop, c[k] - p.rr * (stop - c[k]))); done.add(-1)
        if len(done) == 2:
            break
    return out


def entries_nifty(g: pd.DataFrame, nb: pd.DataFrame, p: PulseParams) -> list:
    """NIFTY: enter when NBP crosses the threshold with a rising pulse.
    Pass `g` with an "ATR5" column computed on the full history (see atr5)."""
    out, t, done = [], _t(g), set()
    v = nb["NBP"].reindex(g.index).ffill().to_numpy()
    pu = nb["NBP_Pulse"].reindex(g.index).ffill().to_numpy()
    # ATR must come from the full history (previous days too), not just this day
    a = (g["ATR5"] if "ATR5" in g else atr5(g)).to_numpy()
    c = g["Close"].to_numpy()
    for k in range(1, len(g) - 1):
        if not (time(9, 45) <= t[k] <= time(13, 30)) or np.isnan(a[k]) or np.isnan(v[k]):
            continue
        if 1 not in done and v[k] >= p.entry and v[k - 1] < p.entry and (pu[k] or 0) > 0:
            stop = c[k] - p.stop_atr * a[k]
            out.append((k, 1, stop, c[k] + p.rr * (c[k] - stop))); done.add(1)
        if -1 not in done and v[k] <= 100 - p.entry and v[k - 1] > 100 - p.entry and (pu[k] or 0) < 0:
            stop = c[k] + p.stop_atr * a[k]
            out.append((k, -1, stop, c[k] - p.rr * (stop - c[k]))); done.add(-1)
        if len(done) == 2:
            break
    return out


def simulate(g: pd.DataFrame, entries: list, cost_pct: float, symbol: str = "") -> list[dict]:
    """Next-candle-open entry, stop-first on same-candle collisions, exit 15:10."""
    o, h, l, c = (g[k].to_numpy() for k in ("Open", "High", "Low", "Close"))
    t = _t(g)
    trades = []
    for k, side, stop, target in entries:
        entry = o[k + 1]
        gap = entry - c[k]
        stop, target = stop + gap, target + gap
        risk = (entry - stop) * side
        if risk <= 0:
            continue
        px, why, je = None, None, None
        for j in range(k + 1, len(g)):
            if t[j] >= EXIT:
                px, why, je = o[j], "Time (15:10)", j
                break
            if (l[j] <= stop) if side > 0 else (h[j] >= stop):
                px = min(o[j], stop) if side > 0 else max(o[j], stop)
                why, je = "Stop", j
                break
            if (h[j] >= target) if side > 0 else (l[j] <= target):
                px = max(o[j], target) if side > 0 else min(o[j], target)
                why, je = "Target", j
                break
        if px is None:
            je, px, why = len(g) - 1, c[-1], "Day end"
        gross = side * (px / entry - 1) * 100
        trades.append({"Symbol": symbol, "Day": g.index[0].normalize(),
                       "Side": "BUY" if side > 0 else "SELL", "Signal time": g.index[k].strftime("%H:%M"),
                       "Entry": entry, "Exit": px, "Outcome": why, "Gross %": gross,
                       "Net %": gross - cost_pct,
                       "R": (side * (px - entry) - cost_pct / 100 * entry) / risk})
    return trades


def nbp_at(nb: pd.DataFrame, ts) -> float | None:
    s = nb["NBP"]
    s = s[s.index <= ts]
    return float(s.iloc[-1]) if len(s) else None
