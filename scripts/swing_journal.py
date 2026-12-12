"""Swing trend paper journal — forward only, from START.

Rule (long only, NIFTY 50 stocks, daily candles):
  * Signal: close above the highest close of the previous 20 days AND above the 100-day average.
  * Entry: next day's open.
  * Exit: when a close falls below (highest close since entry − 3 × ATR14) or below the 100-day average;
    sold at the next day's open. Cost 0.25% per round trip (delivery STT, charges, slippage).
  * Paper portfolio: ₹80,000 in up to 5 slots of ₹16,000; when several signals come on the same day,
    the stock with the strongest 6-month return goes first.

10-year test (2016–2026, survivorship-biased: today's NIFTY 50 list): PF 1.95, +2.3% per trade, ~28 days held;
2024–26 only PF 1.07.

Outputs (closed trades are appended once and never changed):
  reports/swing_journal.csv   closed trades
  reports/swing_open.csv      trades still open (rewritten each run)
  reports/swing_summary.json  summary

    python scripts/swing_journal.py
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

REPORTS = ROOT / "reports"
CLOSED = REPORTS / "swing_journal.csv"
OPEN = REPORTS / "swing_open.csv"
SUMMARY = REPORTS / "swing_summary.json"
START = "2026-12-14"         # first entry day counted (rule fixed 2026-12-13)
COST = 0.25
CAPITAL, SLOTS = 80_000, 5
HIGH_DAYS, TREND_DAYS, K = 20, 100, 3.0
CLOSED_COLS = ["symbol", "signal_date", "entry_date", "entry", "exit_date", "exit", "days", "net_pct",
               "portfolio", "shares", "net_rupees"]
OPEN_COLS = ["symbol", "signal_date", "entry_date", "entry", "last_date", "last_close", "stop_now",
             "open_pct", "portfolio", "shares", "open_rupees"]


def rule_trades(df: pd.DataFrame, symbol: str) -> list[dict]:
    """All trades of the rule on one stock's daily candles; the last one may still be open (exit_date None)."""
    df = df[["Open", "High", "Low", "Close"]].dropna()
    idx = pd.DatetimeIndex(df.index)
    idx = idx.tz_localize(None) if idx.tz is not None else idx
    dates = idx.normalize()
    O, H, L, C = (df[c].values.astype(float) for c in ("Open", "High", "Low", "Close"))
    n = len(df)
    if n < TREND_DAYS + 3:
        return []
    prev_c = np.r_[np.nan, C[:-1]]
    tr = np.maximum(H - L, np.maximum(np.abs(H - prev_c), np.abs(L - prev_c)))
    atr = pd.Series(tr).rolling(14).mean().values
    hh = pd.Series(C).shift(1).rolling(HIGH_DAYS).max().values
    sma = pd.Series(C).rolling(TREND_DAYS).mean().values
    mom = pd.Series(C).pct_change(126).values
    out, i = [], TREND_DAYS + 1
    while i < n - 1:
        if C[i] > hh[i] and C[i] > sma[i]:
            e, j, top = O[i + 1], i + 1, C[i + 1]
            closed = False
            while j < n:
                top = max(top, C[j])
                if C[j] < top - K * atr[j] or C[j] < sma[j]:
                    closed = j + 1 < n
                    break
                j += 1
            base = {"symbol": symbol, "signal_date": dates[i], "entry_date": dates[i + 1], "entry": e,
                    "mom": float(mom[i]) if not np.isnan(mom[i]) else -9.0}
            if closed:
                x = O[j + 1]
                out.append({**base, "exit_date": dates[j + 1], "exit": x, "days": int(j + 1 - (i + 1)),
                            "net_pct": (x / e - 1) * 100 - COST})
                i = j + 1
            else:
                last = min(j, n - 1)
                stop = max(top - K * atr[last], sma[last])
                out.append({**base, "exit_date": None, "exit": None, "last_date": dates[n - 1],
                            "last_close": C[n - 1], "stop_now": stop,
                            "open_pct": (C[n - 1] / e - 1) * 100 - COST})
                break
        else:
            i += 1
    return out


def portfolio(trades: list[dict]) -> None:
    """Mark which trades the ₹80k / 5-slot paper portfolio takes (in place)."""
    holding: list[pd.Timestamp | None] = []      # exit dates of held positions (None = still open)
    for t in sorted(trades, key=lambda r: (r["entry_date"], -r["mom"], r["symbol"])):
        holding = [x for x in holding if x is None or x > t["entry_date"]]
        take = len(holding) < SLOTS
        t["portfolio"] = "yes" if take else "no"
        t["shares"] = int((CAPITAL / SLOTS) // t["entry"]) if take else 0
        if take:
            holding.append(t["exit_date"])


def main():
    from scripts.pro_research import NIFTY50
    from scripts.srt_stock_research import download
    daily = download([f"{s}.NS" for s in NIFTY50], "2y", "1d")
    trades = []
    for s in NIFTY50:
        if f"{s}.NS" in daily:
            trades += [t for t in rule_trades(daily[f"{s}.NS"], s) if str(t["entry_date"].date()) >= START]
    portfolio(trades)

    old = pd.read_csv(CLOSED, dtype=str) if CLOSED.exists() else pd.DataFrame(columns=CLOSED_COLS)
    have = set(zip(old.symbol, old.entry_date)) if len(old) else set()
    new = []
    for t in trades:
        if t["exit_date"] is None or (t["symbol"], str(t["entry_date"].date())) in have:
            continue
        new.append({"symbol": t["symbol"], "signal_date": str(t["signal_date"].date()),
                    "entry_date": str(t["entry_date"].date()), "entry": round(t["entry"], 2),
                    "exit_date": str(t["exit_date"].date()), "exit": round(t["exit"], 2), "days": t["days"],
                    "net_pct": round(t["net_pct"], 3), "portfolio": t["portfolio"], "shares": t["shares"],
                    "net_rupees": round(t["shares"] * t["entry"] * t["net_pct"] / 100, 2)})
    closed = pd.concat([old, pd.DataFrame(new, columns=CLOSED_COLS).astype(str)], ignore_index=True) if new else old
    closed = closed.sort_values(["exit_date", "symbol"], kind="stable")
    closed.to_csv(CLOSED, index=False)

    op = [{"symbol": t["symbol"], "signal_date": str(t["signal_date"].date()), "entry_date": str(t["entry_date"].date()),
           "entry": round(t["entry"], 2), "last_date": str(t["last_date"].date()), "last_close": round(t["last_close"], 2),
           "stop_now": round(t["stop_now"], 2), "open_pct": round(t["open_pct"], 3), "portfolio": t["portfolio"],
           "shares": t["shares"], "open_rupees": round(t["shares"] * t["entry"] * t["open_pct"] / 100, 2)}
          for t in trades if t["exit_date"] is None]
    pd.DataFrame(op, columns=OPEN_COLS).sort_values("entry_date").to_csv(OPEN, index=False)

    x = pd.to_numeric(closed.net_pct, errors="coerce") if len(closed) else pd.Series(dtype=float)
    pf_ = closed[closed.portfolio == "yes"] if len(closed) else closed
    w, l = x[x > 0].sum(), -x[x <= 0].sum()
    summ = {"updated": datetime.now(timezone.utc).isoformat(timespec="minutes"), "start": START,
            "closed_trades": int(len(closed)), "open_trades": len(op),
            "win_rate": round(float((x > 0).mean() * 100), 1) if len(x) else None,
            "avg_net_pct": round(float(x.mean()), 3) if len(x) else None,
            "profit_factor": round(float(w / l), 3) if l else None,
            "portfolio_closed_rupees": round(float(pd.to_numeric(pf_.net_rupees).sum()), 2) if len(pf_) else 0.0,
            "portfolio_open_rupees": round(sum(o["open_rupees"] for o in op if o["portfolio"] == "yes"), 2),
            "expected": {"source": "10-year test 2016-2026", "profit_factor": 1.95, "avg_net_pct": 2.29,
                         "recent_2024_26_profit_factor": 1.07}}
    SUMMARY.write_text(json.dumps(summ, indent=2))
    print(f"{CLOSED.name}: +{len(new)} (total {len(closed)}); open {len(op)}")
    print(json.dumps(summ, indent=2))


if __name__ == "__main__":
    main()
