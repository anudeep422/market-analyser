"""Check now: every NIFTY 50 stock through the tested intraday rules at once.

Pure functions (no Streamlit): app.py downloads the data and draws the page.
Rules, in order (see stock_check.intraday): trend-friendly day, one loss and done, SRT signal, market agreement on the
signal candle, same direction as the day's first clean signal (no flip), on time (not LATE).

Evidence for the "no flip" rule (60-day stock test 2026-09-11..12-10, 0.10% cost, signals with market agreement):
  same direction as the day's first agreeing signal: 548 trades PF 1.24 (halves 1.26 / 1.21)
  opposite direction ("flip"):                       119 trades PF 0.51 (halves 0.44 / 0.56)
On NIFTY alone (9 years) flips made no difference, so the rule is for stocks only.
"""

from __future__ import annotations

import pandas as pd

import market_breadth as MBR
import srt as SRT
import srt_simple as SS
import stock_check as SC

ACTION_ORDER = {"TRADE BUY": 0, "TRADE SELL": 0, "LATE": 1, "SKIP": 2, "WAIT": 3, "NO TRADE": 4}


def compute_all(intra: dict[str, pd.DataFrame], daily: dict[str, pd.DataFrame], today: pd.Timestamp,
                p: SRT.Params) -> dict[str, tuple]:
    """{symbol: (bars, trades, ctx)} for stocks that have today's candles. Daily history is cut before today
    (today's daily candle isn't finished, and CPR uses yesterday)."""
    out = {}
    for t, raw in intra.items():
        d = daily.get(t)
        if raw is None or raw.empty or d is None or d.empty:
            continue
        try:
            dd = d.copy()
            dd.index = pd.DatetimeIndex(dd.index).tz_localize(None) if pd.DatetimeIndex(dd.index).tz is not None else pd.DatetimeIndex(dd.index)
            dd = dd[dd.index.normalize() < today]
            bars, trades, ctx = SRT.compute(SRT.to_5min(raw[["Open", "High", "Low", "Close"]]), p,
                                            SRT.daily_context_from_daily(dd))
        except Exception:  # noqa: BLE001
            continue
        if len(bars) and bars.date.max() == today:
            out[t.replace(".NS", "")] = (bars, trades, ctx)
    return out


def breadth_today(results: dict[str, tuple], today: pd.Timestamp) -> pd.Series:
    series = {s: MBR.above_twap(b[b.date == today]) for s, (b, _, _) in results.items()}
    return MBR.breadth(series).dropna()


def day_direction(results: dict[str, tuple], br: pd.Series, today: pd.Timestamp) -> dict | None:
    """The day's first clean signal: earliest stock signal today that the market agreed with (tie: narrower CPR)."""
    best = None
    for s, (bars, trades, ctx) in results.items():
        t = trades[trades.date == today] if len(trades) else trades
        if not len(t) or today not in ctx.index:
            continue
        cpr = float(ctx.loc[today, "cpr_rank"])
        for r in t.itertuples():
            v = MBR.verdict(int(r.side), MBR.at_signal(br, r.entry_time))
            if v != "agree":
                continue
            key = (pd.Timestamp(r.entry_time), cpr, s)
            if best is None or key < best[0]:
                best = (key, {"side": int(r.side), "symbol": s, "time": pd.Timestamp(r.entry_time).strftime("%H:%M"),
                              "entry": float(r.entry)})
    return best[1] if best else None


def scan(results: dict[str, tuple], today: pd.Timestamp, p: SRT.Params, risk: float = 800,
         capital: float = 80_000) -> tuple[pd.DataFrame, pd.Series, dict | None]:
    """One row per stock with the verdict and the numbers a trader needs."""
    br = breadth_today(results, today)
    share = float(br.iloc[-1]) if len(br) else None
    dd = day_direction(results, br, today)
    rows = []
    for s, (bars, trades, ctx) in results.items():
        stt = SRT.day_status(bars, ctx, today, p)
        if not stt:
            continue
        dt = trades[trades.date == today] if len(trades) else trades
        op = dt[dt.open] if len(dt) else dt
        sig = MBR.at_signal(br, op.entry_time.iloc[-1]) if len(op) else None
        r = SC.intraday(stt, int((bars.date == today).sum()), dt, share, p, True, share_signal=sig,
                        day_dir=dd["side"] if dd else None)
        close = float(stt["close"])
        buy_at, sell_at = max(stt["or_h"], stt["twap"]), min(stt["or_l"], stt["twap"])
        dist = min(abs(close - buy_at), abs(close - sell_at)) / close * 100 if close else None
        row = {"Stock": s, "Verdict": r["verdict"], "Why": r["why"], "Price": close, "CPR %": round(float(stt["cpr_pct"])),
               "Trend strength": None if pd.isna(stt["er"]) else round(float(stt["er"]), 2),
               "BUY above": round(buy_at, 2), "SELL below": round(sell_at, 2),
               "Distance %": None if dist is None else round(dist, 2), "Side": "", "Entry time": "", "Entry": None,
               "Stop": None, "Shares": None, "Risk ₹": None, "Market at signal": None if sig is None else round(sig * 100),
               "Result %": None}
        if len(op):
            o = op.iloc[-1]
            side = 1 if stt["position"] == "LONG" else -1
            row.update({"Side": "BUY" if side == 1 else "SELL", "Entry time": pd.Timestamp(o.entry_time).strftime("%H:%M"),
                        "Entry": round(float(o.entry), 2), "Stop": round(float(stt["stop"]), 2),
                        "Result %": round((close - float(o.entry)) * side / float(o.entry) * 100, 2)})
            z = SS.position_size(close, float(stt["stop"]), risk, capital)
            if z and z["shares"]:
                row.update({"Shares": z["shares"], "Risk ₹": round(z["loss_at_stop"])})
        row["closed"] = [(("BUY" if x.side == 1 else "SELL"), pd.Timestamp(x.entry_time).strftime("%H:%M"),
                          round(float(x.pct), 2)) for x in dt[~dt.open].itertuples()] if len(dt) else []
        rows.append(row)
    df = pd.DataFrame(rows)
    if len(df):
        df["_o"] = df.Verdict.map(ACTION_ORDER).fillna(9)
        df = df.sort_values(["_o", "Entry time", "Distance %"], na_position="last").drop(columns="_o")
    return df, br, dd
