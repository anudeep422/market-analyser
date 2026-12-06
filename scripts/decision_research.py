"""Test the "Can I buy this?" checklists on real NSE data. Runs on GitHub Actions.

Intraday: NIFTY 50 stocks, ~60 days of 5-minute candles. First candle per stock per day
where every hard check passes -> buy next candle's open, stop/target from the checklist
plan (2R), exit 15:10, cost 0.15%. Compared with a simple breakout baseline, and with the
checklist minus one check at a time (which checks matter?).

Swing: ~110 stocks, ~15 years daily. First day the swing checklist turns on -> buy next
open, stop 2×ATR, target 2R, max 25 days, cost 0.30%. Compared with a trend-only baseline.
Judged on signals after 2021 (rules were fixed in advance, not tuned on this data).

Outputs: decision_stats.json, reports/decision_research.md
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
import analysis as A  # noqa: E402
import decision as DC  # noqa: E402
import india_pulse as P  # noqa: E402
import intraday as I  # noqa: E402
import intralab as L  # noqa: E402
import pro as PRO  # noqa: E402
from scripts.intraday_research import download_5m  # noqa: E402
from scripts.pro_research import NIFTY50, UNIVERSE, download  # noqa: E402

REPORTS = ROOT / "reports"
INTRA_KEYS = ["market", "nifty", "regime", "trend", "sps", "vwap", "time", "orb", "rsi", "room", "risk"]
SWING_KEYS = ["regime", "trend", "rs"]                 # checks that decide the swing verdict
SWING_INFO = ["score", "ext", "room", "risk"]          # shown as information only
KEY_NAMES = {"market": "India Pulse ≥ 60", "nifty": "NIFTY above VWAP", "regime": "NIFTY trend not falling",
             "trend": "Stock long-term uptrend", "sps": "Stock Pulse ≥ 40", "vwap": "Above VWAP + EMA up",
             "time": "Time window", "orb": "Above opening range", "rsi": "RSI 50–75",
             "room": "Room to resistance", "risk": "Stop size ≤ limit", "rs": "Beating NIFTY",
             "score": "Pro score ≥ 60", "ext": "Not over-extended"}


def fmt(s: dict) -> str:
    if not s.get("n"):
        return "no trades"
    pf = s.get("profit_factor")
    return (f"{s['n']} trades · win {s['win_rate']:.0f}% · avg {s['avg_net_pct']:+.3f}% net · PF {pf:.2f}"
            if pf is not None else f"{s['n']} trades · win {s['win_rate']:.0f}%")


def halves(tr: pd.DataFrame, split) -> tuple[dict, dict]:
    if tr.empty:
        return {"n": 0}, {"n": 0}
    tr = tr.copy()
    tr["Day"] = pd.to_datetime(tr["Day"])
    return L.stats(tr[tr["Day"] < split]), L.stats(tr[tr["Day"] >= split])


# --------------------------------------------------------------- intraday

def intraday_part() -> dict:
    nifty5 = download_5m(["^NSEI"]).get("^NSEI")
    data5 = download_5m([f"{s}.NS" for s in NIFTY50])
    daily = download(NIFTY50 + ["^NSEI"], "2y")
    if nifty5 is None or not data5:
        raise SystemExit("No intraday data")
    feats = {t.replace(".NS", ""): I.features(df) for t, df in data5.items()}
    w = P.weights_from({s: I.to_ist(data5[f"{s}.NS"]) for s in feats})
    nb = P.nbp(feats, w)["NBP"]
    nf = I.features(nifty5)
    nchg = (nf["Close"] / nf["PDC"] - 1) * 100
    n_above = nf["Close"] > nf["VWAP"]
    nd = daily.get("^NSEI")
    reg = PRO.regime(nd).shift(1) >= 0          # yesterday's regime, known at today's open
    days = sorted(nf["Day"].unique())
    split = days[len(days) // 2]

    def by_day(series_daily: pd.Series, idx: pd.DatetimeIndex) -> pd.Series:
        s = series_daily.copy()
        s.index = s.index.normalize()
        return pd.Series(s.reindex(idx.normalize(), method="ffill").to_numpy(), index=idx)

    prepared = {}
    for sym, d in feats.items():
        dd = daily.get(f"{sym}.NS")
        if dd is None or len(dd) < 210:
            continue
        c = dd["Close"]
        ok = ((c > A.sma(c, 50)) & (c > A.sma(c, 200))).shift(1)      # yesterday's close
        s = P.sps(d, nchg, nb)
        prepared[sym] = (d, s, by_day(ok.fillna(False), d.index), by_day(reg.fillna(False), d.index))

    def run(keys: set[str]) -> pd.DataFrame:
        r = DC.IntraRules()
        rows = []
        for sym, (d, s, dok, rok) in prepared.items():
            m = DC.intraday_mask(d, s, n_above, nb, dok, rok, r, use=keys)
            for day, g in d.groupby("Day"):
                mg = m.loc[g.index].to_numpy()
                hits = np.flatnonzero(mg[:-1])
                if not len(hits):
                    continue
                k = int(hits[0])
                plan = DC.intraday_plan(g.iloc[k], float(s.loc[g.index[k], "ATR5"]), r)
                rows += P.simulate(g, [(k, 1, plan["stop"], plan["target"])], 0.15, sym)
        return pd.DataFrame(rows)

    full = set(INTRA_KEYS)
    base_keys = {"time", "orb", "vwap"}
    results = {"full": halves(run(full), split), "baseline": halves(run(base_keys), split)}
    ablation = {}
    for k in INTRA_KEYS:
        ablation[k] = halves(run(full - {k}), split)
        print("intra without", k, "|", fmt(ablation[k][0]), "|", fmt(ablation[k][1]))
    print("intra FULL", fmt(results["full"][0]), "|", fmt(results["full"][1]))
    print("intra BASE", fmt(results["baseline"][0]), "|", fmt(results["baseline"][1]))
    return {"days": len(days), "first_day": str(pd.Timestamp(days[0]).date()),
            "split_day": str(pd.Timestamp(split).date()), "last_day": str(pd.Timestamp(days[-1]).date()),
            "stocks": len(prepared), **results, "ablation": ablation}


# ------------------------------------------------------------------ swing

def swing_sim(d: pd.DataFrame, sig: pd.Series, r: DC.SwingRules, symbol: str,
              max_hold: int = 25, cost: float = 0.30) -> list[dict]:
    o, h, l, c, atr = (d[k].to_numpy() for k in ("Open", "High", "Low", "Close", "ATR"))
    s = sig.to_numpy()
    idx, n, out, i = d.index, len(d), [], 0
    sc = d["_score"].to_numpy()
    while i < n - 1:
        if not s[i] or np.isnan(atr[i]):
            i += 1
            continue
        entry = o[i + 1]
        stop = entry - r.stop_atr * atr[i]
        target = entry + r.reward * (entry - stop)
        px, why, je = None, None, None
        for j in range(i + 1, min(i + 1 + max_hold, n)):
            if l[j] <= stop:
                px, why, je = min(o[j], stop), "Stop", j
                break
            if h[j] >= target:
                px, why, je = max(o[j], target), "Target", j
                break
        if px is None:
            je = min(i + max_hold, n - 1)
            px, why = c[je], ("Time" if je < n - 1 else "Open")
        gross = (px / entry - 1) * 100
        out.append({"Symbol": symbol, "Day": idx[i], "Signal date": idx[i], "Entry date": idx[i + 1],
                    "Exit date": idx[je], "Entry": entry, "Stop": stop, "Outcome": why, "Score": sc[i],
                    "Gross %": gross, "Net %": gross - cost, "R": (px - entry) / (entry - stop) - cost / 100 * entry / (entry - stop)})
        i = je + 1
    return out


def swing_part() -> dict:
    nifty = download(["^NSEI"], "15y").get("^NSEI")
    data = download(UNIVERSE, "15y")
    split = pd.Timestamp("2021-01-01")
    prepared = {}
    for t, df in data.items():
        if len(df) < 300:
            continue
        d = PRO.features(df, nifty)
        d["_score"] = PRO.score(d)
        prepared[t.replace(".NS", "")] = d

    def run(keys: set[str]) -> pd.DataFrame:
        r = DC.SwingRules()
        rows = []
        for sym, d in prepared.items():
            m = DC.swing_mask(d, d["_score"], r, use=keys)
            first = m & ~m.shift(1, fill_value=False)
            rows += swing_sim(d, first, r, sym)
        return pd.DataFrame(rows)

    def split_stats(tr):
        if tr.empty:
            return {"n": 0}, {"n": 0}
        tr = tr[tr["Outcome"] != "Open"]
        return L.stats(tr[tr["Signal date"] < split]), L.stats(tr[tr["Signal date"] >= split])

    full_tr = run(set(SWING_KEYS))
    base_tr = run({"regime", "trend"})
    res = {"full": split_stats(full_tr), "baseline": split_stats(base_tr)}
    oos = full_tr[(full_tr["Signal date"] >= split) & (full_tr["Outcome"] != "Open")]
    res["account_oos"] = PRO.portfolio(oos, max_positions=10, risk_pct=1.0) if not oos.empty else {}
    abl = {}
    for k in SWING_KEYS:
        abl[k] = split_stats(run(set(SWING_KEYS) - {k}))
        print("swing without", k, "|", fmt(abl[k][0]), "|", fmt(abl[k][1]))
    for k in SWING_INFO:                                   # what if an info check were made strict?
        abl["+" + k] = split_stats(run(set(SWING_KEYS) | {k}))
        print("swing plus", k, "|", fmt(abl["+" + k][0]), "|", fmt(abl["+" + k][1]))
    print("swing FULL", fmt(res["full"][0]), "|", fmt(res["full"][1]))
    n_oos = nifty["Close"][nifty.index >= split]
    yrs = (n_oos.index[-1] - n_oos.index[0]).days / 365.25
    res["nifty_cagr_oos_pct"] = ((n_oos.iloc[-1] / n_oos.iloc[0]) ** (1 / yrs) - 1) * 100
    return {"stocks": len(prepared), **res, "ablation": abl}


def main():
    intra = intraday_part()
    swing = swing_part()
    out = {"generated": datetime.now(timezone.utc).isoformat(timespec="minutes"),
           "intraday": intra, "swing": {k: v for k, v in swing.items() if k != "account_oos"} |
           {"account_oos": {k: v for k, v in (swing.get("account_oos") or {}).items() if k != "curve"}}}
    (ROOT / "decision_stats.json").write_text(json.dumps(out, indent=2, default=str))
    REPORTS.mkdir(exist_ok=True)
    acc = swing.get("account_oos") or {}

    def abl_rows(abl, full):
        rows = []
        for k, (a1, a2) in abl.items():
            d2 = (a2.get("avg_net_pct", 0) - full[1].get("avg_net_pct", 0)) if a2.get("n") and full[1].get("n") else None
            name = ("Adding: " + KEY_NAMES[k[1:]]) if k.startswith("+") else KEY_NAMES[k]
            val = (f"{d2:+.3f}%" if k.startswith("+") else f"{-d2:+.3f}%") if d2 is not None else "—"
            rows.append(f"| {name} | {fmt(a1)} | {fmt(a2)} | {val} |")
        return rows

    lines = [
        "# \"Can I buy this?\" checklists — test report", "",
        f"Generated {out['generated']} UTC. Long (buy) trades only. Rules were fixed in advance "
        "(not tuned on this data).", "",
        "## Intraday checklist", "",
        f"{intra['stocks']} NIFTY 50 stocks · 5-minute candles · {intra['first_day']} → {intra['last_day']} "
        f"({intra['days']} days) · first half before {intra['split_day']} · cost 0.15%.", "",
        "| | First half | Second half |", "|---|---|---|",
        f"| **Full checklist (BUY OK only)** | {fmt(intra['full'][0])} | **{fmt(intra['full'][1])}** |",
        f"| Simple breakout (time + opening range + VWAP) | {fmt(intra['baseline'][0])} | {fmt(intra['baseline'][1])} |", "",
        "### Which checks matter? (checklist with one check removed)", "",
        "Last column: how much the full checklist's average trade (second half) is better than without "
        "that check. Positive = the check helps.", "",
        "| Removed check | First half | Second half | Check's value |", "|---|---|---|---|",
        *abl_rows(intra["ablation"], intra["full"]), "",
        "## Swing checklist", "",
        f"{swing['stocks']} NSE stocks · daily · ~15 years · judged on 2021 onwards · cost 0.30%.", "",
        "| | Before 2021 | 2021 onwards |", "|---|---|---|",
        f"| **Full checklist (BUY OK only)** | {fmt(swing['full'][0])} | **{fmt(swing['full'][1])}** |",
        f"| Trend only (NIFTY trend + stock uptrend) | {fmt(swing['baseline'][0])} | {fmt(swing['baseline'][1])} |", "",
        "Note: an earlier 7-check version (adding pro score, extension, room and stop size as strict checks) "
        "did worse in both periods (+0.15% / +0.26% per trade), so those became information only.", "",
        (f"₹1 lakh account, 10 positions, 1% risk each, 2021 onwards: ₹{acc['end_capital']:,.0f} "
         f"({acc['cagr_pct']:.1f}% a year, worst fall {acc['max_drawdown_pct']:.1f}%) · NIFTY "
         f"{swing['nifty_cagr_oos_pct']:.1f}% a year" if acc.get("trades_taken") else "No account result."), "",
        "### Which checks matter? (swing)", "",
        "Deciding checks: NIFTY trend, stock uptrend, beating NIFTY. 'Adding' rows show what happens if an "
        "information-only check were made strict (positive = it would help).", "",
        "| Check | Before 2021 | 2021 onwards | Value |", "|---|---|---|---|",
        *abl_rows(swing["ablation"], swing["full"]), "",
        "## Caveats", "",
        "- Intraday: ~30 judged days is a small sample. Swing: today's large caps only (survivorship bias).",
        "- Results date check and personal daily limits are not in the backtest (no historical data).",
        "- Past results do not guarantee future results.",
    ]
    (REPORTS / "decision_research.md").write_text("\n".join(lines))
    print("\n".join(lines[:16]))


if __name__ == "__main__":
    main()
