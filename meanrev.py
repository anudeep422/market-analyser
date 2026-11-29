"""Short-term mean reversion (Larry Connors style) on daily data.

Buy a stock that is in a long-term uptrend (close > 200-day average) after a
sharp short-term dip, sell on the bounce. Long only (cash market).

Entries (signal at the close, buy at the NEXT open):
  rsi2_10 : RSI(2) < 10
  rsi2_5  : RSI(2) < 5
  ibs     : IBS < 0.2 and two lower closes in a row
Exits (signal at the close, sell at the NEXT open):
  sma5    : close above the 5-day average
  rsi70   : RSI(2) above 70
plus an optional 3×ATR stop and a 10-day time limit. Costs per round trip.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

import analysis as A


@dataclass(frozen=True)
class MRParams:
    entry: str = "rsi2_10"
    exit: str = "sma5"
    stop_atr: float = 0.0      # 0 = no stop (classic Connors)
    market_filter: bool = True  # NIFTY above its 200-DMA
    max_hold: int = 10
    cost_pct: float = 0.30     # delivery: STT both sides + charges + slippage

    def label(self) -> str:
        e = {"rsi2_10": "RSI(2)<10", "rsi2_5": "RSI(2)<5", "ibs": "IBS<0.2 + 2 down days"}[self.entry]
        x = {"sma5": "exit above 5-day avg", "rsi70": "exit RSI(2)>70"}[self.exit]
        return (f"{e} · {x} · " + (f"stop {self.stop_atr:g}×ATR" if self.stop_atr else "no stop")
                + (" · NIFTY filter" if self.market_filter else ""))


def features(df: pd.DataFrame, nifty: pd.DataFrame | None) -> pd.DataFrame:
    d = df.copy()
    c = d["Close"]
    d["SMA200"] = A.sma(c, 200)
    d["SMA5"] = A.sma(c, 5)
    d["RSI2"] = A.rsi(c, 2)
    d["ATR"] = A.atr(d)
    rng = (d["High"] - d["Low"]).replace(0, np.nan)
    d["IBS"] = ((c - d["Low"]) / rng).fillna(0.5)
    d["Down2"] = (c < c.shift()) & (c.shift() < c.shift(2))
    if nifty is not None and not nifty.empty:
        n = nifty["Close"].reindex(d.index).ffill()
        d["MktOK"] = n > A.sma(n, 200)
    else:
        d["MktOK"] = True
    return d


def entries(d: pd.DataFrame, p: MRParams) -> pd.Series:
    up = d["Close"] > d["SMA200"]
    if p.entry == "rsi2_10":
        sig = d["RSI2"] < 10
    elif p.entry == "rsi2_5":
        sig = d["RSI2"] < 5
    else:
        sig = (d["IBS"] < 0.2) & d["Down2"]
    sig = up & sig
    if p.market_filter:
        sig &= d["MktOK"].astype(bool)
    return sig.fillna(False)


def exits(d: pd.DataFrame, p: MRParams) -> pd.Series:
    if p.exit == "sma5":
        return (d["Close"] > d["SMA5"]).fillna(False)
    return (d["RSI2"] > 70).fillna(False)


def simulate(d: pd.DataFrame, p: MRParams = MRParams(), symbol: str = "") -> pd.DataFrame:
    en, ex = entries(d, p).to_numpy(), exits(d, p).to_numpy()
    o, l, c = d["Open"].to_numpy(), d["Low"].to_numpy(), d["Close"].to_numpy()
    atr, rsi2 = d["ATR"].to_numpy(), d["RSI2"].to_numpy()
    idx, n = d.index, len(d)
    trades, i = [], 0
    while i < n - 1:
        if not en[i]:
            i += 1
            continue
        entry, j0 = o[i + 1], i + 1
        stop = entry - p.stop_atr * atr[i] if p.stop_atr and not np.isnan(atr[i]) else None
        px, why, j_exit = None, None, None
        for j in range(j0, min(j0 + p.max_hold, n)):
            if stop is not None and l[j] <= stop:
                px, why, j_exit = min(o[j], stop), "Stop", j
                break
            if ex[j] and j + 1 < n:
                px, why, j_exit = o[j + 1], "Bounce exit", j + 1
                break
        if px is None:
            j_exit = min(j0 + p.max_hold, n - 1)
            px, why = (o[j_exit], "Time") if j_exit < n - 1 else (c[-1], "Open")
        gross = (px / entry - 1) * 100
        trades.append({"Symbol": symbol, "Signal date": idx[i], "Entry date": idx[j0],
                       "Exit date": idx[j_exit], "Entry": entry, "Exit": px, "Outcome": why,
                       "RSI2": float(rsi2[i]), "Gross %": gross, "Net %": gross - p.cost_pct,
                       "Days": j_exit - j0})
        i = j_exit
    return pd.DataFrame(trades)


def stats(t: pd.DataFrame) -> dict:
    t = t[t["Outcome"] != "Open"] if not t.empty else t
    if t.empty:
        return {"n": 0}
    win = t["Net %"] > 0
    gl = -t.loc[~win, "Net %"].sum()
    return {"n": int(len(t)), "win_rate": float(win.mean() * 100),
            "avg_net_pct": float(t["Net %"].mean()),
            "avg_win_pct": float(t.loc[win, "Net %"].mean()) if win.any() else None,
            "avg_loss_pct": float(t.loc[~win, "Net %"].mean()) if (~win).any() else None,
            "worst_pct": float(t["Net %"].min()),
            "profit_factor": float(t.loc[win, "Net %"].sum() / gl) if gl > 0 else None,
            "avg_days": float(t["Days"].mean())}


def account(trades: pd.DataFrame, slots: int = 10, capital: float = 100_000) -> dict:
    """Equal slots (capital/slots each, compounding on closed trades); when all
    slots are busy, new signals are skipped. Deepest-dip (lowest RSI2) first."""
    if trades.empty:
        return {"trades_taken": 0}
    t = trades[trades["Outcome"] != "Open"].sort_values(["Entry date", "RSI2"])
    equity, open_pos, curve, taken = capital, [], [], 0
    for _, tr in t.iterrows():
        still = []
        for pos in open_pos:
            if pos[0] <= tr["Entry date"]:
                equity += pos[1]
                curve.append((pos[0], equity))
            else:
                still.append(pos)
        open_pos = still
        if len(open_pos) >= slots:
            continue
        open_pos.append((tr["Exit date"], equity / slots * tr["Net %"] / 100))
        taken += 1
    for ex_d, pnl in sorted(open_pos, key=lambda x: x[0]):
        equity += pnl
        curve.append((ex_d, equity))
    s = pd.Series([v for _, v in curve], index=pd.to_datetime([d for d, _ in curve])).sort_index()
    yrs = max((s.index[-1] - pd.Timestamp(t["Entry date"].min())).days / 365.25, 0.1)
    return {"trades_taken": taken, "end_capital": float(s.iloc[-1]),
            "cagr_pct": float(((s.iloc[-1] / capital) ** (1 / yrs) - 1) * 100),
            "max_drawdown_pct": float((s / s.cummax().clip(lower=capital) - 1).min() * 100),
            "slots": slots}


def params_dict(p: MRParams) -> dict:
    return asdict(p)


GRID = [MRParams(entry=e, exit=x, stop_atr=s, market_filter=m)
        for e in ("rsi2_10", "rsi2_5", "ibs") for x in ("sma5", "rsi70")
        for s in (0.0, 3.0) for m in (True, False)]
