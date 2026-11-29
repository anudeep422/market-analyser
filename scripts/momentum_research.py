"""Momentum portfolio research + current list. Runs on GitHub Actions.

    python scripts/momentum_research.py research   # choose settings pre-2021, judge 2021+
    python scripts/momentum_research.py now        # this month's list only

Outputs: momentum_stats.json, reports/momentum_research.md, reports/momentum_now.csv
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import momentum as M  # noqa: E402
from scripts.pro_research import UNIVERSE, download  # noqa: E402

REPORTS = ROOT / "reports"
STATS = ROOT / "momentum_stats.json"
IS_START, SPLIT = "2012-01-01", "2021-01-01"


def closes_from(data: dict) -> pd.DataFrame:
    c = pd.DataFrame({t: df["Close"] for t, df in data.items()}).sort_index()
    return c.dropna(how="all")


def fmt(s: dict) -> str:
    if not s:
        return "—"
    return (f"{s['cagr_pct']:.1f}% a year · worst fall {s['max_drawdown_pct']:.1f}% · "
            f"Sharpe {s['sharpe']:.2f}" if s.get("sharpe") is not None else f"{s['cagr_pct']:.1f}% a year")


def write_now(closes: pd.DataFrame, nifty: pd.Series, p: M.MomParams) -> dict:
    now = M.current_holdings(closes, nifty, p)
    REPORTS.mkdir(exist_ok=True)
    now["table"].to_csv(REPORTS / "momentum_now.csv", index=False)
    return {"date": str(now["date"].date()), "market_ok": now["market_ok"], "hold": now["hold"],
            "stocks": now["table"]["Stock"].tolist() if not now["table"].empty else []}


def research():
    nifty_df = download(["^NSEI"], "15y").get("^NSEI")
    data = download(UNIVERSE, "15y")
    closes = closes_from(data)
    nifty = nifty_df["Close"].reindex(closes.index).ffill()
    print("stocks", closes.shape[1], "days", len(closes))

    rows, best, best_sh = [], None, -9.0
    for p in M.GRID:
        ins = M.stats(M.backtest(closes, nifty, p, start=IS_START, end=SPLIT)["equity"])
        oos = M.stats(M.backtest(closes, nifty, p, start=SPLIT)["equity"])
        rows.append({**M.params_dict(p), "in_sample": fmt(ins), "out_of_sample": fmt(oos)})
        print(M.params_dict(p), "|", fmt(ins), "|", fmt(oos))
        if ins.get("sharpe") is not None and ins["sharpe"] > best_sh:
            best, best_sh = p, ins["sharpe"]

    ins_res = M.backtest(closes, nifty, best, start=IS_START, end=SPLIT)
    oos_res = M.backtest(closes, nifty, best, start=SPLIT)
    ins_s, oos_s = M.stats(ins_res["equity"], nifty), M.stats(oos_res["equity"], nifty)
    eq = oos_res["equity"]
    n = nifty.reindex(eq.index).ffill()
    curve = pd.DataFrame({"Momentum": eq / eq.iloc[0], "NIFTY": n / n.iloc[0]}).resample("W").last()

    out = {"generated": datetime.now(timezone.utc).isoformat(timespec="minutes"),
           "stocks_tested": int(closes.shape[1]), "split": SPLIT,
           "params": M.params_dict(best), "in_sample": ins_s, "out_of_sample": oos_s,
           "curve": [(d.strftime("%Y-%m-%d"), round(float(a), 4), round(float(b), 4))
                     for d, a, b in curve.dropna().itertuples()],
           "now": write_now(closes, nifty, best)}
    STATS.write_text(json.dumps(out, indent=2, default=str))

    o, ni = oos_s, oos_s.get("nifty", {})
    lines = [
        "# Momentum portfolio — research report", "",
        f"Generated {out['generated']} UTC · {closes.shape[1]} NSE stocks · monthly rebalance · "
        f"costs {best.cost_pct}% per side on every trade.", "",
        f"Settings chosen on {IS_START[:4]}–2020 only (best risk-adjusted return among "
        f"{len(M.GRID)} combinations), then judged on {SPLIT[:4]} onwards.", "",
        f"**Chosen:** top {best.top_n} stocks by {best.lookback_m}-month momentum"
        f"{' (risk-adjusted)' if best.risk_adj else ''}, skip last {best.skip_m} month, "
        f"only stocks above their 200-day average, "
        f"{'cash when NIFTY is below its 200-day average' if best.regime else 'always invested'}.", "",
        "## Result on unseen years (2021 onwards)", "",
        "| | Momentum | NIFTY 50 |", "|---|---|---|",
        f"| Per year | **{o['cagr_pct']:.1f}%** | {ni.get('cagr_pct', float('nan')):.1f}% |",
        f"| Total | {o['total_return_pct']:+.1f}% | {ni.get('total_return_pct', float('nan')):+.1f}% |",
        f"| Worst fall | {o['max_drawdown_pct']:.1f}% | {ni.get('max_drawdown_pct', float('nan')):.1f}% |",
        f"| Sharpe | {o['sharpe']:.2f} | {ni.get('sharpe', float('nan')):.2f} |", "",
        "| Year | Momentum | NIFTY 50 |", "|---|---|---|",
        *[f"| {y} | {v:+.1f}% | {ni.get('yearly_pct', {}).get(y, float('nan')):+.1f}% |"
          for y, v in o["yearly_pct"].items()], "",
        f"In-sample ({IS_START[:4]}–2020): {fmt(ins_s)} · NIFTY {fmt(ins_s.get('nifty', {}))}", "",
        "## All settings tried", "",
        "| Months | Stocks | Cash filter | Risk-adj | 2012–2020 | 2021+ |", "|---|---|---|---|---|---|",
        *[f"| {r['lookback_m']} | {r['top_n']} | {r['regime']} | {r['risk_adj']} | "
          f"{r['in_sample']} | {r['out_of_sample']} |" for r in rows], "",
        "## Caveats", "",
        "- Survivorship bias: the stock list is today's large caps. Stocks that collapsed or were "
        "dropped from indices are missing, which flatters momentum results. Expect real results "
        "to be noticeably lower than shown.",
        "- Trades assume the next day's closing price. Taxes on gains (STCG) are not included.",
        "- Past results do not guarantee future results.",
    ]
    (REPORTS / "momentum_research.md").write_text("\n".join(lines))
    print("\n".join(lines[:22]))


def now_only():
    js = json.loads(STATS.read_text()) if STATS.exists() else {}
    p = M.params_from(js.get("params"))
    nifty_df = download(["^NSEI"], "3y").get("^NSEI")
    data = download(UNIVERSE, "3y")
    closes = closes_from(data)
    nifty = nifty_df["Close"].reindex(closes.index).ffill()
    js["now"] = write_now(closes, nifty, p)
    js.setdefault("params", M.params_dict(p))
    STATS.write_text(json.dumps(js, indent=2, default=str))
    print("Now:", js["now"])


if __name__ == "__main__":
    {"research": research, "now": now_only}[sys.argv[1] if len(sys.argv) > 1 else "research"]()
