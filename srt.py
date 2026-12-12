"""Session Regime Trend (SRT) — intraday regime + breakout indicator for NIFTY 50.

Trades only when three independent filters agree the day is trending:
  1. Day:       today's CPR (from yesterday's H/L/C) is in the narrowest half of the last 60 days
  2. Bar:       Kaufman efficiency ratio (12 bars) >= 0.50
  3. Structure: close breaks the 30-min opening range AND is on the right side of the session TWAP
NSE timing: no entries before 09:45, in the 12:00-13:15 lunch lull, or after 13:30 on weekly-expiry
day; ATR(14) x 3.5 chandelier trail; max 2 entries a day; flat by 15:10.

Rules were chosen on 2017-2022 NIFTY 1-minute data and checked once on 2023-Nov 2026
(see reports/srt_research.md). Signals are computed at bar close and filled at the next bar's open.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import time

import numpy as np
import pandas as pd

STOCK_COST = 0.0010   # ~0.08% fees (brokerage, STT, exchange, stamp, GST) + ~0.02% slippage
GITHUB_DATA = "https://raw.githubusercontent.com/technovusin/nifty50-historical-data/main/1min"


@dataclass(frozen=True)
class Params:
    er_len: int = 12
    er_th: float = 0.50
    atr_len: int = 14
    k: float = 3.5
    or_bars: int = 6            # 6 x 5-min = 30-minute opening range
    max_trades: int = 2
    cpr_len: int = 60
    cpr_q: float = 0.5          # trade only if CPR width percentile <= this
    cost: float = 0.0003        # 0.03% per round trip (NIFTY futures); stocks ~0.10% -> STOCK_COST
    expiry: str = "nifty_weekly"  # "nifty_weekly" | "monthly" (stock F&O) | "none"
    lunch: tuple = (time(12, 0), time(13, 15))
    expiry_cut: time = time(13, 30)
    last_entry: time = time(14, 45)
    flat: time = time(15, 10)


# ----------------------------------------------------------------- data

def month_urls(end: pd.Timestamp, months: int) -> list[str]:
    """Monthly 1-min CSV URLs (the source uses monthly files from 2026, yearly before)."""
    urls = []
    for i in range(months - 1, -1, -1):
        p = (end.to_period("M") - i)
        if p.year >= 2026:
            urls.append(f"{GITHUB_DATA}/{p.year}/NIFTY50_1min_{p.year}-{p.month:02d}.csv")
        else:
            u = f"{GITHUB_DATA}/{p.year}/NIFTY50_1min_{p.year}.csv"
            if u not in urls:
                urls.append(u)
    return urls


def parse_1min(frames: list[pd.DataFrame]) -> pd.DataFrame:
    df = pd.concat(frames)
    df["Timestamp"] = pd.to_datetime(df["Timestamp"])
    df = df.drop_duplicates("Timestamp").set_index("Timestamp").sort_index()
    return df[["Open", "High", "Low", "Close"]]


def fetch_github_nifty(months: int = 5, end: pd.Timestamp | None = None) -> pd.DataFrame:
    """Last `months` of NIFTY 1-min candles from GitHub (updated each trading day after close)."""
    end = end or pd.Timestamp.now(tz="Asia/Kolkata").tz_localize(None)
    frames = []
    for u in month_urls(end, months + 1):   # +1: the current month's file may not exist yet
        try:
            frames.append(pd.read_csv(u, usecols=["Timestamp", "Open", "High", "Low", "Close"]))
        except Exception:  # noqa: BLE001 — missing month / network
            continue
    if not frames:
        return pd.DataFrame()
    return parse_1min(frames)


def to_5min(df: pd.DataFrame) -> pd.DataFrame:
    """1-min (or 5-min) OHLC -> 5-min bars 09:15..15:25 IST, tz-naive index, with a `date` column."""
    if df.empty:
        return df
    df = df.copy()
    if df.index.tz is not None:
        df.index = df.index.tz_convert("Asia/Kolkata").tz_localize(None)
    df = df[~df.index.duplicated(keep="last")].sort_index().between_time("09:15", "15:29")
    o = df.resample("5min", origin="start_day", offset="15min").agg(
        {"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    o = o.between_time("09:15", "15:25")
    o["date"] = o.index.normalize()
    return o


def merge_live(base5: pd.DataFrame, live: pd.DataFrame) -> pd.DataFrame:
    """Append live intraday days that are newer than the GitHub data."""
    if live is None or live.empty:
        return base5
    l5 = to_5min(live[["Open", "High", "Low", "Close"]])
    if base5.empty:
        return l5
    l5 = l5[l5.date > base5.date.max()]
    return pd.concat([base5, l5]).sort_index()


# ----------------------------------------------------------------- indicator

def expiry_dates(dates) -> set:
    """Weekly NIFTY expiry: Thursday until Aug-2025, Tuesday from Sep-2025;
    if that day is a holiday, the previous trading day. Latest (unfinished) week: the weekday itself."""
    ud = pd.Series(sorted(set(pd.to_datetime(dates))))
    exp = set()
    if ud.empty:
        return exp
    weeks = ud.dt.to_period("W")
    last = weeks.iloc[-1]
    for wk, g in ud.groupby(weeks):
        wd = 1 if g.iloc[0] >= pd.Timestamp("2025-09-01") else 3
        if wk == last:
            exp.update(g[g.dt.weekday == wd])
            continue
        cand = g[g.dt.weekday <= wd]
        if len(cand):
            exp.add(cand.iloc[-1])
    return exp


def monthly_expiry_dates(dates) -> set:
    """Stock F&O monthly expiry: last Thursday of the month until Aug-2025, last Tuesday from Sep-2025;
    if that day is a holiday, the previous trading day. Months whose expiry is after the data end are skipped."""
    ud = pd.Series(sorted(set(pd.to_datetime(dates))))
    exp = set()
    if ud.empty:
        return exp
    end = ud.iloc[-1]
    for per, g in ud.groupby(ud.dt.to_period("M")):
        last = per.to_timestamp(how="end").normalize()
        wd = 1 if last >= pd.Timestamp("2025-09-01") else 3
        target = last - pd.Timedelta(days=(last.weekday() - wd) % 7)
        if target > end:
            continue
        cand = g[g <= target]
        if len(cand):
            exp.add(cand.iloc[-1])
    return exp


def _ctx_from_daily_ohlc(D: pd.DataFrame, cpr_len: int) -> pd.DataFrame:
    P = (D.H + D.L + D.C) / 3
    BC = (D.H + D.L) / 2
    TC = 2 * P - BC
    w = (TC - BC).abs() / P
    wt = w.shift()
    rank = wt.rolling(cpr_len).apply(lambda x: (x[:-1] < x[-1]).mean(), raw=True)
    return pd.DataFrame({
        "cpr_rank": rank, "cpr_valid": rank.notna(),
        "cpr_p": P.shift(), "cpr_bc": np.minimum(BC, TC).shift(), "cpr_tc": np.maximum(BC, TC).shift(),
        "cpr_width_pct": wt * 100, "prev_h": D.H.shift(), "prev_l": D.L.shift(), "prev_c": D.C.shift(),
        "day_close": D.C, "day_high": D.H, "day_low": D.L,
    })


def daily_context_from_daily(daily: pd.DataFrame, cpr_len: int = 60) -> pd.DataFrame:
    """Context from a daily OHLC history (e.g. Yahoo 1-2 years), for symbols without long intraday data.
    Index: tz-naive dates. Days without enough history have NaN rank and are never traded."""
    if daily is None or daily.empty:
        return pd.DataFrame()
    x = daily.copy()
    idx = pd.DatetimeIndex(x.index)
    if idx.tz is not None:
        idx = idx.tz_convert("Asia/Kolkata").tz_localize(None)
    x.index = idx.normalize()
    x = x[~x.index.duplicated(keep="last")].dropna(subset=["High", "Low", "Close"])
    D = pd.DataFrame({"H": x.High, "L": x.Low, "C": x.Close})
    return _ctx_from_daily_ohlc(D, cpr_len)


def extend_context(ctx: pd.DataFrame, d: pd.DataFrame, cpr_len: int = 60) -> pd.DataFrame:
    """Add rows for intraday days missing from a daily context (e.g. today before the daily bar updates,
    or a day the daily feed skipped) using those days' intraday H/L/C, and recompute."""
    missing = sorted(set(d.date.unique()) - set(ctx.index))
    if not missing:
        return ctx
    g = d[d.date.isin(missing)].groupby("date")
    extra = pd.DataFrame({"H": g.High.max(), "L": g.Low.min(), "C": g.Close.last()})
    base = pd.DataFrame({"H": ctx.day_high, "L": ctx.day_low, "C": ctx.day_close}).dropna()
    D = pd.concat([base[~base.index.isin(extra.index)], extra]).sort_index()   # fill gaps anywhere, keep later days
    return _ctx_from_daily_ohlc(D, cpr_len)


def daily_context(d: pd.DataFrame, cpr_len: int = 60) -> pd.DataFrame:
    """Per day: CPR built from the previous day and its width percentile vs the previous days."""
    g = d.groupby("date")
    D = pd.DataFrame({"H": g.High.max(), "L": g.Low.min(), "C": g.Close.last()})
    P = (D.H + D.L + D.C) / 3
    BC = (D.H + D.L) / 2
    TC = 2 * P - BC
    w = (TC - BC).abs() / P
    wt = w.shift()
    rank = wt.rolling(cpr_len).apply(lambda x: (x[:-1] < x[-1]).mean(), raw=True)
    out = pd.DataFrame({
        "cpr_rank": rank.fillna(0.5), "cpr_valid": rank.notna(),
        "cpr_p": P.shift(), "cpr_bc": np.minimum(BC, TC).shift(), "cpr_tc": np.maximum(BC, TC).shift(),
        "cpr_width_pct": wt * 100, "prev_h": D.H.shift(), "prev_l": D.L.shift(), "prev_c": D.C.shift(),
        "day_close": D.C, "day_high": D.H, "day_low": D.L,
    })
    return out


def atr(d: pd.DataFrame, n: int) -> pd.Series:
    pc = d.Close.shift()
    tr = pd.concat([d.High - d.Low, (d.High - pc).abs(), (d.Low - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def compute(d: pd.DataFrame, p: Params = Params(), ctx: pd.DataFrame | None = None
            ) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """d: 5-min bars from to_5min(). ctx: optional daily context from daily_context_from_daily()
    (otherwise built from d itself). Returns (bars with indicator columns, trades, daily context)."""
    d = d.copy()
    c = d.Close
    d["ER"] = (c - c.shift(p.er_len)).abs() / c.diff().abs().rolling(p.er_len).sum()
    d["ATR"] = atr(d, p.atr_len)
    g = d.groupby("date")
    tp = (d.High + d.Low + c) / 3
    d["TWAP"] = tp.groupby(d.date).cumsum() / (g.cumcount() + 1)
    d["bar"] = g.cumcount()
    d["OR_H"] = g.High.transform(lambda x: x.iloc[:p.or_bars].max())
    d["OR_L"] = g.Low.transform(lambda x: x.iloc[:p.or_bars].min())
    if ctx is None or ctx.empty:
        ctx = daily_context(d, p.cpr_len)
    else:
        ctx = extend_context(ctx, d, p.cpr_len)
    cx = ctx.reindex(d.date.values)
    d["CPR_rank"] = cx.cpr_rank.values
    d["regime_ok"] = (d.ER >= p.er_th).values & (cx.cpr_rank.values <= p.cpr_q)
    exp = (expiry_dates(d.date) if p.expiry == "nifty_weekly" else
           monthly_expiry_dates(d.date) if p.expiry == "monthly" else set())
    isexp = d.date.isin(exp).values
    t = d.index.time

    C, H, L, TW, ER, A, OH, OL, BN, RK = (d[k].values for k in
                                          ("Close", "High", "Low", "TWAP", "ER", "ATR", "OR_H", "OR_L", "bar", "CPR_rank"))
    dates = d.date.values
    n = len(d)
    pos = np.zeros(n, int)
    stop = np.full(n, np.nan)
    sig = np.array([""] * n, dtype=object)
    cur, st_, ntr, day = 0, np.nan, 0, None
    for i in range(n):
        if dates[i] != day:
            day, cur, ntr, st_ = dates[i], 0, 0, np.nan
        ti = t[i]
        if ti >= p.flat:
            if cur:
                sig[i] = "flat"
            cur = 0
        elif cur == 1:
            st_ = max(st_, H[i] - p.k * A[i])
            if C[i] < st_:
                cur, sig[i] = 0, "exit"
        elif cur == -1:
            st_ = min(st_, L[i] + p.k * A[i])
            if C[i] > st_:
                cur, sig[i] = 0, "exit"
        if cur == 0 and BN[i] >= p.or_bars and ntr < p.max_trades and ti <= p.last_entry:
            ok = ER[i] >= p.er_th and RK[i] <= p.cpr_q
            if p.lunch[0] <= ti < p.lunch[1]:
                ok = False
            if isexp[i] and ti >= p.expiry_cut:
                ok = False
            if ok:
                if C[i] > OH[i] and C[i] > TW[i]:
                    cur, st_, sig[i] = 1, C[i] - p.k * A[i], "buy"
                    ntr += 1
                elif C[i] < OL[i] and C[i] < TW[i]:
                    cur, st_, sig[i] = -1, C[i] + p.k * A[i], "sell"
                    ntr += 1
        pos[i] = cur
        stop[i] = st_ if cur else np.nan
    d["pos"], d["stop"], d["signal"] = pos, stop, sig
    d["expiry"] = isexp
    return d, trades_from(d, p), ctx


def trades_from(d: pd.DataFrame, p: Params = Params()) -> pd.DataFrame:
    """Turn bar positions into trades: fill at the next bar's open; the day's last bar exits at its close."""
    pos = d.pos.values.copy()
    last = (d.groupby("date").cumcount(ascending=False) == 0).values
    pos[last] = 0
    held = np.r_[0, pos[:-1]]
    newday = np.r_[True, d.date.values[1:] != d.date.values[:-1]]
    held[newday] = 0
    rows, op = [], None
    O, Cl, idx = d.Open.values, d.Close.values, d.index
    for i in range(len(d)):
        h = held[i]
        if op and h != op["side"]:
            j = i - 1 if newday[i] else i
            px = Cl[j] if newday[i] else O[i]
            op.update(exit_time=idx[j] + pd.Timedelta(minutes=5) if newday[i] else idx[i], exit=px)
            rows.append(op)
            op = None
        if op is None and h != 0:
            op = {"side": int(h), "entry_time": idx[i], "entry": O[i]}
    if op:   # still open (live session)
        op.update(exit_time=pd.NaT, exit=Cl[-1], open=True)
        rows.append(op)
    if not rows:
        return pd.DataFrame(columns=["date", "side", "entry_time", "entry", "exit_time", "exit",
                                     "points", "pct", "gross_pct", "open"])
    t = pd.DataFrame(rows)
    t["open"] = t.get("open", False)
    t["open"] = t["open"].fillna(False).astype(bool)
    t["points"] = t.side * (t.exit - t.entry)
    t["pct"] = t.points / t.entry * 100 - p.cost * 100
    t["gross_pct"] = t.points / t.entry * 100
    t.insert(0, "date", t.entry_time.dt.normalize())
    return t


def summary(trades: pd.DataFrame) -> dict:
    t = trades[~trades.open] if len(trades) else trades
    if t.empty:
        return {"trades": 0, "win_rate": 0.0, "net_pct": 0.0, "net_points": 0.0,
                "avg_win": 0.0, "avg_loss": 0.0, "max_dd_pct": 0.0, "profit_factor": float("nan")}
    daily = t.groupby("date").pct.sum()
    eq = daily.cumsum()
    w, l = t[t.pct > 0], t[t.pct <= 0]
    return {"trades": len(t), "win_rate": len(w) / len(t) * 100, "net_pct": t.pct.sum(),
            "net_points": t.points.sum(), "avg_win": w.pct.mean() if len(w) else 0.0,
            "avg_loss": l.pct.mean() if len(l) else 0.0,
            "max_dd_pct": float((eq - eq.cummax()).min()) if len(eq) else 0.0,
            "profit_factor": w.pct.sum() / abs(l.pct.sum()) if len(l) and l.pct.sum() else float("inf")}


def day_status(bars: pd.DataFrame, ctx: pd.DataFrame, day, p: Params = Params()) -> dict:
    """Plain-language status for one day (the last bar of that day so far)."""
    b = bars[bars.date == day]
    if b.empty:
        return {}
    last = b.iloc[-1]
    cx = ctx.loc[day]
    narrow = bool(cx.cpr_rank <= p.cpr_q)
    return {
        "day_type": "Trend-friendly day (narrow CPR)" if narrow else "Sit-out day (wide CPR)",
        "narrow": narrow, "cpr_pct": float(cx.cpr_rank * 100) if pd.notna(cx.cpr_rank) else float("nan"),
        "cpr_valid": bool(cx.cpr_valid),
        "er": float(last.ER) if pd.notna(last.ER) else float("nan"), "trending": bool(last.ER >= p.er_th),
        "position": {1: "LONG", -1: "SHORT"}.get(int(last.pos), "FLAT"),
        "stop": float(last.stop) if pd.notna(last.stop) else None,
        "expiry": bool(last.expiry), "close": float(last.Close), "time": b.index[-1],
        "or_h": float(last.OR_H), "or_l": float(last.OR_L), "twap": float(last.TWAP),
        "atr": float(last.ATR) if pd.notna(last.ATR) else float("nan"),
        "signals_today": int((b.signal.isin(["buy", "sell"])).sum()),
    }
