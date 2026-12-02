"""Today's SRT setup for NSE stocks: day type (CPR width percentile), CPR levels, expiry flag and,
during market hours, the live SRT status. Runs on GitHub Actions (Yahoo works there).

    python scripts/srt_today.py [SYMBOL ...]      (default: NIFTY 50 stocks)
Outputs: srt_today.json, reports/srt_today.md
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import srt  # noqa: E402
from scripts.srt_stock_research import download  # noqa: E402


def setup(symbol: str, intraday: pd.DataFrame | None, daily: pd.DataFrame, today: pd.Timestamp) -> dict:
    p = srt.Params(cost=srt.STOCK_COST, expiry="monthly")
    ctx = srt.daily_context_from_daily(daily)
    d = srt.to_5min(intraday[["Open", "High", "Low", "Close"]]) if intraday is not None and len(intraday) else None
    if d is not None and len(d):
        done = d[d.date < today]
        if len(done):
            ctx = srt.extend_context(ctx, done, p.cpr_len)   # fill days the daily feed skipped
    D = pd.DataFrame({"H": ctx.day_high, "L": ctx.day_low, "C": ctx.day_close}).dropna()
    D = D[D.index < today]
    nan = float("nan")
    full = srt._ctx_from_daily_ohlc(pd.concat([D, pd.DataFrame({"H": [nan], "L": [nan], "C": [nan]}, index=[today])]),
                                   p.cpr_len)
    r = full.loc[today]
    out = {"symbol": symbol, "date": str(today.date()), "prev_date": str(D.index[-1].date()),
           "cpr_pct": round(float(r.cpr_rank) * 100, 1) if pd.notna(r.cpr_rank) else None,
           "narrow": bool(r.cpr_rank <= p.cpr_q) if pd.notna(r.cpr_rank) else False,
           "cpr_width_pct": round(float(r.cpr_width_pct), 3),
           "pivot": round(float(r.cpr_p), 2), "cpr_bc": round(float(r.cpr_bc), 2), "cpr_tc": round(float(r.cpr_tc), 2),
           "prev_h": round(float(r.prev_h), 2), "prev_l": round(float(r.prev_l), 2), "prev_c": round(float(r.prev_c), 2),
           "avg_range_20d_pct": round(float(((D.H - D.L) / D.C).tail(20).mean() * 100), 2),
           "expiry_today": today in srt.monthly_expiry_dates(list(D.index) + [today])}
    if d is not None and len(d):
        if d.date.max() == today:
            bars, trades, cx = srt.compute(d, p, ctx)
            st = srt.day_status(bars, cx, today, p)
            out["live"] = {"time": str(st["time"]), "close": round(st["close"], 2), "er": round(st["er"], 2),
                           "trending": st["trending"], "position": st["position"], "stop": st["stop"],
                           "or_h": round(st["or_h"], 2), "or_l": round(st["or_l"], 2), "twap": round(st["twap"], 2),
                           "or_complete": bool((bars.date == today).sum() >= p.or_bars),
                           "signals": [{"time": str(t), "signal": s} for t, s in
                                       bars[(bars.date == today) & bars.signal.ne("")].signal.items()]}
    return out


def report(rows: list[dict]) -> str:
    now = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M UTC")
    lines = ["# SRT — today's setup", "", f"_Generated {now}. Stock settings: cost 0.10%, monthly expiry rule._", "",
             "| Stock | Day type | CPR width pct-ile | Pivot | CPR zone | Prev high | Prev low | Prev close | Expiry | Live |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: (r["cpr_pct"] is None, r["cpr_pct"])):
        lv = r.get("live")
        live = (f"{lv['position']} · ER {lv['er']:.2f} · {lv['close']:,.2f} @ {lv['time'][11:16]}" if lv else "—")
        lines.append(f"| {r['symbol']} | {'**Trend day**' if r['narrow'] else 'Range day'} | {r['cpr_pct']} | {r['pivot']:,.2f} | "
                     f"{r['cpr_bc']:,.2f}–{r['cpr_tc']:,.2f} | {r['prev_h']:,.2f} | {r['prev_l']:,.2f} | {r['prev_c']:,.2f} | "
                     f"{'yes' if r['expiry_today'] else ''} | {live} |")
    return "\n".join(lines) + "\n"


def main():
    from scripts.pro_research import NIFTY50
    syms = [s.upper() for s in sys.argv[1:]] or NIFTY50
    tickers = [f"{s}.NS" for s in syms]
    today = pd.Timestamp.now(tz="Asia/Kolkata").tz_localize(None).normalize()
    daily = download(tickers, "2y", "1d")
    intraday = download(tickers, "5d", "5m")
    for t in tickers:
        if t in daily:
            print(t, "daily tail:\n", daily[t].tail(3))
        if t in intraday:
            print(t, "5m tail:\n", intraday[t].tail(3))
    rows = []
    for t in tickers:
        if t in daily:
            try:
                rows.append(setup(t[:-3], intraday.get(t), daily[t], today))
            except Exception as e:  # noqa: BLE001
                import traceback
                print("skip", t, repr(e))
                traceback.print_exc()
    (ROOT / "srt_today.json").write_text(json.dumps(rows, indent=1, default=str))
    (ROOT / "reports" / "srt_today.md").write_text(report(rows))
    print(json.dumps(rows, indent=1, default=str))


if __name__ == "__main__":
    main()
