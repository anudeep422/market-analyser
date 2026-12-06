"""Paper-trading journal for every indicator signal in indicator_lab.py, on NIFTY 50 — forward only.

Runs after the close each trading day (daily mode in .github/workflows/pro.yml). For each signal and variant
(every signal / trend days only) it records that day's paper trades and a day row, even when there were no trades:
    reports/signal_journal.csv          trades
    reports/signal_days.csv             one row per (date, signal, variant)
    reports/signal_journal_summary.json live results vs the backtest's expectation
Rules are exactly the tested ones. Nothing before START is recorded, and recorded rows are never rewritten.

    python scripts/signal_journal.py [--start YYYY-MM-DD]
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import indicator_lab as IL  # noqa: E402
import srt as SRT  # noqa: E402
from scripts.srt_journal import completed_days  # noqa: E402

REPORTS = ROOT / "reports"
TRADES = REPORTS / "signal_journal.csv"
DAYS = REPORTS / "signal_days.csv"
SUMMARY = REPORTS / "signal_journal_summary.json"
START = "2026-12-07"
COST = 0.0003
VARIANTS = (("plain", False), ("day_filter", True))
TRADE_COLS = ["date", "signal", "variant", "side", "entry_time", "entry", "exit_time", "exit",
              "points", "gross_pct", "cost_pct", "net_pct"]
DAY_COLS = ["date", "signal", "variant", "day_type", "trades", "net_pct"]


def rows_for(d: pd.DataFrame, ctx: pd.DataFrame, days: list) -> tuple[list[dict], list[dict]]:
    trows, drows = [], []
    for s in IL.SIGNALS:
        for var, filt in VARIANTS:
            t = IL.run(d, s.key, ctx, filt, COST)
            for day in days:
                if day not in ctx.index or not bool(ctx.loc[day, "cpr_valid"]):
                    continue
                td = t[(t.date == day) & ~t.open] if len(t) else t
                for _, x in td.iterrows():
                    trows.append({"date": str(day.date()), "signal": s.key, "variant": var,
                                  "side": "LONG" if x.side == 1 else "SHORT",
                                  "entry_time": x.entry_time.strftime("%H:%M"), "entry": round(float(x.entry), 2),
                                  "exit_time": x.exit_time.strftime("%H:%M") if pd.notna(x.exit_time) else "",
                                  "exit": round(float(x.exit), 2), "points": round(float(x.points), 2),
                                  "gross_pct": round(float(x.gross_pct), 4), "cost_pct": round(COST * 100, 4),
                                  "net_pct": round(float(x.pct), 4)})
                rank = float(ctx.loc[day, "cpr_rank"])
                drows.append({"date": str(day.date()), "signal": s.key, "variant": var,
                              "day_type": "trend" if rank <= 0.5 else "range", "trades": int(len(td)),
                              "net_pct": round(float(td.pct.sum()), 4) if len(td) else 0.0})
    return trows, drows


def append(trows: list[dict], drows: list[dict]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Append only (date, signal, variant) keys not recorded yet; a day's trades are written with its day row."""
    old_d = pd.read_csv(DAYS, dtype=str) if DAYS.exists() else pd.DataFrame(columns=DAY_COLS)
    have = set(zip(old_d.date, old_d.signal, old_d.variant)) if len(old_d) else set()
    key = lambda r: (r["date"], r["signal"], r["variant"])  # noqa: E731
    new_d = [r for r in drows if key(r) not in have]
    new_keys = {key(r) for r in new_d}
    new_t = [r for r in trows if key(r) in new_keys]
    old_t = pd.read_csv(TRADES, dtype=str) if TRADES.exists() else pd.DataFrame(columns=TRADE_COLS)
    trades = pd.concat([old_t, pd.DataFrame(new_t, columns=TRADE_COLS).astype(str)], ignore_index=True)
    days = pd.concat([old_d, pd.DataFrame(new_d, columns=DAY_COLS).astype(str)], ignore_index=True)
    if len(trades):
        trades = trades.sort_values(["date", "signal", "variant", "entry_time"], kind="stable")
    if len(days):
        days = days.sort_values(["date", "signal", "variant"], kind="stable")
    trades.to_csv(TRADES, index=False)
    days.to_csv(DAYS, index=False)
    print(f"signal journal: +{len(new_t)} trades, +{len(new_d)} day rows (totals {len(trades)}, {len(days)})")
    return trades, days


def live_stats(t: pd.DataFrame, days_n: int) -> dict:
    if t.empty:
        return {"trades": 0, "days": days_n}
    x = t.net_pct.astype(float)
    w, l = x[x > 0], x[x <= 0]
    g = t.gross_pct.astype(float)
    gw, gl = g[g > 0].sum(), -g[g <= 0].sum()
    eq = t.assign(n=x).groupby("date").n.sum().cumsum()
    return {"trades": int(len(t)), "days": days_n, "win_rate": round(float((x > 0).mean() * 100), 1),
            "total_net_pct": round(float(x.sum()), 3), "avg_net_pct": round(float(x.mean()), 4),
            "profit_factor": round(float(w.sum() / abs(l.sum())), 3) if len(l) and l.sum() else None,
            "gross_profit_factor": round(float(gw / gl), 3) if gl else None,
            "max_dd_pct": round(float((eq - eq.cummax()).min()), 3)}


def summarize(trades: pd.DataFrame, days: pd.DataFrame) -> dict:
    exp = {}
    f = ROOT / "indicator_stats.json"
    if f.exists():
        exp = json.loads(f.read_text())["signals"]
    out = {"updated": datetime.now(timezone.utc).isoformat(timespec="minutes"), "start": START,
           "days_recorded": int(days.date.nunique()) if len(days) else 0, "signals": {}}
    for s in IL.SIGNALS:
        out["signals"][s.key] = {"name": s.name, "concept": s.concept}
        for var, _ in VARIANTS:
            t = trades[(trades.signal == s.key) & (trades.variant == var)] if len(trades) else trades
            dn = int(((days.signal == s.key) & (days.variant == var)).sum()) if len(days) else 0
            live = live_stats(t, dn)
            bt = exp.get(s.key, {}).get(var, {}).get("test", {})
            live["backtest"] = {k: bt.get(k) for k in ("trades_per_day", "win_rate", "profit_factor", "avg_net_pct")}
            out["signals"][s.key][var] = live
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default=START)
    a = ap.parse_args()
    now = pd.Timestamp.now(tz="Asia/Kolkata").tz_localize(None)
    d = SRT.to_5min(SRT.fetch_github_nifty(4))      # ~4 months: enough warm-up for every indicator and the CPR rank
    if d.empty:
        raise SystemExit("No NIFTY data")
    ctx = SRT.daily_context(d)
    days = completed_days(d, a.start, now)
    trows, drows = rows_for(d, ctx, days)
    trades, dd = append(trows, drows)
    summ = summarize(trades, dd)
    summ["start"] = a.start
    SUMMARY.write_text(json.dumps(summ, indent=1))
    print(json.dumps({k: {v: summ["signals"][k][v].get("trades") for v in ("plain", "day_filter")}
                      for k in summ["signals"]}))


if __name__ == "__main__":
    main()
