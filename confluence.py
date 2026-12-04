"""Confluence — intraday BUY / SELL / NO TRADE at any moment of the session, with levels.

Every completed 5-minute bar gets a score from -100 (strong sell) to +100 (strong buy) built from
nine independent votes:

  trend      close vs VWAP (TWAP when there is no volume), EMA 9 vs EMA 21, close vs EMA 60 (≈ 15-min EMA 20),
             Supertrend (10, 3)
  momentum   RSI(14) above 55 / below 45, MACD histogram sign
  structure  close vs today's CPR (from yesterday), vs yesterday's high/low, vs the 30-min opening range

Two filters decide whether the move is tradable at all:
  strength   Kaufman efficiency ratio (12 bars) — is price actually moving, or chopping?
  day type   CPR width percentile (narrow CPR = trend day, from the SRT research)

A trade needs the score past the threshold, both filters, and room: the nearest support/resistance
level in the trade's direction must be at least `min_rr` times the risk away. Stop = the recent swing
(last 6 bars) with a 0.2 x ATR buffer, kept between 0.5 and 2.5 ATR. Targets = the next two levels.
Exit at the stop, at target 2, when the score flips against the trade, or flat by 15:10. Stop moves
to breakeven once target 1 is hit.

Settings (threshold 70, efficiency >= 0.50, narrow-CPR days only, no entries 12:00-13:15) were chosen on
NIFTY 2017-2022 out of 144 combinations and checked once on 2023 onward (reports/confluence_research.md).

Signals are computed at the close of a bar and filled at the next bar's open. Research tool — not advice.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import time

import numpy as np
import pandas as pd

import srt as SRT

WEIGHTS = {"vwap": 15, "ema": 12, "htf": 12, "supertrend": 12, "rsi": 10, "macd": 9,
           "cpr": 10, "prevday": 10, "orange": 10}
LABELS = {"vwap": "Price vs VWAP", "ema": "EMA 9 vs EMA 21", "htf": "Higher-timeframe trend (EMA 60)",
          "supertrend": "Supertrend (10, 3)", "rsi": "RSI (14)", "macd": "MACD histogram",
          "cpr": "Price vs today's CPR", "prevday": "Yesterday's high / low", "orange": "30-min opening range"}


@dataclass(frozen=True)
class Params:
    threshold: float = 70.0       # |score| needed to enter (chosen on 2017-2022)
    er_len: int = 12
    er_th: float = 0.50           # efficiency ratio needed (0 = off)
    cpr_q: float = 0.5            # day filter: CPR width percentile must be <= this (1.0 = off)
    min_rr: float = 1.5           # room to the first level vs risk
    swing: int = 6
    atr_len: int = 14
    stop_min_atr: float = 0.5
    stop_max_atr: float = 2.5
    exit_on_flip: bool = True
    max_trades: int = 3
    or_bars: int = 6
    first_entry: time = time(9, 45)
    last_entry: time = time(14, 45)
    flat: time = time(15, 10)
    skip_lunch: bool = True
    lunch: tuple = (time(12, 0), time(13, 15))
    cost: float = 0.0003          # per round trip: NIFTY futures ~0.03%; stocks ~0.10% (SRT.STOCK_COST)
    sides: str = "both"           # "both" | "long"
    target_mode: str = "levels"   # "levels" (next S/R) | "r" (fixed R multiples 1.5R / 3R)


STOCK = Params(cost=SRT.STOCK_COST)


# ----------------------------------------------------------------- indicators

def to_5min(df: pd.DataFrame) -> pd.DataFrame:
    """Like srt.to_5min but keeps Volume when the source has it."""
    b = SRT.to_5min(df[["Open", "High", "Low", "Close"]])
    if "Volume" in df and len(b):
        v = df["Volume"].copy()
        if v.index.tz is not None:
            v.index = v.index.tz_convert("Asia/Kolkata").tz_localize(None)
        v = v[~v.index.duplicated(keep="last")].sort_index().between_time("09:15", "15:29")
        b["Volume"] = v.resample("5min", origin="start_day", offset="15min").sum().reindex(b.index).fillna(0)
    return b


def _ema(s: pd.Series, n: int) -> pd.Series:
    return s.ewm(span=n, adjust=False).mean()


def _rsi(c: pd.Series, n: int = 14) -> pd.Series:
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def _supertrend(h: np.ndarray, l: np.ndarray, c: np.ndarray, a: np.ndarray, k: float = 3.0) -> np.ndarray:
    n = len(c)
    mid = (h + l) / 2
    ub, lb = mid + k * a, mid - k * a
    fu, fl = ub.copy(), lb.copy()
    dirn = np.ones(n, int)
    for i in range(1, n):
        fu[i] = ub[i] if (ub[i] < fu[i - 1] or c[i - 1] > fu[i - 1]) else fu[i - 1]
        fl[i] = lb[i] if (lb[i] > fl[i - 1] or c[i - 1] < fl[i - 1]) else fl[i - 1]
        if dirn[i - 1] == 1:
            dirn[i] = -1 if c[i] < fl[i] else 1
        else:
            dirn[i] = 1 if c[i] > fu[i] else -1
    return dirn


def indicators(d: pd.DataFrame, p: Params = Params(), ctx: pd.DataFrame | None = None
               ) -> tuple[pd.DataFrame, pd.DataFrame]:
    """d: 5-min bars from srt.to_5min() (optional Volume column). Returns (bars with columns, daily ctx)."""
    d = d.copy()
    c = d.Close
    g = d.groupby("date")
    d["bar"] = g.cumcount()
    tp = (d.High + d.Low + c) / 3
    vol = d["Volume"] if "Volume" in d and d["Volume"].fillna(0).sum() > 0 else None
    if vol is not None:
        v = vol.fillna(0)
        cv = v.groupby(d.date).cumsum()
        d["VWAP"] = ((tp * v).groupby(d.date).cumsum() / cv.replace(0, np.nan)).fillna(
            tp.groupby(d.date).cumsum() / (d.bar + 1))
        d["RVOL"] = v / v.rolling(20).mean()
    else:
        d["VWAP"] = tp.groupby(d.date).cumsum() / (d.bar + 1)
        d["RVOL"] = np.nan
    d["EMA9"], d["EMA21"], d["EMA60"] = _ema(c, 9), _ema(c, 21), _ema(c, 60)
    d["RSI"] = _rsi(c)
    m = _ema(c, 12) - _ema(c, 26)
    d["MACDH"] = m - _ema(m, 9)
    d["ATR"] = SRT.atr(d, p.atr_len)
    d["ST"] = _supertrend(d.High.values, d.Low.values, c.values, d.ATR.values)
    d["ER"] = (c - c.shift(p.er_len)).abs() / c.diff().abs().rolling(p.er_len).sum()
    first = d.bar < p.or_bars
    d["OR_H"] = d.High.where(first).groupby(d.date).transform("max")
    d["OR_L"] = d.Low.where(first).groupby(d.date).transform("min")
    d["DAY_H"] = g.High.cummax()
    d["DAY_L"] = g.Low.cummin()
    d["SWING_L"] = d.Low.rolling(p.swing).min()
    d["SWING_H"] = d.High.rolling(p.swing).max()

    if ctx is None or ctx.empty:
        ctx = SRT.daily_context(d)
    else:
        ctx = SRT.extend_context(ctx, d)
    cx = ctx.reindex(d.date.values)
    for k in ("cpr_rank", "cpr_p", "cpr_bc", "cpr_tc", "prev_h", "prev_l", "prev_c"):
        d[k] = cx[k].values
    ph, pl, pc = d.prev_h, d.prev_l, d.prev_c
    P = (ph + pl + pc) / 3
    d["R1"], d["S1"] = 2 * P - pl, 2 * P - ph
    d["R2"], d["S2"] = P + (ph - pl), P - (ph - pl)
    d["R3"], d["S3"] = ph + 2 * (P - pl), pl - 2 * (ph - P)

    sg = np.sign
    votes = pd.DataFrame(index=d.index)
    votes["vwap"] = sg(c - d.VWAP)
    votes["ema"] = sg(d.EMA9 - d.EMA21)
    votes["htf"] = sg(c - d.EMA60)
    votes["supertrend"] = d.ST
    votes["rsi"] = np.where(d.RSI > 55, 1, np.where(d.RSI < 45, -1, 0))
    votes["macd"] = sg(d.MACDH)
    votes["cpr"] = np.where(c > d.cpr_tc, 1, np.where(c < d.cpr_bc, -1, 0))
    votes["prevday"] = np.where(c > ph, 1, np.where(c < pl, -1, 0))
    orok = d.bar >= p.or_bars - 1
    votes["orange"] = np.where(orok & (c > d.OR_H), 1, np.where(orok & (c < d.OR_L), -1, 0))
    votes = votes.fillna(0)
    d["SCORE"] = sum(votes[k] * w for k, w in WEIGHTS.items()) / sum(WEIGHTS.values()) * 100
    for k in WEIGHTS:
        d[f"v_{k}"] = votes[k].values
    return d, ctx


LEVEL_COLS = ["R3", "R2", "R1", "prev_h", "cpr_tc", "cpr_p", "cpr_bc", "prev_l", "S1", "S2", "S3",
              "OR_H", "OR_L", "DAY_H", "DAY_L"]
LEVEL_NAMES = {"R3": "R3", "R2": "R2", "R1": "R1", "prev_h": "Yesterday's high", "cpr_tc": "CPR top",
               "cpr_p": "Pivot", "cpr_bc": "CPR bottom", "prev_l": "Yesterday's low", "S1": "S1", "S2": "S2",
               "S3": "S3", "OR_H": "Opening-range high", "OR_L": "Opening-range low", "DAY_H": "Today's high",
               "DAY_L": "Today's low"}


def _levels_row(row) -> list[tuple[float, str]]:
    out = []
    for k in LEVEL_COLS:
        v = row[k]
        if pd.notna(v):
            out.append((float(v), LEVEL_NAMES[k]))
    return sorted(out)


def plan(row, side: int, p: Params = Params(), entry: float | None = None) -> dict | None:
    """Entry, stop and two targets for a trade in `side` from this bar. None when there's no room."""
    e = float(entry if entry is not None else row["Close"])
    a = float(row["ATR"])
    if not np.isfinite(a) or a <= 0:
        return None
    if side == 1:
        raw = float(row["SWING_L"]) - 0.2 * a
        risk = min(max(e - raw, p.stop_min_atr * a), p.stop_max_atr * a)
        stop = e - risk
    else:
        raw = float(row["SWING_H"]) + 0.2 * a
        risk = min(max(raw - e, p.stop_min_atr * a), p.stop_max_atr * a)
        stop = e + risk
    if p.target_mode == "r":
        t1, t2, n1, n2 = e + side * 1.5 * risk, e + side * 3 * risk, "1.5R", "3R"
    else:
        lv = [(v, n) for v, n in _levels_row(row) if side * (v - e) > 0.25 * risk]
        lv = sorted(lv, key=lambda x: side * (x[0] - e))
        if not lv:   # beyond every level: blue sky — use R multiples
            t1, t2, n1, n2 = e + side * 2 * risk, e + side * 3 * risk, "2R (no level ahead)", "3R"
        else:
            t1, n1 = lv[0]
            far = [x for x in lv[1:] if side * (x[0] - t1) > 0.5 * risk]
            t2, n2 = far[0] if far else (e + side * max(3 * risk, 1.5 * abs(t1 - e)), "extension")
    rr = side * (t1 - e) / risk
    if rr < p.min_rr:
        return {"ok": False, "side": side, "entry": e, "stop": stop, "t1": t1, "t2": t2, "t1_name": n1,
                "t2_name": n2, "risk": risk, "rr": rr}
    return {"ok": True, "side": side, "entry": e, "stop": stop, "t1": t1, "t2": t2, "t1_name": n1,
            "t2_name": n2, "risk": risk, "rr": rr}


def _gates(row, p: Params, ti: time) -> dict:
    er = row["ER"]
    rk = row["cpr_rank"]
    return {
        "time": p.first_entry <= ti <= p.last_entry and not (p.skip_lunch and p.lunch[0] <= ti < p.lunch[1]),
        "strength": p.er_th <= 0 or (pd.notna(er) and er >= p.er_th),
        "day": p.cpr_q >= 1 or (pd.notna(rk) and rk <= p.cpr_q),
    }


# ----------------------------------------------------------------- backtest

def compute(d: pd.DataFrame, p: Params = Params(), ctx: pd.DataFrame | None = None
            ) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Bars with indicators + signal/pos columns, trades, daily context."""
    b, ctx = indicators(d, p, ctx)
    n = len(b)
    O, H, L, C, S = (b[k].values for k in ("Open", "High", "Low", "Close", "SCORE"))
    dates = b.date.values
    times = b.index.time
    sig = np.array([""] * n, dtype=object)
    pos = np.zeros(n, int)
    rows = []
    cur = None        # open trade dict
    pend = None       # (side, plan) to fill at next open
    day, ntr = None, 0
    recs = b.to_dict("records")
    for i in range(n):
        if dates[i] != day:
            if cur is not None:      # safety: close at previous close
                _close(cur, b.index[i - 1], C[i - 1], "day end", rows, p)
                cur = None
            day, ntr, pend = dates[i], 0, None
        ti = times[i]
        # fill pending entry at this bar's open
        if pend is not None and cur is None:
            side, pl = pend
            e = O[i]
            shift = e - pl["entry"]
            cur = {"side": side, "entry_time": b.index[i], "entry": e, "stop": pl["stop"] + shift,
                   "t1": pl["t1"], "t2": pl["t2"], "risk": pl["risk"], "hit1": False}
            if side * (cur["t1"] - e) <= 0:      # gapped through target 1 at the open
                cur["hit1"] = True
                cur["stop"] = e
            ntr += 1
        pend = None
        # manage open trade within this bar (stop first = conservative)
        if cur is not None:
            s = cur["side"]
            lo, hi = (L[i], H[i]) if s == 1 else (H[i], L[i])
            if s * (lo - cur["stop"]) <= 0:
                _close(cur, b.index[i], cur["stop"] if s * (O[i] - cur["stop"]) > 0 else O[i],
                       "stop" if not cur["hit1"] else "breakeven", rows, p)
                cur, sig[i] = None, "exit"
            else:
                if not cur["hit1"] and s * (hi - cur["t1"]) >= 0:
                    cur["hit1"] = True
                    cur["stop"] = cur["entry"] if s * (cur["entry"] - cur["stop"]) > 0 else cur["stop"]
                if s * (hi - cur["t2"]) >= 0:
                    _close(cur, b.index[i], cur["t2"], "target 2", rows, p)
                    cur, sig[i] = None, "target"
        if cur is not None and ti >= p.flat:
            _close(cur, b.index[i], C[i], "15:10 flat", rows, p)
            cur, sig[i] = None, "flat"
        if cur is not None and p.exit_on_flip and cur["side"] * S[i] < 0 and abs(S[i]) >= p.threshold * 0.5:
            pend_exit = True
        else:
            pend_exit = False
        if pend_exit:
            nxt = O[i + 1] if i + 1 < n and dates[i + 1] == day else C[i]
            t_ = b.index[i + 1] if i + 1 < n and dates[i + 1] == day else b.index[i]
            _close(cur, t_, nxt, "score flipped", rows, p)
            cur, sig[i] = None, "exit"
        # new entry
        if cur is None and ntr < p.max_trades and i + 1 < n and dates[i + 1] == day:
            sc = S[i]
            side = 1 if sc >= p.threshold else -1 if sc <= -p.threshold else 0
            if side == -1 and p.sides == "long":
                side = 0
            if side:
                g = _gates(recs[i], p, ti)
                if all(g.values()):
                    pl = plan(recs[i], side, p)
                    if pl and pl["ok"]:
                        pend = (side, pl)
                        sig[i] = "buy" if side == 1 else "sell"
        pos[i] = cur["side"] if cur is not None else 0
    if cur is not None:
        cur.update(exit_time=pd.NaT, exit=C[-1], reason="open", open=True)
        rows.append(cur)
    b["signal"], b["pos"] = sig, pos
    return b, _trades_df(rows, p), ctx


def _close(cur, t, px, reason, rows, p):
    cur.update(exit_time=t, exit=float(px), reason=reason, open=False)
    rows.append(cur)


def _trades_df(rows, p: Params) -> pd.DataFrame:
    cols = ["date", "side", "entry_time", "entry", "exit_time", "exit", "reason", "points", "pct",
            "gross_pct", "r", "open"]
    if not rows:
        return pd.DataFrame(columns=cols)
    t = pd.DataFrame(rows)
    t["open"] = t["open"].fillna(False).astype(bool)
    t["points"] = t.side * (t.exit - t.entry)
    t["gross_pct"] = t.points / t.entry * 100
    t["pct"] = t.gross_pct - p.cost * 100
    t["r"] = t.points / t.risk
    t["date"] = pd.to_datetime(t.entry_time).dt.normalize()
    return t[cols]


def summary(t: pd.DataFrame) -> dict:
    t = t[~t.open] if len(t) else t
    if t.empty:
        return {"trades": 0, "win_rate": 0.0, "net_pct": 0.0, "avg_pct": 0.0, "gross_avg_pct": 0.0,
                "profit_factor": float("nan"), "max_dd_pct": 0.0, "avg_r": 0.0}
    w, l = t[t.pct > 0], t[t.pct <= 0]
    eq = t.groupby("date").pct.sum().cumsum()
    return {"trades": int(len(t)), "win_rate": float(len(w) / len(t) * 100), "net_pct": float(t.pct.sum()),
            "avg_pct": float(t.pct.mean()), "gross_avg_pct": float(t.gross_pct.mean()),
            "profit_factor": float(w.pct.sum() / abs(l.pct.sum())) if len(l) and l.pct.sum() else float("inf"),
            "max_dd_pct": float((eq - eq.cummax()).min()), "avg_r": float(t.r.mean())}


# ----------------------------------------------------------------- live status

def status(b: pd.DataFrame, trades: pd.DataFrame, p: Params = Params(), i: int = -1) -> dict:
    """What to do right now (at bar i): BUY / SELL / HOLD LONG / HOLD SHORT / NO TRADE, with reasons and levels."""
    row = b.iloc[i]
    t = b.index[i]
    ti = t.time()
    sc = float(row.SCORE)
    side = 1 if sc >= p.threshold else -1 if sc <= -p.threshold else 0
    if side == -1 and p.sides == "long":
        side = 0
    g = _gates(row, p, ti)
    today = trades[trades.date == row.date] if len(trades) else trades
    openpos = today[today.open] if len(today) else today
    votes = {k: int(row[f"v_{k}"]) for k in WEIGHTS}
    out = {"time": t, "close": float(row.Close), "score": sc, "votes": votes, "gates": g,
           "er": float(row.ER) if pd.notna(row.ER) else float("nan"),
           "cpr_pct": float(row.cpr_rank * 100) if pd.notna(row.cpr_rank) else float("nan"),
           "levels": _levels_row(row), "trades_today": int(len(today)), "plan": None}
    if len(openpos):
        o = openpos.iloc[-1]
        out["action"] = "HOLD LONG" if o.side == 1 else "HOLD SHORT"
        out["why"] = f"In a trade since {o.entry_time:%H:%M} at {o.entry:,.2f}."
        return out
    lean = 1 if sc > 0 else -1
    cand = plan(row, side if side else lean, p)
    out["plan"] = cand
    reasons = []
    if not g["time"]:
        lunch = p.skip_lunch and p.lunch[0] <= ti < p.lunch[1]
        reasons.append("lunch lull (no entries 12:00–13:15)" if lunch else
                       f"outside entry hours ({p.first_entry:%H:%M}–{p.last_entry:%H:%M})")
    if side == 0:
        reasons.append(f"score {sc:+.0f} is not strong enough (needs ±{p.threshold:.0f})")
    if not g["strength"]:
        reasons.append(f"price is choppy (efficiency {out['er']:.2f} < {p.er_th:.2f})")
    if not g["day"]:
        reasons.append(f"range day (CPR width percentile {out['cpr_pct']:.0f} > {p.cpr_q * 100:.0f})")
    if cand and not cand["ok"]:
        reasons.append(f"no room — {cand['t1_name']} is only {cand['rr']:.1f}× the risk away (needs {p.min_rr:.1f}×)")
    if len(today) >= p.max_trades:
        reasons.append(f"already {len(today)} trades today (max {p.max_trades})")
    if reasons:
        why = "; ".join(reasons)
        out["action"], out["why"] = "NO TRADE", why[0].upper() + why[1:] + "."
    else:
        out["action"] = "BUY" if side == 1 else "SELL"
        out["why"] = "All checks pass."
    return out


def with_params(p: Params, **kw) -> Params:
    return replace(p, **kw)
