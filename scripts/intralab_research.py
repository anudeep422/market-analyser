"""Test all intraday lab strategies on ~110 NSE stocks, 60 days of 5-minute data.
Each strategy's settings are chosen on the FIRST half of the days only, then
judged on the SECOND half. Runs on GitHub Actions.

Outputs: intralab_stats.json, reports/intralab_research.md, reports/intralab_trades.csv
"""

from __future__ import annotations

import json
import sys
import time as _time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import intraday as I  # noqa: E402
import intralab as L  # noqa: E402
from scripts.intraday_research import download_5m  # noqa: E402
from scripts.pro_research import UNIVERSE  # noqa: E402

REPORTS = ROOT / "reports"


def fmt(s: dict) -> str:
    if not s.get("n"):
        return "no trades"
    pf = s.get("profit_factor")
    return (f"{s['n']} trades · win {s['win_rate']:.0f}% · avg {s['avg_net_pct']:+.3f}% net "
            f"({s['avg_gross_pct']:+.3f}% before costs) · PF {pf:.2f}" if pf is not None else
            f"{s['n']} trades · win {s['win_rate']:.0f}% · avg {s['avg_net_pct']:+.3f}% net")


def main():
    t0 = _time.time()
    nifty = download_5m(["^NSEI"]).get("^NSEI")
    data = download_5m([f"{s}.NS" for s in UNIVERSE])
    if nifty is None or not data:
        raise SystemExit("No intraday data")
    nf = I.features(nifty)
    nchg = L.nifty_change(nf)
    feats = {t.replace(".NS", ""): I.add_market(I.features(df), nifty) for t, df in data.items()}
    days = sorted({d for f in feats.values() for d in f["Day"].unique()})
    split = days[len(days) // 2]
    print(f"{len(feats)} stocks, {len(days)} days, split {pd.Timestamp(split).date()}, "
          f"prep {time_used(t0)}")

    rows, all_trades = [], {}
    for p in L.GRID:
        tr = L.run(feats, p, nchg)
        if not tr.empty:
            tr["Day"] = pd.to_datetime(tr["Day"])
        first = tr[tr["Day"] < split] if not tr.empty else tr
        second = tr[tr["Day"] >= split] if not tr.empty else tr
        s1, s2 = L.stats(first), L.stats(second)
        rows.append({"p": p, "label": p.label(), "first": s1, "second": s2})
        all_trades[p] = tr
        print(f"{p.label():60s} | {fmt(s1)} | {fmt(s2)} | {time_used(t0)}")

    def score(s):   # total R on the first half, needs enough trades
        return s["avg_R"] * s["n"] if s.get("n", 0) >= 25 else -1e9

    best_by = {}
    for r in rows:
        k = r["p"].strategy
        if k not in best_by or score(r["first"]) > score(best_by[k]["first"]):
            best_by[k] = r
    overall = max(best_by.values(), key=lambda r: score(r["first"]))
    winners = [r for r in best_by.values() if r["second"].get("n", 0) >= 20
               and (r["second"].get("profit_factor") or 0) > 1.0]

    out = {"generated": datetime.now(timezone.utc).isoformat(timespec="minutes"),
           "stocks": len(feats), "days": len(days), "first_day": str(pd.Timestamp(days[0]).date()),
           "split_day": str(pd.Timestamp(split).date()), "last_day": str(pd.Timestamp(days[-1]).date()),
           "best_per_strategy": {k: {"label": r["label"], "first_half": r["first"], "second_half": r["second"]}
                                 for k, r in best_by.items()},
           "overall_choice": {"label": overall["label"], "strategy": overall["p"].strategy,
                              "first_half": overall["first"], "second_half": overall["second"]},
           "survivors": [r["label"] for r in winners]}
    (ROOT / "intralab_stats.json").write_text(json.dumps(out, indent=2, default=str))
    REPORTS.mkdir(exist_ok=True)
    all_trades[overall["p"]].to_csv(REPORTS / "intralab_trades.csv", index=False)

    lines = [
        "# Intraday strategy lab — 60-day test", "",
        f"Generated {out['generated']} UTC · {len(feats)} NSE stocks · 5-minute candles · "
        f"{out['first_day']} to {out['last_day']} ({len(days)} days) · costs 0.15% per round trip.", "",
        f"Each strategy's settings were chosen on days before {out['split_day']} only, "
        "then judged on the days after.", "",
        "## Best version of each strategy — judged on the second half", "",
        "| Strategy (chosen on first half) | First half (tuning) | Second half (real test) |",
        "|---|---|---|",
        *[f"| {r['label']} | {fmt(r['first'])} | **{fmt(r['second'])}** |" for r in best_by.values()], "",
        f"**Overall pick on the first half:** {overall['label']} → second half: {fmt(overall['second'])}", "",
        ("**Strategies still profitable on the second half (profit factor > 1, 20+ trades):** "
         + (", ".join(out["survivors"]) if out["survivors"] else "none")), "",
        "## Every setting tried", "",
        "| Setting | First half | Second half |", "|---|---|---|",
        *[f"| {r['label']} | {fmt(r['first'])} | {fmt(r['second'])} |" for r in rows], "",
        "## Caveats", "",
        "- About 30 test days is a small sample; one market mood can dominate. A strategy needs to "
        "keep working in live paper trading before it is trusted.",
        "- Entries at the next candle's open; real fills on fast moves can be worse.",
        "- Short trades assume intraday shorting in the cash market (allowed, must close same day).",
    ]
    (REPORTS / "intralab_research.md").write_text("\n".join(lines))
    print("\n".join(lines[:20]))


def time_used(t0):
    return f"{_time.time() - t0:.0f}s"


if __name__ == "__main__":
    main()
