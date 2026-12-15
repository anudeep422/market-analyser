"""SRT live journal — the honest forward record.

Runs after the close each trading day (daily mode in .github/workflows/pro.yml). For NIFTY 50 and the
NIFTY 50 stocks it records, for each day since the journal started:
  * every SRT trade that day (entry/exit, points, net % after costs) -> reports/srt_journal.csv
  * the day type for every symbol, including days SRT stood aside   -> reports/srt_days.csv
  * the basket paper trade: only the day's FIRST stock signal     -> reports/srt_basket_journal.csv
and writes a summary vs the backtest's expectations             -> reports/srt_journal_summary.json

Rules are the published SRT rules, unchanged. Nothing is back-filled before START: forward only.
Already-recorded (date, symbol) pairs are never rewritten, so the record cannot be edited after the fact.

    python scripts/srt_journal.py [--start YYYY-MM-DD]
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import srt  # noqa: E402

REPORTS = ROOT / "reports"
TRADES = REPORTS / "srt_journal.csv"
DAYS = REPORTS / "srt_days.csv"
SUMMARY = REPORTS / "srt_journal_summary.json"
BASKET = REPORTS / "srt_basket_journal.csv"
BASKET_AGREE = REPORTS / "srt_basket_agree_journal.csv"
AGREE_START = "2026-12-14"    # market agreement rule fixed on 2026-12-12; counted from the next trading day
BASKET_START = "2026-12-11"   # rule fixed on 2026-12-10; only days after it count as live proof
CAPITAL = 80_000              # paper account for the basket: whole capital in the one trade of the day
BASKET_COLS = ["date", "symbol", "side", "entry_time", "entry", "exit_time", "exit", "shares",
               "net_pct", "net_rupees", "note"]
START = "2026-12-07"          # first trading day recorded (forward only)
TRADE_COLS = ["date", "symbol", "kind", "side", "entry_time", "entry", "exit_time", "exit",
              "points", "gross_pct", "cost_pct", "net_pct", "breadth"]   # breadth: from 2026-12-14
DAY_COLS = ["date", "symbol", "kind", "cpr_pct", "day_type", "expiry", "trades", "net_pct"]


def day_rows(symbol: str, kind: str, bars: pd.DataFrame, trades: pd.DataFrame, ctx: pd.DataFrame,
             p: srt.Params, days: list) -> tuple[list[dict], list[dict]]:
    """Journal rows for the given (completed) days of one symbol."""
    trows, drows = [], []
    for d in days:
        b = bars[bars.date == d]
        if b.empty or d not in ctx.index or not bool(ctx.loc[d, "cpr_valid"]):
            continue
        t = trades[(trades.date == d) & ~trades.open] if len(trades) else trades
        for _, x in t.iterrows():
            trows.append({"date": str(d.date()), "symbol": symbol, "kind": kind, "side": "LONG" if x.side == 1 else "SHORT",
                          "entry_time": x.entry_time.strftime("%H:%M"), "entry": round(float(x.entry), 2),
                          "exit_time": x.exit_time.strftime("%H:%M") if pd.notna(x.exit_time) else "",
                          "exit": round(float(x.exit), 2), "points": round(float(x.points), 2),
                          "gross_pct": round(float(x.gross_pct), 4), "cost_pct": round(p.cost * 100, 4),
                          "net_pct": round(float(x.pct), 4), "breadth": ""})
        rank = float(ctx.loc[d, "cpr_rank"])
        drows.append({"date": str(d.date()), "symbol": symbol, "kind": kind, "cpr_pct": round(rank * 100, 1),
                      "day_type": "trend" if rank <= p.cpr_q else "range", "expiry": bool(b.expiry.iloc[0]),
                      "trades": int(len(t)), "net_pct": round(float(t.pct.sum()), 4) if len(t) else 0.0})
    return trows, drows


def completed_days(bars: pd.DataFrame, start: str, now: pd.Timestamp) -> list:
    """Days on/after start that are finished (a day is finished once its 15:25 bar exists, or it is before today)."""
    out = []
    today = now.normalize()
    for d in sorted(bars.date.unique()):
        if d < pd.Timestamp(start):
            continue
        last = bars[bars.date == d].index.max()
        if d < today or last.time() >= pd.Timestamp("15:25").time():
            out.append(d)
    return out


def nifty_rows(start: str, now: pd.Timestamp):
    p = srt.Params()
    b = srt.to_5min(srt.fetch_github_nifty(4))
    if b.empty:
        print("NIFTY: no data")
        return [], []
    bars, trades, ctx = srt.compute(b, p)
    return day_rows("NIFTY 50", "index", bars, trades, ctx, p, completed_days(bars, start, now))


def stock_rows(start: str, now: pd.Timestamp, symbols: list[str], with_breadth: bool = False):
    from scripts.srt_stock_research import download
    p = srt.Params(cost=srt.STOCK_COST, expiry="monthly")
    tickers = [f"{s}.NS" for s in symbols]
    daily = download(tickers, "2y", "1d")
    intra = download(tickers, "1mo", "5m")
    import market_breadth as MBR
    trows, drows, above = [], [], {}
    for t in tickers:
        if t not in intra or t not in daily:
            print("missing", t)
            continue
        try:
            d = srt.to_5min(intra[t][["Open", "High", "Low", "Close"]])
            bars, trades, ctx = srt.compute(d, p, srt.daily_context_from_daily(daily[t]))
            above[t] = MBR.above_twap(bars)
            a, b_ = day_rows(t[:-3], "stock", bars, trades, ctx, p, completed_days(bars, start, now))
            trows += a
            drows += b_
        except Exception as e:  # noqa: BLE001
            print("skip", t, repr(e))
    br = MBR.breadth(above)
    for r in trows:
        ts = pd.Timestamp(f"{r['date']} {r['entry_time']}") - pd.Timedelta(minutes=5)
        v = br.get(ts)
        r["breadth"] = "" if v is None or pd.isna(v) else round(float(v), 3)
    return (trows, drows, br) if with_breadth else (trows, drows)


def append_new(path: Path, rows: list[dict], cols: list[str], key=("date", "symbol")) -> pd.DataFrame:
    """Append rows for (date, symbol) pairs not yet in the file. Existing rows are never changed."""
    old = pd.read_csv(path, dtype=str) if path.exists() else pd.DataFrame(columns=cols)
    have = set(zip(old["date"], old["symbol"])) if len(old) else set()
    new = pd.DataFrame([r for r in rows if (r["date"], r["symbol"]) not in have], columns=cols)
    out = pd.concat([old, new.astype(str)], ignore_index=True) if len(new) else old
    if len(out):
        out = out.sort_values(["date", "kind", "symbol"], kind="stable")
    out.to_csv(path, index=False)
    print(f"{path.name}: +{len(new)} rows (total {len(out)})")
    return out


def stats(t: pd.DataFrame) -> dict:
    if t.empty:
        return {"trades": 0}
    x = t.net_pct.astype(float)
    w, l = x[x > 0], x[x <= 0]
    eq = t.assign(n=x).groupby("date").n.sum().cumsum()
    return {"trades": int(len(t)), "win_rate": round(float((x > 0).mean() * 100), 1),
            "avg_net_pct": round(float(x.mean()), 4), "total_net_pct": round(float(x.sum()), 3),
            "profit_factor": round(float(w.sum() / abs(l.sum())), 3) if len(l) and l.sum() else None,
            "max_dd_pct": round(float((eq - eq.cummax()).min()), 3) if len(eq) else 0.0}


def _agrees(t: pd.DataFrame) -> pd.Series:
    import market_breadth as MBR
    b = pd.to_numeric(t.get("breadth", pd.Series(index=t.index, dtype=float)), errors="coerce")
    return pd.Series([MBR.verdict(1 if sd == "LONG" else -1, v) == "agree" for sd, v in zip(t.side, b)], index=t.index)


def basket(trades: pd.DataFrame, days: pd.DataFrame, agree_only: bool = False) -> pd.DataFrame:
    """The basket paper trade: each day take only the first stock signal (earliest entry; tie -> narrower CPR).
    agree_only: first signal that the market agrees with (see market_breadth.py), counted from AGREE_START.
    Built only from the frozen journal files, so it can never change after the fact."""
    rows = []
    if days.empty:
        return pd.DataFrame(columns=BASKET_COLS)
    st = trades[trades.kind == "stock"] if len(trades) else trades
    start = AGREE_START if agree_only else BASKET_START
    if agree_only and len(st):
        st = st[_agrees(st)]
    cpr = {(r.date, r.symbol): float(r.cpr_pct) for r in days[days.kind == "stock"].itertuples()}
    for d in sorted(days[days.kind == "stock"].date.unique()):
        t = st[st.date == d] if len(st) else st
        if t.empty:
            rows.append({"date": d, "symbol": "", "side": "", "entry_time": "", "entry": "", "exit_time": "",
                         "exit": "", "shares": 0, "net_pct": 0.0, "net_rupees": 0.0,
                         "note": "before rule was fixed (not counted)" if d < start else
                         "NO TRADE (no signal with market agreement)" if agree_only else "NO TRADE (no signal)"})
            continue
        t = t.assign(_c=[cpr.get((r.date, r.symbol), 999.0) for r in t.itertuples()])
        x = t.sort_values(["entry_time", "_c", "symbol"]).iloc[0]
        entry, net = float(x.entry), float(x.net_pct)
        sh = int(CAPITAL // entry)
        rows.append({"date": d, "symbol": x.symbol, "side": x.side, "entry_time": x.entry_time, "entry": x.entry,
                     "exit_time": x.exit_time, "exit": x.exit, "shares": sh, "net_pct": round(net, 4),
                     "net_rupees": round(sh * entry * net / 100, 2),
                     "note": "paper trade" if d >= start else "before rule was fixed (not counted)"})
    return pd.DataFrame(rows, columns=BASKET_COLS)


def summarize(trades: pd.DataFrame, days: pd.DataFrame) -> dict:
    out = {"updated": datetime.now(timezone.utc).isoformat(timespec="minutes"), "start": START,
           "days_recorded": int(days.date.nunique()) if len(days) else 0}
    for kind in ("index", "stock"):
        t = trades[trades.kind == kind] if len(trades) else trades
        dd = days[days.kind == kind] if len(days) else days
        s = stats(t)
        if len(dd):
            s["symbol_days"] = int(len(dd))
            s["trend_day_pct"] = round(float((dd.day_type == "trend").mean() * 100), 1)
            s["stood_aside_pct"] = round(float((dd.trades.astype(int) == 0).mean() * 100), 1)
        out[kind] = s
    # what the backtests led us to expect (for the live-vs-backtest comparison)
    exp = {}
    f = ROOT / "srt_stats.json"
    if f.exists():
        tt = json.loads(f.read_text())["periods"]["test"]["SRT"]
        exp["index"] = {"source": "NIFTY test period 2023+", "win_rate": tt["win_rate"],
                        "avg_net_pct": round(tt["net_pct"] / tt["trades"], 4) if tt["trades"] else None,
                        "profit_factor": tt["profit_factor"]}
    f = ROOT / "srt_stock_stats.json"
    if f.exists():
        a = json.loads(f.read_text()).get("aggregate", {}).get("srt", {})
        if a:
            exp["stock"] = {"source": "60-day stock test", "avg_net_pct_per_stock": a.get("avg_net_pct")}
    for key, agree, start in (("basket", False, BASKET_START), ("basket_agree", True, AGREE_START)):
        b = basket(trades, days, agree)
        b = b[b.date >= start]
        bt = b[b.symbol != ""]
        bs = stats(bt.assign(net_pct=bt.net_pct.astype(float))) if len(bt) else {"trades": 0}
        bs.update({"days": int(len(b)), "no_trade_days": int((b.symbol == "").sum()),
                   "total_rupees": round(float(b.net_rupees.astype(float).sum()), 2) if len(b) else 0.0,
                   "capital": CAPITAL, "counted_from": start})
        out[key] = bs
    exp["basket"] = {"source": "60-day test 2026-09-11..2026-12-10", "win_rate": 45.0,
                     "avg_net_pct": 0.087, "profit_factor": 1.23, "max_dd_pct": -3.12}
    out["expected"] = exp
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default=START)
    ap.add_argument("--no-stocks", action="store_true")
    a = ap.parse_args()
    now = pd.Timestamp.now(tz="Asia/Kolkata").tz_localize(None)
    trows, drows = nifty_rows(a.start, now)
    if not a.no_stocks:
        from scripts.pro_research import NIFTY50
        st, sd = stock_rows(a.start, now, NIFTY50)
        trows += st
        drows += sd
    # trades first: a day's trades are only written together with (or before) its day row
    days_done = {(r["date"], r["symbol"]) for r in drows}
    old_days = pd.read_csv(DAYS, dtype=str) if DAYS.exists() else pd.DataFrame(columns=DAY_COLS)
    have = set(zip(old_days["date"], old_days["symbol"])) if len(old_days) else set()
    trows = [r for r in trows if (r["date"], r["symbol"]) in days_done and (r["date"], r["symbol"]) not in have]
    trades = pd.read_csv(TRADES, dtype=str) if TRADES.exists() else pd.DataFrame(columns=TRADE_COLS)
    if trows:
        trades = pd.concat([trades, pd.DataFrame(trows, columns=TRADE_COLS).astype(str)], ignore_index=True)
        trades = trades.sort_values(["date", "kind", "symbol", "entry_time"], kind="stable")
    trades.to_csv(TRADES, index=False)
    print(f"{TRADES.name}: +{len(trows)} trades (total {len(trades)})")
    days = append_new(DAYS, drows, DAY_COLS)
    for path, agree in ((BASKET, False), (BASKET_AGREE, True)):
        b = basket(trades, days, agree)
        b.to_csv(path, index=False)
        print(f"{path.name}: {len(b)} days")
    summ = summarize(trades, days)
    SUMMARY.write_text(json.dumps(summ, indent=2))
    print(json.dumps(summ, indent=2))


if __name__ == "__main__":
    main()
