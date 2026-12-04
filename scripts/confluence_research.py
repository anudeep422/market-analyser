"""Confluence research.

    python scripts/confluence_research.py nifty [--data-dir DIR]   NIFTY 2017→today, 144 settings tuned on
                                                                     2017-2022, judged on 2023 onward (0.03% cost)
    python scripts/confluence_research.py stocks [SYMBOL ...]       NIFTY 50 stocks, ~60 days of Yahoo 5-min
                                                                     data, default settings, 0.10% cost
                                                                     (runs on GitHub Actions — Yahoo works there)

Outputs: confluence_stats.json + reports/confluence_research.md (nifty),
         confluence_stock_stats.json + reports/confluence_stock_research.md (stocks).
"""

from __future__ import annotations

import glob
import itertools
import json
import sys
import time as _time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import confluence as C  # noqa: E402
import srt  # noqa: E402

REPORTS = ROOT / "reports"
SPLIT = "2023-01-01"
GRID = list(itertools.product([40, 55, 70], [0, 0.35, 0.5], [1.0, 0.5], [True, False], ["levels", "r"],
                              [False, True]))


def _r(x, n=3):
    return round(float(x), n)


def _s(t: pd.DataFrame) -> dict:
    return {k: (_r(v) if isinstance(v, float) else v) for k, v in C.summary(t).items()}


def load_nifty(data_dir: str | None) -> pd.DataFrame:
    cols = ["Timestamp", "Open", "High", "Low", "Close"]
    if data_dir:
        frames = [pd.read_csv(f, usecols=cols) for f in sorted(glob.glob(f"{data_dir}/**/*.csv", recursive=True))]
    else:
        end = pd.Timestamp.now(tz="Asia/Kolkata").tz_localize(None)
        frames = []
        for u in srt.month_urls(end, (end.year - 2017) * 12 + end.month - 3):
            try:
                frames.append(pd.read_csv(u, usecols=cols))
            except Exception as e:  # noqa: BLE001
                print("skip", u, e)
    return srt.to_5min(srt.parse_1min(frames))


def _one(args):
    b, g = args
    th, er, q, fl, tm, lu = g
    p = C.Params(threshold=th, er_th=er, cpr_q=q, exit_on_flip=fl, target_mode=tm, skip_lunch=lu)
    _, t, _ = C.compute(b, p)
    return {"threshold": th, "er_th": er, "cpr_q": q, "exit_on_flip": fl, "target_mode": tm, "skip_lunch": lu,
            "in": C.summary(t[t.date < SPLIT]), "out": C.summary(t[t.date >= SPLIT])}


def nifty(data_dir: str | None):
    b = load_nifty(data_dir)
    print("bars", len(b), b.index[0], b.index[-1])
    from multiprocessing import Pool
    with Pool() as pool:
        rows = pool.map(_one, [(b, g) for g in GRID])
    ok = [r for r in rows if r["in"]["trades"] >= 300]
    best = max(ok, key=lambda r: r["in"]["profit_factor"])
    p = C.Params(threshold=best["threshold"], er_th=best["er_th"], cpr_q=best["cpr_q"],
                 exit_on_flip=best["exit_on_flip"], target_mode=best["target_mode"], skip_lunch=best["skip_lunch"])
    _, t, _ = C.compute(b, p)
    o = t[(t.date >= SPLIT) & ~t.open]
    years = {str(y): _s(g) for y, g in t[~t.open].groupby(t.date.dt.year)}
    costs = {f"{c * 100:.2f}": _r((o.gross_pct - c * 100).sum(), 2) for c in (0.0003, 0.0005, 0.0008, 0.001)}
    sides = {("BUY" if s == 1 else "SELL"): _s(g) for s, g in o.groupby("side")}
    oos_pos = sum(r["out"]["profit_factor"] > 1 for r in rows)
    stats = {"generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "data": f"{b.index[0]:%Y-%m-%d} → {b.index[-1]:%Y-%m-%d}", "split": SPLIT,
             "chosen": {k: best[k] for k in ("threshold", "er_th", "cpr_q", "exit_on_flip", "target_mode", "skip_lunch")},
             "in_sample": _s(t[(t.date < SPLIT)]), "out_of_sample": _s(t[t.date >= SPLIT]),
             "years": years, "cost_sensitivity_oos_net_pct": costs, "oos_by_side": sides,
             "settings_tried": len(rows), "settings_profitable_oos": int(oos_pos),
             "recent_trades": json.loads(t.tail(30).to_json(orient="records", date_format="iso"))}
    (ROOT / "confluence_stats.json").write_text(json.dumps(stats, indent=1))
    REPORTS.mkdir(exist_ok=True)
    i, u = stats["in_sample"], stats["out_of_sample"]
    f = lambda s: (f"{s['trades']} trades · win {s['win_rate']:.0f}% · avg {s['avg_pct']:+.3f}% net · "   # noqa: E731
                   f"PF {s['profit_factor']:.2f} · total {s['net_pct']:+.1f}% · worst drawdown {s['max_dd_pct']:.1f}%")
    md = [f"# Confluence — NIFTY research report", "",
          f"Generated {stats['generated']} · NIFTY 50 5-minute bars {stats['data']} · signal at bar close, fill at next "
          f"open · cost 0.03% per round trip (futures). Settings chosen on data before {SPLIT} out of {len(rows)} "
          "combinations (best profit factor, ≥300 trades); everything after is the untouched test.", "",
          f"**Chosen:** threshold {best['threshold']} · efficiency ≥ {best['er_th']} · CPR percentile ≤ {best['cpr_q']*100:.0f} "
          f"· exit on score flip {best['exit_on_flip']} · targets {best['target_mode']} · skip lunch {best['skip_lunch']}", "",
          "## Result", "", f"- **{SPLIT[:4]} onward (real test):** {f(u)}", f"- Before {SPLIT[:4]} (tuning): {f(i)}",
          f"- Settings with profit factor > 1 on the test period: {oos_pos} of {len(rows)}", "",
          "## By year", "", "| Year | Trades | Win % | Net % | PF |", "|---|---|---|---|---|"]
    md += [f"| {y} | {s['trades']} | {s['win_rate']:.0f} | {s['net_pct']:+.2f} | {s['profit_factor']:.2f} |"
           for y, s in years.items()]
    md += ["", "## Cost sensitivity (test period, total net %)", "",
           " · ".join(f"{k}%: {v:+.1f}%" for k, v in costs.items()), "",
           "## Test period by side", ""]
    md += [f"- {k}: {f(v)}" for k, v in sides.items()]
    md += ["", "Profit factor = total profit ÷ total loss (above 1.0 makes money). Returns are summed % moves per "
           "trade, unleveraged. The edge is small and only survives at futures-level costs — research tool, not advice."]
    (REPORTS / "confluence_research.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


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
            df = df[[c for c in ("Open", "High", "Low", "Close", "Volume") if c in df]].dropna(subset=["Close"])
            if len(df):
                out[t] = df
        _time.sleep(1.5)
    return out


def stocks(symbols: list[str]):
    from scripts.pro_research import NIFTY50
    syms = [s.upper() for s in symbols] or NIFTY50
    tickers = [f"{s}.NS" for s in syms]
    daily = download(tickers, "2y", "1d")
    intra = download(tickers, "60d", "5m")
    p = C.STOCK
    res = {}
    for t, s in zip(tickers, syms):
        if t not in intra or t not in daily:
            continue
        d = C.to_5min(intra[t])
        ctx = srt.daily_context_from_daily(daily[t])
        if d.empty or ctx.empty or d.date.nunique() < 20:
            continue
        _, tr, _ = C.compute(d, p, ctx)
        tr = tr[~tr.open]
        sm = _s(tr)
        gross = float(tr.gross_pct.sum()) if len(tr) else 0.0
        sm["gross_pct"] = _r(gross)
        sm["net_at_0.05"] = _r(gross - len(tr) * 0.05)
        sm["days"] = int(d.date.nunique())
        sm["verdict"] = ("too few trades" if sm["trades"] < 5 else "held up" if sm["net_pct"] > 0 else
                         "only at low cost" if sm["net_at_0.05"] > 0 else "lost money")
        res[s] = sm
        print(s, sm["trades"], sm["net_pct"], sm["verdict"])
    allt = [r for r in res.values()]
    agg = {"stocks": len(allt), "avg_net_pct": _r(sum(r["net_pct"] for r in allt) / max(len(allt), 1)),
           "total_trades": int(sum(r["trades"] for r in allt)),
           "stocks_positive": int(sum(r["net_pct"] > 0 for r in allt)),
           "verdicts": {v: sum(r["verdict"] == v for r in allt) for v in
                        ("held up", "only at low cost", "lost money", "too few trades")}}
    stats = {"generated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "cost_pct": p.cost * 100,
             "params": {k: str(v) for k, v in asdict(p).items()}, "aggregate": agg, "results": res}
    (ROOT / "confluence_stock_stats.json").write_text(json.dumps(stats, indent=1))
    REPORTS.mkdir(exist_ok=True)
    md = ["# Confluence on NIFTY 50 stocks — 60-day test", "",
          f"Generated {stats['generated']} · ~60 days of Yahoo 5-minute data · same settings as NIFTY (nothing re-tuned) · "
          "cost 0.10% per round trip. **60 days is a thin sample** — use it to rule stocks out, not to prove one is good.", "",
          f"Stocks with profit: **{agg['stocks_positive']} / {agg['stocks']}** · average net per stock {agg['avg_net_pct']:+.2f}% · "
          f"{agg['total_trades']} trades · verdicts: " + ", ".join(f"{k} {v}" for k, v in agg["verdicts"].items()), "",
          "| Stock | Verdict | Trades | Win % | Net % | Net @0.05% | PF | Max DD % |", "|---|---|---|---|---|---|---|---|"]
    for s, r in sorted(res.items(), key=lambda x: -x[1]["net_pct"]):
        md.append(f"| {s} | {r['verdict']} | {r['trades']} | {r['win_rate']:.0f} | {r['net_pct']:+.2f} | "
                  f"{r['net_at_0.05']:+.2f} | {r['profit_factor']:.2f} | {r['max_dd_pct']:.2f} |")
    (REPORTS / "confluence_stock_research.md").write_text("\n".join(md) + "\n")
    print("\n".join(md[:6]))


if __name__ == "__main__":
    a = sys.argv[1:]
    mode = a[0] if a else "nifty"
    if mode == "nifty":
        nifty(a[a.index("--data-dir") + 1] if "--data-dir" in a else None)
    else:
        stocks(a[1:])
