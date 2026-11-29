"""Intraday strategy lab: five different intraday ideas, one shared simulator.

Every strategy looks at one stock-day of 5-minute candles (with features from
intraday.features + add_market) and returns at most one entry per side:
    (bar_index_of_signal, side, stop, target)
The simulator enters at the NEXT bar's open, shifts stop/target by the entry
gap (risk stays the same), exits at stop / target / 15:10, costs included.
Stop is assumed hit first if both are touched in the same candle.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import time

import numpy as np
import pandas as pd

EXIT = time(15, 10)


@dataclass(frozen=True)
class LabParams:
    strategy: str
    rr: float = 2.0            # target = rr × risk (ignored by gap_fade, which targets the gap fill)
    gap_min: float = 1.0       # % gap for gap strategies
    breakeven_r: float = 0.0   # move stop to entry at this R (0 = off)
    cost_pct: float = 0.15

    def label(self) -> str:
        s = f"{NAMES[self.strategy]} · target {self.rr:g}R"
        if self.strategy in ("gap_go", "gap_fade"):
            s = f"{NAMES[self.strategy]} · gap ≥{self.gap_min:g}%" + (
                "" if self.strategy == "gap_fade" else f" · target {self.rr:g}R")
        if self.breakeven_r:
            s += f" · breakeven at {self.breakeven_r:g}R"
        return s


NAMES = {"orb_wide": "Wide opening-range breakout", "gap_go": "Gap and go",
         "vwap_pullback": "VWAP pullback", "gap_fade": "Gap fade", "rs_leader": "Relative-strength leader"}


def _t(g: pd.DataFrame) -> np.ndarray:
    return np.array([x.time() for x in g.index])


# ------------------------------------------------------------ strategies

def orb_wide(g: pd.DataFrame, p: LabParams) -> list:
    """Break of the 9:15-9:30 range; stop at the OTHER side of the range."""
    out, t = [], _t(g)
    orh, orl = g["ORH"].iloc[0], g["ORL"].iloc[0]
    if not (pd.notna(orh) and pd.notna(orl)):
        return out
    width = (orh - orl) / orl * 100
    if not 0.3 <= width <= 2.0:              # skip tiny (noise) and huge (exhausted) ranges
        return out
    c, vwap, mkt, vol, va = (g[k].to_numpy() for k in ("Close", "VWAP", "Mkt", "Volume", "VolAvg"))
    done = set()
    for k in range(len(g) - 1):
        if not (time(9, 30) <= t[k] <= time(12, 0)):
            continue
        vok = not np.isnan(va[k]) and vol[k] > va[k]
        if 1 not in done and c[k] > orh and c[k] > vwap[k] and mkt[k] > 0 and vok:
            risk = c[k] - orl
            out.append((k, 1, orl, c[k] + p.rr * risk)); done.add(1)
        if -1 not in done and c[k] < orl and c[k] < vwap[k] and mkt[k] < 0 and vok:
            risk = orh - c[k]
            out.append((k, -1, orh, c[k] - p.rr * risk)); done.add(-1)
        if len(done) == 2:
            break
    return out


def gap_go(g: pd.DataFrame, p: LabParams) -> list:
    """Big gap that holds after 15 minutes: trade in the gap's direction."""
    pdc = g["PDC"].iloc[0]
    if pd.isna(pdc):
        return []
    t = _t(g)
    k = int(np.argmax(t >= time(9, 25)))      # the 9:25 candle closes at 9:30
    if t[k] < time(9, 25) or k >= len(g) - 1:
        return []
    gap = (g["Open"].iloc[0] / pdc - 1) * 100
    row = g.iloc[k]
    if gap >= p.gap_min and row["Close"] > row["VWAP"] and row["Close"] >= g["Open"].iloc[0] and row["Mkt"] > 0:
        stop = g["Low"].iloc[:k + 1].min()
        return [(k, 1, stop, row["Close"] + p.rr * (row["Close"] - stop))]
    if gap <= -p.gap_min and row["Close"] < row["VWAP"] and row["Close"] <= g["Open"].iloc[0] and row["Mkt"] < 0:
        stop = g["High"].iloc[:k + 1].max()
        return [(k, -1, stop, row["Close"] - p.rr * (stop - row["Close"]))]
    return []


def vwap_pullback(g: pd.DataFrame, p: LabParams) -> list:
    """Trend day (price held above VWAP since 9:45, EMA9>EMA20, NIFTY up):
    buy the first touch of VWAP between 10:30 and 13:30 that closes back above."""
    out, t = [], _t(g)
    c, lo, hi, vw = (g[k].to_numpy() for k in ("Close", "Low", "High", "VWAP"))
    e9, e20, mkt = g["EMA9"].to_numpy(), g["EMA20"].to_numpy(), g["Mkt"].to_numpy()
    start = int(np.argmax(t >= time(9, 45)))
    for side in (1, -1):
        for k in range(len(g) - 1):
            if not (time(10, 30) <= t[k] <= time(13, 30)):
                continue
            held = (c[start:k] > vw[start:k]).all() if side > 0 else (c[start:k] < vw[start:k]).all()
            trend = (e9[k] > e20[k] and mkt[k] > 0) if side > 0 else (e9[k] < e20[k] and mkt[k] < 0)
            touch = (lo[k] <= vw[k] * 1.001 and c[k] > vw[k]) if side > 0 else (hi[k] >= vw[k] * 0.999 and c[k] < vw[k])
            if held and trend and touch:
                if side > 0:
                    stop = min(lo[k], vw[k] * 0.997)
                    out.append((k, 1, stop, c[k] + p.rr * (c[k] - stop)))
                else:
                    stop = max(hi[k], vw[k] * 1.003)
                    out.append((k, -1, stop, c[k] - p.rr * (stop - c[k])))
                break
    return out


def gap_fade(g: pd.DataFrame, p: LabParams) -> list:
    """Big gap whose first 15 minutes go AGAINST the gap: bet on the gap filling."""
    pdc = g["PDC"].iloc[0]
    if pd.isna(pdc):
        return []
    t = _t(g)
    k = int(np.argmax(t >= time(9, 25)))
    if t[k] < time(9, 25) or k >= len(g) - 1:
        return []
    o = g["Open"].iloc[0]
    gap = (o / pdc - 1) * 100
    row = g.iloc[k]
    if gap >= p.gap_min and row["Close"] < o and row["Close"] < row["VWAP"]:
        return [(k, -1, g["High"].iloc[:k + 1].max(), pdc)]
    if gap <= -p.gap_min and row["Close"] > o and row["Close"] > row["VWAP"]:
        return [(k, 1, g["Low"].iloc[:k + 1].min(), pdc)]
    return []


def rs_leader(g: pd.DataFrame, p: LabParams, nifty_chg: pd.Series | None = None) -> list:
    """At 10:15: stock up ≥1% more than NIFTY from yesterday's close, above VWAP,
    NIFTY above its VWAP → buy. Stop = the day's low so far. Mirror for laggards."""
    pdc = g["PDC"].iloc[0]
    if pd.isna(pdc) or nifty_chg is None:
        return []
    t = _t(g)
    k = int(np.argmax(t >= time(10, 10)))
    if t[k] < time(10, 10) or k >= len(g) - 1:
        return []
    row = g.iloc[k]
    n = nifty_chg.get(g.index[k])
    if n is None or pd.isna(n):
        return []
    rs = (row["Close"] / pdc - 1) * 100 - n
    if rs >= 1.0 and row["Close"] > row["VWAP"] and row["Mkt"] > 0:
        stop = g["Low"].iloc[:k + 1].min()
        return [(k, 1, stop, row["Close"] + p.rr * (row["Close"] - stop))]
    if rs <= -1.0 and row["Close"] < row["VWAP"] and row["Mkt"] < 0:
        stop = g["High"].iloc[:k + 1].max()
        return [(k, -1, stop, row["Close"] - p.rr * (stop - row["Close"]))]
    return []


STRATEGIES = {"orb_wide": orb_wide, "gap_go": gap_go, "vwap_pullback": vwap_pullback,
              "gap_fade": gap_fade, "rs_leader": rs_leader}


# ------------------------------------------------------------- simulator

def simulate_day(g: pd.DataFrame, entries: list, p: LabParams, symbol: str = "") -> list[dict]:
    o, h, l, c = (g[k].to_numpy() for k in ("Open", "High", "Low", "Close"))
    t = _t(g)
    trades = []
    for k, side, stop, target in entries:
        if k + 1 >= len(g):
            continue
        sig_px = c[k]
        entry = o[k + 1]
        gap = entry - sig_px
        stop, target = stop + gap, target + gap
        risk = (entry - stop) * side
        if risk <= 0 or (target - entry) * side <= 0:
            continue
        cur, px, outcome, j_exit = stop, None, None, None
        for j in range(k + 1, len(g)):
            if t[j] >= EXIT:
                px, outcome, j_exit = o[j], "Time (15:10)", j
                break
            hit_stop = l[j] <= cur if side > 0 else h[j] >= cur
            hit_tgt = h[j] >= target if side > 0 else l[j] <= target
            if hit_stop:
                px = min(o[j], cur) if side > 0 else max(o[j], cur)
                outcome = "Breakeven" if (cur - entry) * side >= 0 else "Stop"
                j_exit = j
                break
            if hit_tgt:
                px = max(o[j], target) if side > 0 else min(o[j], target)
                outcome, j_exit = "Target", j
                break
            if p.breakeven_r:
                fav = (h[j] - entry) if side > 0 else (entry - l[j])
                if fav >= p.breakeven_r * risk:
                    cur = max(cur, entry) if side > 0 else min(cur, entry)
        if px is None:
            j_exit = len(g) - 1
            px, outcome = c[-1], "Day end"
        gross = side * (px / entry - 1) * 100
        trades.append({"Symbol": symbol, "Day": g.index[0].normalize(), "Strategy": p.strategy,
                       "Side": "BUY" if side > 0 else "SELL",
                       "Signal time": g.index[k].strftime("%H:%M"),
                       "Entry": entry, "Stop": stop, "Target": target,
                       "Exit time": g.index[j_exit].strftime("%H:%M"), "Exit": px,
                       "Outcome": outcome, "Risk %": risk / entry * 100,
                       "Gross %": gross, "Net %": gross - p.cost_pct,
                       "R": (side * (px - entry) - p.cost_pct / 100 * entry) / risk})
    return trades


def run(feats: dict[str, pd.DataFrame], p: LabParams, nifty_chg: pd.Series | None = None) -> pd.DataFrame:
    fn = STRATEGIES[p.strategy]
    rows = []
    for sym, d in feats.items():
        for _, g in d.groupby("Day", sort=True):
            if len(g) < 20:
                continue
            ent = fn(g, p, nifty_chg) if p.strategy == "rs_leader" else fn(g, p)
            if ent:
                rows += simulate_day(g, ent, p, sym)
    return pd.DataFrame(rows)


def nifty_change(nifty_feats: pd.DataFrame) -> pd.Series:
    """NIFTY % change from the previous day's close, per 5-minute bar."""
    return (nifty_feats["Close"] / nifty_feats["PDC"] - 1) * 100


def stats(t: pd.DataFrame) -> dict:
    if t is None or t.empty:
        return {"n": 0}
    win = t["Net %"] > 0
    gl = -t.loc[~win, "Net %"].sum()
    days = t["Day"].nunique()
    per_day = t.groupby("Day")["Net %"].mean()
    return {"n": int(len(t)), "days": int(days), "win_rate": float(win.mean() * 100),
            "avg_gross_pct": float(t["Gross %"].mean()), "avg_net_pct": float(t["Net %"].mean()),
            "avg_R": float(t["R"].mean()),
            "profit_factor": float(t.loc[win, "Net %"].sum() / gl) if gl > 0 else None,
            "green_days_pct": float((per_day > 0).mean() * 100) if len(per_day) else None}


GRID = (
    [LabParams("orb_wide", rr=r, breakeven_r=b) for r in (1.0, 1.5, 2.0) for b in (0.0, 1.0)]
    + [LabParams("gap_go", rr=r, gap_min=gm) for r in (1.0, 2.0) for gm in (1.0, 2.0)]
    + [LabParams("vwap_pullback", rr=r, breakeven_r=b) for r in (1.5, 2.0, 3.0) for b in (0.0, 1.0)]
    + [LabParams("gap_fade", gap_min=gm) for gm in (1.0, 1.5, 2.0, 3.0)]
    + [LabParams("rs_leader", rr=r) for r in (1.0, 2.0, 3.0)]
)
