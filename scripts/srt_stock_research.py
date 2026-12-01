"""SRT vs Heikin Ashi on NIFTY 50 stocks — ~60 days of 5-minute data (all Yahoo serves for free).

Same SRT rules as the NIFTY version (nothing re-tuned), with stock-level costs (0.10% per round trip:
~0.08% fees + ~0.02% slippage) and the monthly F&O expiry instead of NIFTY's weekly one.
The CPR filter uses 2 years of daily history so every intraday day can be judged.

60 days is a thin sample: use it to rule stocks OUT, not to prove one is good.
Runs on GitHub Actions (Yahoo works there):  python scripts/srt_stock_research.py
Outputs: srt_stock_stats.json, reports/srt_stock_research.md
"""

from __future__ import annotations

import json
import sys
import time as _time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import srt  # noqa: E402

REPORTS = ROOT / "reports"
COSTS = (0.0005, srt.STOCK_COST)
MIN_TRADES = 5


def heikin_ashi_pos(d: pd.DataFrame, confirm: int = 1) -> pd.DataFrame:
    hc = ((d.Open + d.High + d.Low + d.Close) / 4).values
    ho = np.empty(len(d))
    ho[0] = (d.Open.iloc[0] + d.Close.iloc[0]) / 2
    for i in range(1, len(d)):
        ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    col = pd.Series(np.sign(hc - ho), d.index)
    if confirm > 1:
        s = col.rolling(confirm).sum()
        col = pd.Series(np.where(s == confirm, 1, np.where(s == -confirm, -1, np.nan)), d.index).ffill().fillna(0)
    x = d.copy()
    x["pos"] = col.astype(int).values
    return x


def evaluate(symbol: str, intraday: pd.DataFrame, daily: pd.DataFrame) -> dict | None:
    """One stock: SRT and Heikin Ashi results at stock-level cost, plus SRT at a lower cost."""
    d = srt.to_5min(intraday[["Open", "High", "Low", "Close"]])
    if d.empty or d.date.nunique() < 20:
        return None
    ctx = srt.daily_context_from_daily(daily)
    if ctx.empty:
        return None
    p = srt.Params(cost=srt.STOCK_COST, expiry="monthly")
    bars, tr, ctx = srt.compute(d, p, ctx)
    valid = set(ctx.index[ctx.cpr_valid])
    days = d.date[d.date.isin(valid)].unique()
    tr = tr[tr.date.isin(valid)]
    out = {"symbol": symbol, "days": int(len(days)),
           "from": str(pd.Timestamp(min(days)).date()) if len(days) else None,
           "to": str(pd.Timestamp(max(days)).date()) if len(days) else None}
    s = srt.summary(tr)
    gross = float(tr[~tr.open].gross_pct.sum()) if len(tr) else 0.0
    out["srt"] = {**{k: round(float(v), 3) for k, v in s.items() if k != "trades"}, "trades": int(s["trades"]),
                  "gross_pct": round(gross, 3),
                  "net_at_0.05": round(gross - s["trades"] * COSTS[0] * 100, 3)}
    dd = d[d.date.isin(valid)]
    for name, conf in (("ha_flip", 1), ("ha_3confirm", 3)):
        ht = srt.trades_from(heikin_ashi_pos(dd, conf), p)
        hs = srt.summary(ht)
        out[name] = {"net_pct": round(float(hs["net_pct"]), 3), "max_dd_pct": round(float(hs["max_dd_pct"]), 3),
                     "trades": int(hs["trades"]), "win_rate": round(float(hs["win_rate"]), 1)}
    out["verdict"] = verdict(out)
    return out


def verdict(r: dict) -> str:
    s = r["srt"]
    if s["trades"] < MIN_TRADES:
        return "too few trades"
    if s["net_pct"] > 0 and s["profit_factor"] > 1.1:
        return "held up"
    if s["net_at_0.05"] > 0:
        return "only at low cost"
    return "lost money"


def download(tickers: list[str], period: str, interval: str) -> dict[str, pd.DataFrame]:
    import yfinance as yf
    out = {}
    for i in range(0, len(tickers), 10):
        part, raw = tickers[i:i + 10], pd.DataFrame()
        for attempt in range(3):
            try:
                raw = yf.download(part, period=period, interval=interval, group_by="ticker",
                                  auto_adjust=False, progress=False, threads=False)
                break
            except Exception as e:  # noqa: BLE001
                print("download error", part, e)
                _time.sleep(5 * (attempt + 1))
        for t in part:
            try:
                df = raw[t] if isinstance(raw.columns, pd.MultiIndex) else raw
            except KeyError:
                continue
            df = df[["Open", "High", "Low", "Close"]].dropna(subset=["Close"])
            if len(df):
                out[t] = df
        _time.sleep(1.5)
    return out


def run(intraday: dict[str, pd.DataFrame], daily: dict[str, pd.DataFrame]) -> dict:
    rows = []
    for t, df in intraday.items():
        if t not in daily:
            continue
        r = evaluate(t.replace(".NS", ""), df, daily[t])
        if r:
            rows.append(r)
    rows.sort(key=lambda r: r["srt"]["net_pct"], reverse=True)
    agg = {}
    if rows:
        for k, f in (("srt", lambda r: r["srt"]), ("ha_flip", lambda r: r["ha_flip"]),
                     ("ha_3confirm", lambda r: r["ha_3confirm"])):
            agg[k] = {"avg_net_pct": round(float(np.mean([f(r)["net_pct"] for r in rows])), 3),
                      "avg_max_dd_pct": round(float(np.mean([f(r)["max_dd_pct"] for r in rows])), 3),
                      "total_trades": int(sum(f(r)["trades"] for r in rows)),
                      "stocks_positive": int(sum(f(r)["net_pct"] > 0 for r in rows))}
        agg["srt_beats_ha3_loss"] = int(sum(r["srt"]["net_pct"] > r["ha_3confirm"]["net_pct"] for r in rows))
        agg["verdicts"] = {v: int(sum(r["verdict"] == v for r in rows))
                           for v in ("held up", "only at low cost", "lost money", "too few trades")}
    return {"generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "cost_pct": srt.STOCK_COST * 100, "stocks": len(rows), "aggregate": agg,
            "results": {r["symbol"]: r for r in rows}}


def write_report(o: dict):
    a = o["aggregate"]
    if not o["stocks"]:
        (REPORTS / "srt_stock_research.md").write_text("# SRT on stocks\n\nNo data downloaded.\n")
        return
    rng = next(iter(o["results"].values()))
    lines = [f"# SRT on NIFTY 50 stocks — 60-day test",
             "",
             f"{o['stocks']} stocks · 5-minute bars ≈ {rng['from']} → {rng['to']} · cost {o['cost_pct']:.2f}% per round trip "
             "(SRT rules unchanged from the NIFTY version; monthly expiry rule). **60 days is a thin sample** — it can rule a "
             "stock out but cannot prove one is good.",
             "",
             "## All stocks (average per stock)",
             "",
             "| System | Avg net % | Avg max drawdown % | Total trades | Stocks with profit |",
             "|---|---|---|---|---|"]
    for k, n in (("srt", "**SRT**"), ("ha_flip", "Heikin Ashi flip"), ("ha_3confirm", "Heikin Ashi 3-confirm")):
        x = a[k]
        lines.append(f"| {n} | {x['avg_net_pct']:+.2f} | {x['avg_max_dd_pct']:.2f} | {x['total_trades']:,} | "
                     f"{x['stocks_positive']} / {o['stocks']} |")
    v = a["verdicts"]
    lines += ["",
              f"SRT lost less than Heikin Ashi 3-confirm on **{a['srt_beats_ha3_loss']} of {o['stocks']}** stocks.",
              "",
              f"Verdicts: held up {v['held up']} · only at low cost (0.05%) {v['only at low cost']} · "
              f"lost money {v['lost money']} · too few trades (<{MIN_TRADES}) {v['too few trades']}",
              "",
              "## Per stock",
              "",
              "| Stock | Verdict | SRT trades | SRT win % | SRT net % | SRT net @0.05% | SRT max DD % | HA 3-confirm net % | HA flip net % |",
              "|---|---|---|---|---|---|---|---|---|"]
    for sym, r in o["results"].items():
        s = r["srt"]
        lines.append(f"| {sym} | {r['verdict']} | {s['trades']} | {s['win_rate']:.0f} | {s['net_pct']:+.2f} | "
                     f"{s['net_at_0.05']:+.2f} | {s['max_dd_pct']:.2f} | {r['ha_3confirm']['net_pct']:+.2f} | "
                     f"{r['ha_flip']['net_pct']:+.2f} |")
    lines += ["", f"_Generated {o['generated']} by scripts/srt_stock_research.py_", ""]
    (REPORTS / "srt_stock_research.md").write_text("\n".join(lines))


def main():
    from scripts.pro_research import NIFTY50
    tickers = [f"{s}.NS" for s in NIFTY50]
    intraday = download(tickers, "60d", "5m")
    daily = download(tickers, "2y", "1d")
    print("intraday:", len(intraday), "daily:", len(daily))
    if not intraday:
        raise SystemExit("No intraday data")
    o = run(intraday, daily)
    (ROOT / "srt_stock_stats.json").write_text(json.dumps(o, indent=1))
    write_report(o)
    print(json.dumps(o["aggregate"], indent=1))


if __name__ == "__main__":
    main()
