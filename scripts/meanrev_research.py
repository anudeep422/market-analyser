"""Test Connors-style mean reversion on ~110 NSE stocks, ~15 years of daily data.
Settings chosen on signals before 2021, judged on 2021 onwards. Runs on GitHub Actions.

Outputs: meanrev_stats.json, reports/meanrev_research.md, reports/meanrev_trades.csv
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import meanrev as MR  # noqa: E402
from scripts.pro_research import UNIVERSE, download  # noqa: E402

REPORTS = ROOT / "reports"
SPLIT = pd.Timestamp("2021-01-01")


def fmt(s: dict) -> str:
    if not s.get("n"):
        return "no trades"
    pf = s.get("profit_factor")
    return (f"{s['n']} trades · **win {s['win_rate']:.0f}%** · avg {s['avg_net_pct']:+.2f}% "
            f"(wins {s['avg_win_pct']:+.2f}%, losses {s['avg_loss_pct']:+.2f}%) · PF {pf:.2f}"
            if pf is not None else f"{s['n']} trades · win {s['win_rate']:.0f}%")


def main():
    nifty = download(["^NSEI"], "15y").get("^NSEI")
    data = download(UNIVERSE, "15y")
    feats = {t.replace(".NS", ""): MR.features(df, nifty) for t, df in data.items() if len(df) > 300}
    print("stocks:", len(feats))

    rows, best, best_total, best_trades = [], None, -1e18, None
    for p in MR.GRID:
        parts = [MR.simulate(d, p, s) for s, d in feats.items()]
        tr = pd.concat([x for x in parts if not x.empty], ignore_index=True)
        ins, oos = tr[tr["Signal date"] < SPLIT], tr[tr["Signal date"] >= SPLIT]
        s1, s2 = MR.stats(ins), MR.stats(oos)
        total = s1["avg_net_pct"] * s1["n"] if s1.get("n", 0) >= 200 else -1e18
        rows.append({"label": p.label(), "in": s1, "out": s2})
        print(p.label(), "|", fmt(s1), "|", fmt(s2))
        if total > best_total:
            best, best_total, best_trades = p, total, tr

    tr = best_trades
    ins, oos = tr[tr["Signal date"] < SPLIT], tr[tr["Signal date"] >= SPLIT]
    acc_oos = MR.account(oos, slots=10)
    yearly = {int(y): MR.stats(g) for y, g in oos.groupby(oos["Signal date"].dt.year)}
    n_oos = nifty["Close"][nifty.index >= SPLIT]
    yrs = (n_oos.index[-1] - n_oos.index[0]).days / 365.25
    nifty_cagr = ((n_oos.iloc[-1] / n_oos.iloc[0]) ** (1 / yrs) - 1) * 100

    out = {"generated": datetime.now(timezone.utc).isoformat(timespec="minutes"),
           "stocks": len(feats), "split": str(SPLIT.date()), "params": MR.params_dict(best),
           "label": best.label(), "in_sample": MR.stats(ins), "out_of_sample": MR.stats(oos),
           "account_oos": acc_oos, "nifty_cagr_oos_pct": nifty_cagr,
           "yearly_oos": yearly}
    (ROOT / "meanrev_stats.json").write_text(json.dumps(out, indent=2, default=str))
    REPORTS.mkdir(exist_ok=True)
    tr.to_csv(REPORTS / "meanrev_trades.csv", index=False)

    lines = [
        "# Mean reversion (Connors RSI(2) / IBS) — research report", "",
        f"Generated {out['generated']} UTC · {len(feats)} NSE stocks · daily data · long only · "
        f"costs {best.cost_pct}% per round trip.", "",
        f"Settings chosen on signals before {SPLIT.date()} (best total profit among {len(MR.GRID)}), "
        "judged on signals after.", "",
        f"**Chosen:** {best.label()}", "",
        "## Result", "",
        f"- **2021 onwards (real test):** {fmt(out['out_of_sample'])}",
        f"- Before 2021 (tuning): {fmt(out['in_sample'])}",
        (f"- **₹1 lakh account, 10 positions at a time, 2021 onwards:** ₹{acc_oos['end_capital']:,.0f} "
         f"({acc_oos['cagr_pct']:.1f}% a year, worst fall {acc_oos['max_drawdown_pct']:.1f}%) · "
         f"NIFTY {nifty_cagr:.1f}% a year" if acc_oos.get("trades_taken") else "- No account result"), "",
        "## 2021 onwards by year", "", "| Year | Result |", "|---|---|",
        *[f"| {y} | {fmt(s)} |" for y, s in yearly.items()], "",
        "## Every setting tried", "", "| Setting | Before 2021 | 2021 onwards |", "|---|---|---|",
        *[f"| {r['label']} | {fmt(r['in'])} | {fmt(r['out'])} |" for r in rows], "",
        "## Caveats", "",
        "- Today's large caps only (survivorship bias): stocks that collapsed are missing, which "
        "flatters 'buy the dip' strategies in particular.",
        "- Entries and exits at the next day's open. Taxes on gains not included.",
    ]
    (REPORTS / "meanrev_research.md").write_text("\n".join(lines))
    print("\n".join(lines[:16]))


if __name__ == "__main__":
    main()
