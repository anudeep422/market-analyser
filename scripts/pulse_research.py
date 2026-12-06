"""Test India Pulse (NBP + SPS) on ~60 days of 5-minute NSE data. Runs on GitHub Actions.

Three questions, each tuned on the FIRST half of the days and judged on the SECOND:
  1. NIFTY trades from NBP signals
  2. Stock trades from SPS signals
  3. NBP as a filter: do the earlier intraday-lab strategies improve when they only
     trade in the direction NBP agrees with?
Outputs: pulse_stats.json, reports/pulse_research.md
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import india_pulse as P  # noqa: E402
import intraday as I  # noqa: E402
import intralab as L  # noqa: E402
from scripts.intraday_research import download_5m  # noqa: E402
from scripts.pro_research import NIFTY50  # noqa: E402

REPORTS = ROOT / "reports"


def fmt(s: dict) -> str:
    if not s.get("n"):
        return "no trades"
    pf = s.get("profit_factor")
    return (f"{s['n']} trades · win {s['win_rate']:.0f}% · avg {s['avg_net_pct']:+.3f}% net "
            f"({s['avg_gross_pct']:+.3f}% gross) · PF {pf:.2f}" if pf is not None else
            f"{s['n']} trades · win {s['win_rate']:.0f}% · avg {s['avg_net_pct']:+.3f}% net")


def halves(tr: pd.DataFrame, split) -> tuple[dict, dict]:
    if tr.empty:
        return {"n": 0}, {"n": 0}
    tr = tr.copy()
    tr["Day"] = pd.to_datetime(tr["Day"])
    return L.stats(tr[tr["Day"] < split]), L.stats(tr[tr["Day"] >= split])


def total_r(s: dict, min_n: int = 25) -> float:
    return s["avg_R"] * s["n"] if s.get("n", 0) >= min_n else -1e9


def main():
    nifty_raw = download_5m(["^NSEI"]).get("^NSEI")
    data = download_5m([f"{s}.NS" for s in NIFTY50])
    if nifty_raw is None or not data:
        raise SystemExit("No intraday data")
    feats = {t.replace(".NS", ""): I.add_market(I.features(df), nifty_raw) for t, df in data.items()}
    w = P.weights_from({s: I.to_ist(data[f"{s}.NS"]) for s in feats})
    nb = P.nbp(feats, w)
    nf = I.features(nifty_raw)
    nf["ATR5"] = P.atr5(nf)
    nchg = (nf["Close"] / nf["PDC"] - 1) * 100
    days = sorted(nf["Day"].unique())
    split = days[len(days) // 2]
    print(f"{len(feats)} stocks, {len(days)} days, split {pd.Timestamp(split).date()}")
    sps = {s: P.sps(d, nchg, nb["NBP"]) for s, d in feats.items()}

    # 1) NIFTY on NBP
    nifty_rows, best_n = [], None
    for e in (65, 75):
        for rr in (1.5, 2.0):
            p = P.PulseParams(kind="nifty", entry=e, rr=rr, cost_pct=0.05)
            trades = []
            for _, g in nf.groupby("Day"):
                trades += P.simulate(g, P.entries_nifty(g, nb, p), p.cost_pct, "NIFTY")
            tr = pd.DataFrame(trades)
            s1, s2 = halves(tr, split)
            nifty_rows.append({"label": p.label(), "first": s1, "second": s2})
            if best_n is None or total_r(s1, 10) > total_r(best_n["first"], 10):
                best_n = nifty_rows[-1]
            print("NIFTY", p.label(), "|", fmt(s1), "|", fmt(s2))

    # 2) stocks on SPS
    stock_rows, best_s = [], None
    for e in (40, 50, 60):
        for gate in (55, 65):
            for rr in (1.5, 2.0):
                p = P.PulseParams(entry=e, nbp_gate=gate, rr=rr)
                trades = []
                for sym, d in feats.items():
                    s = sps[sym]
                    for day, g in d.groupby("Day"):
                        trades += P.simulate(g, P.entries_stock(g, s.loc[g.index], p), p.cost_pct, sym)
                tr = pd.DataFrame(trades)
                s1, s2 = halves(tr, split)
                stock_rows.append({"label": p.label(), "first": s1, "second": s2})
                if best_s is None or total_r(s1) > total_r(best_s["first"]):
                    best_s = stock_rows[-1]
                print("STOCK", p.label(), "|", fmt(s1), "|", fmt(s2))

    # 3) NBP as a filter on the intraday-lab strategies
    filt_rows = []
    nb_s = nb["NBP"]
    for lp in L.GRID:
        tr = L.run(feats, lp, nchg)
        if tr.empty:
            continue
        ts = pd.to_datetime(tr["Day"].astype(str) + " " + tr["Signal time"])
        tr["NBP"] = nb_s.reindex(ts, method="ffill").to_numpy()
        agree = ((tr["Side"] == "BUY") & (tr["NBP"] >= 60)) | ((tr["Side"] == "SELL") & (tr["NBP"] <= 40))
        a1, a2 = halves(tr, split)
        f1, f2 = halves(tr[agree], split)
        x1, x2 = halves(tr[~agree], split)
        filt_rows.append({"label": lp.label(), "all": (a1, a2), "agree": (f1, f2), "against": (x1, x2)})
        print("FILTER", lp.label(), "| all", fmt(a2), "| NBP agrees", fmt(f2))

    better = [r for r in filt_rows if r["agree"][1].get("n", 0) >= 20 and r["all"][1].get("n")
              and r["agree"][1]["avg_net_pct"] > r["all"][1]["avg_net_pct"]]
    profitable = [r for r in filt_rows if r["agree"][1].get("n", 0) >= 20
                  and (r["agree"][1].get("profit_factor") or 0) > 1]

    out = {"generated": datetime.now(timezone.utc).isoformat(timespec="minutes"),
           "stocks": len(feats), "days": len(days), "split_day": str(pd.Timestamp(split).date()),
           "first_day": str(pd.Timestamp(days[0]).date()), "last_day": str(pd.Timestamp(days[-1]).date()),
           "nifty_best": best_n, "stock_best": best_s,
           "filter_improved": len(better), "filter_total": len(filt_rows),
           "filter_profitable": [r["label"] for r in profitable],
           "filter_rows": [{"label": r["label"], "all": r["all"], "agree": r["agree"], "against": r["against"]}
                           for r in filt_rows],
           "weights_top": dict(sorted(w.items(), key=lambda kv: -kv[1])[:10])}
    (ROOT / "pulse_stats.json").write_text(json.dumps(out, indent=2, default=str))
    REPORTS.mkdir(exist_ok=True)

    lines = [
        "# India Pulse (NBP + SPS) — 60-day test", "",
        f"Generated {out['generated']} UTC · {len(feats)} NIFTY 50 stocks + NIFTY · 5-minute candles · "
        f"{out['first_day']} to {out['last_day']} ({len(days)} days). Settings chosen on days before "
        f"{out['split_day']}, judged on the days after. Costs: stocks 0.15%, NIFTY 0.05% per round trip.", "",
        "## 1. NIFTY trades from NBP", "",
        f"**Chosen on first half:** {best_n['label']} → second half: {fmt(best_n['second'])}", "",
        "| Setting | First half | Second half |", "|---|---|---|",
        *[f"| {r['label']} | {fmt(r['first'])} | {fmt(r['second'])} |" for r in nifty_rows], "",
        "## 2. Stock trades from SPS", "",
        f"**Chosen on first half:** {best_s['label']} → second half: {fmt(best_s['second'])}", "",
        "| Setting | First half | Second half |", "|---|---|---|",
        *[f"| {r['label']} | {fmt(r['first'])} | {fmt(r['second'])} |" for r in stock_rows], "",
        "## 3. NBP as a filter on earlier intraday strategies (second half)", "",
        f"NBP filter improved the average trade in **{len(better)} of {len(filt_rows)}** strategy settings. "
        f"Profitable with the filter (PF > 1, 20+ trades): "
        f"{', '.join(out['filter_profitable']) if out['filter_profitable'] else 'none'}.", "",
        "| Strategy | All trades | Only when NBP agrees | When NBP disagrees |", "|---|---|---|---|",
        *[f"| {r['label']} | {fmt(r['all'][1])} | {fmt(r['agree'][1])} | {fmt(r['against'][1])} |"
          for r in filt_rows], "",
        "### Same filter on the FIRST half (consistency check)", "",
        "| Strategy | All trades | Only when NBP agrees | When NBP disagrees |", "|---|---|---|---|",
        *[f"| {r['label']} | {fmt(r['all'][0])} | {fmt(r['agree'][0])} | {fmt(r['against'][0])} |"
          for r in filt_rows], "",
        "## Caveats", "",
        "- ~30 judged days is a small sample; one market mood can dominate.",
        "- NBP weights use traded value as a proxy for index weight.",
        "- Entries at the next candle's open; same-candle stop-first; exit 15:10.",
    ]
    (REPORTS / "pulse_research.md").write_text("\n".join(lines))
    print("\n".join(lines[:12]))


if __name__ == "__main__":
    main()
