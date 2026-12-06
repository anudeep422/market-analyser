"""Test every classic indicator signal on NIFTY 5-minute data (2017 onward), the same honest way.

    python scripts/indicator_research.py [--data-dir <nifty50-historical-data/1min>]

Outputs: indicator_stats.json, reports/indicator_research.md
Rules come from indicator_lab.py (textbook defaults, never tuned). Results are reported for the whole period and,
separately, for 2023 onward — the period our other filters were never designed on.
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
from scripts.srt_research import load  # noqa: E402

SPLIT = "2023-01-01"
COSTS = (0.0003, 0.0005, 0.0008)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir")
    a = ap.parse_args()
    d = load(a.data_dir)
    print("bars", len(d), d.index[0], d.index[-1])
    ctx = SRT.daily_context(d)
    days_all = d.date.nunique()
    days_test = d[d.index >= SPLIT].date.nunique()
    out = {"generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "data_from": str(d.index[0].date()), "data_to": str(d.index[-1].date()), "split": SPLIT,
           "cost_pct": COSTS[0] * 100, "timeframe": "5-minute, intraday", "signals": {}}
    for s in IL.SIGNALS:
        row = {"name": s.name, "concept": s.concept, "rule": s.rule}
        for var, filt in (("plain", False), ("day_filter", True)):
            t = IL.run(d, s.key, ctx, filt, COSTS[0])
            tt = t[t.date >= SPLIT]
            r = {"full": IL.stats(t, days_all), "test": IL.stats(tt, days_test)}
            r["verdict"] = IL.verdict(r["test"])
            gross = tt.gross_pct.sum() if len(tt) else 0.0
            r["test_net_by_cost"] = {f"{c*100:.2f}%": round(float(gross - len(tt) * c * 100), 2) for c in (0.0,) + COSTS}
            wins = tt.gross_pct[tt.gross_pct > 0].sum() if len(tt) else 0.0
            losses = -tt.gross_pct[tt.gross_pct <= 0].sum() if len(tt) else 0.0
            r["test_gross_profit_factor"] = round(float(wins / losses), 3) if losses else None
            yr = t.groupby(t.date.dt.year).pct.sum() if len(t) else pd.Series(dtype=float)
            r["by_year"] = {str(k): round(float(v), 2) for k, v in yr.items()}
            row[var] = r
            print(f"{s.key:12s} {var:10s} test: {r['test'].get('trades', 0):6d} trades  "
                  f"PF {r['test'].get('profit_factor')}  net {r['test'].get('total_net_pct')}%  -> {r['verdict']}")
        out["signals"][s.key] = row
    (ROOT / "indicator_stats.json").write_text(json.dumps(out, indent=1))
    write_report(out)


def write_report(o: dict):
    lines = ["# Indicator lab — every classic signal on NIFTY", "",
             f"NIFTY 50 5-minute bars, {o['data_from']} → {o['data_to']} · intraday only (flat by the close) · signal at bar "
             f"close, fill at next bar open · cost {o['cost_pct']:.2f}% per round trip. Textbook settings, never tuned. "
             f"Judged on {o['split'][:4]} onward.", "",
             "| Signal | Variant | Trades/day | Win % | Profit factor | Net % | Max drawdown % | Losing days % | Verdict |",
             "|---|---|---|---|---|---|---|---|---|"]
    for k, r in o["signals"].items():
        for var, lab in (("plain", "plain"), ("day_filter", "trend days only")):
            s = r[var]["test"]
            if not s.get("trades"):
                lines.append(f"| {r['name']} | {lab} | 0 | – | – | – | – | – | No trades |")
                continue
            pf = s["profit_factor"]
            lines.append(f"| {r['name']} | {lab} | {s['trades_per_day']} | {s['win_rate']:.0f} | "
                         f"{pf:.2f} | {s['total_net_pct']:+.1f} | {s['max_dd_pct']:.1f} | {s['losing_days_pct']:.0f} | {r[var]['verdict']} |")
    lines += ["", "Profit factor above 1 made money after costs. Returns are summed % per trade on the index, unleveraged.",
              "", f"_Generated {o['generated']} by scripts/indicator_research.py_", ""]
    (ROOT / "reports" / "indicator_research.md").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
