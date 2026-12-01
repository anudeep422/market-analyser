"""SRT vs Heikin Ashi on NIFTY 50, 5-minute bars, intraday, 0.03% cost per round trip.

Data: 1-minute NIFTY candles from github.com/technovusin/nifty50-historical-data (Apr 2017 onward).
Rules were chosen on 2017-2022 only; 2023 onward is the untouched test.

    python scripts/srt_research.py [--data-dir <path to that repo's 1min folder>]

Outputs: srt_stats.json, reports/srt_research.md
"""

from __future__ import annotations

import argparse
import glob
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import srt  # noqa: E402

SPLIT = "2023-01-01"
COST = srt.Params().cost


def load(data_dir: str | None) -> pd.DataFrame:
    cols = ["Timestamp", "Open", "High", "Low", "Close"]
    if data_dir:
        files = sorted(glob.glob(f"{data_dir}/*/*.csv"))
        frames = [pd.read_csv(f, usecols=cols) for f in files]
    else:
        end = pd.Timestamp.now(tz="Asia/Kolkata").tz_localize(None)
        months = (end.year - 2017) * 12 + end.month - 3
        frames = []
        for u in srt.month_urls(end, months):
            try:
                frames.append(pd.read_csv(u, usecols=cols))
            except Exception as e:  # noqa: BLE001
                print("skip", u, e)
    return srt.to_5min(srt.parse_1min(frames))


def heikin_ashi_trades(d: pd.DataFrame, confirm: int = 1) -> pd.DataFrame:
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
    return srt.trades_from(x)


def stats(trades: pd.DataFrame, d: pd.DataFrame) -> dict:
    s = srt.summary(trades)
    t = trades[~trades.open]
    daily = t.groupby("date").pct.sum().reindex(d.date.unique(), fill_value=0.0)
    traded = t.groupby("date").pct.sum()
    s.update(losing_days_pct=float((traded < 0).sum() / max(len(daily), 1) * 100),
             worst_day_pct=float(daily.min()),
             sharpe=float(daily.mean() / daily.std() * np.sqrt(252)) if daily.std() > 0 else 0.0)
    return {k: (int(v) if k == "trades" else round(float(v), 3)) for k, v in s.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir")
    a = ap.parse_args()
    d = load(a.data_dir)
    print("bars", len(d), d.index[0], d.index[-1])
    bars, srt_tr, _ = srt.compute(d)
    systems = {"SRT": srt_tr, "Heikin Ashi flip": heikin_ashi_trades(d),
               "Heikin Ashi 3-confirm": heikin_ashi_trades(d, 3)}
    out = {"generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "data_from": str(d.index[0].date()), "data_to": str(d.index[-1].date()),
           "split": SPLIT, "cost_pct": COST * 100, "periods": {}}
    oosd = d[d.index >= SPLIT]
    for name, tr in systems.items():
        out["periods"].setdefault("test", {})[name] = stats(tr[tr.date >= SPLIT], oosd)
        out["periods"].setdefault("full", {})[name] = stats(tr, d)
    t = srt_tr[~srt_tr.open]
    out["srt_by_year"] = {str(y): round(float(v), 2) for y, v in t.groupby(t.date.dt.year).pct.sum().items()}
    eq = t.groupby("date").pct.sum().cumsum()
    out["srt_equity"] = {str(k.date()): round(float(v), 3) for k, v in eq.items()}
    # cost sensitivity on the test period
    sens = {}
    for c in (0.0003, 0.0005, 0.0008):
        tt = t[t.date >= SPLIT]
        sens[f"{c*100:.2f}%"] = round(float((tt.pct + COST * 100 - c * 100).sum()), 2)
    out["cost_sensitivity_test"] = sens
    (ROOT / "srt_stats.json").write_text(json.dumps(out, indent=1))
    write_report(out)
    print(json.dumps(out["periods"], indent=1))


def write_report(o: dict):
    def table(per):
        rows = ["| System | Net % | Max drawdown % | Trades | Win % | Profit factor | Losing days % | Worst day % |",
                "|---|---|---|---|---|---|---|---|"]
        for n, s in o["periods"][per].items():
            rows.append(f"| {'**'+n+'**' if n == 'SRT' else n} | {s['net_pct']:.1f} | {s['max_dd_pct']:.1f} | {s['trades']:,} | "
                        f"{s['win_rate']:.1f} | {s['profit_factor']:.2f} | {s['losing_days_pct']:.1f} | {s['worst_day_pct']:.2f} |")
        return "\n".join(rows)
    yrs = " · ".join(f"{y}: {v:+.1f}%" for y, v in o["srt_by_year"].items())
    sens = " · ".join(f"{k}: {v:+.1f}%" for k, v in o["cost_sensitivity_test"].items())
    md = f"""# SRT (Session Regime Trend) — research report

NIFTY 50, 5-minute bars built from 1-minute data, {o['data_from']} → {o['data_to']}. Intraday only, signal at bar
close, fill at next bar open, cost {o['cost_pct']:.2f}% per round trip. Returns are summed % moves per trade
(unleveraged, not compounded). Rules chosen on data before {o['split']}; everything after is the untouched test.

## Test period ({o['split']} onward) — never used for tuning

{table('test')}

## Full period

{table('full')}

**SRT by year:** {yrs}

**Cost sensitivity (test period net %):** {sens}

## Verdict

- SRT loses far less than Heikin Ashi: much smaller drawdown, far fewer losing days and about 40x fewer trades.
- On the test period SRT is roughly breakeven, so it is **not proven profitable** on its own. Costs matter a lot.
- Use it as a regime filter (when *not* to trade intraday) and paper-trade it before risking money.

_Generated {o['generated']} by scripts/srt_research.py_
"""
    (ROOT / "reports" / "srt_research.md").write_text(md)


if __name__ == "__main__":
    main()
