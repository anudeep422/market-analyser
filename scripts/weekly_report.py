"""Weekly report card (run every Saturday by .github/workflows/weekly.yml).

Reads the frozen SRT journal files and NIFTY daily prices and writes a plain-language summary of the
finished trading week to reports/weekly_report.md (latest) and reports/weekly/<friday>.md (archive).

    python scripts/weekly_report.py [--week-ending YYYY-MM-DD]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
REPORTS = ROOT / "reports"


def _read(name: str) -> pd.DataFrame:
    f = REPORTS / name
    return pd.read_csv(f, dtype=str) if f.exists() else pd.DataFrame()


def week_bounds(today: pd.Timestamp) -> tuple[pd.Timestamp, pd.Timestamp]:
    """Monday..Friday of the latest week whose Friday is on or before today."""
    fri = today.normalize() - pd.Timedelta(days=(today.weekday() - 4) % 7)
    return fri - pd.Timedelta(days=4), fri


def stats_line(x: pd.Series) -> str:
    x = pd.to_numeric(x, errors="coerce").dropna()
    if x.empty:
        return "no trades"
    w, l = x[x > 0].sum(), -x[x <= 0].sum()
    pf = f"{w / l:.2f}" if l else "—"
    return f"{len(x)} trade{'s' if len(x) != 1 else ''} · {(x > 0).mean() * 100:.0f}% winners · average {x.mean():+.2f}% · profit factor {pf}"


def money(v: float) -> str:
    return f"{'+' if v >= 0 else '−'}₹{abs(v):,.0f}"


def nifty_week(mon, fri) -> tuple[list[str], float | None]:
    try:
        import yfinance as yf
        d = yf.Ticker("^NSEI").history(start=str((mon - pd.Timedelta(days=10)).date()),
                                       end=str((fri + pd.Timedelta(days=1)).date()), auto_adjust=False)
        d.index = d.index.tz_localize(None).normalize()
    except Exception as e:  # noqa: BLE001
        return [f"NIFTY prices not available ({e!r})."], None
    prev = d[d.index < mon]
    w = d[(d.index >= mon) & (d.index <= fri)]
    if w.empty or prev.empty:
        return ["NIFTY prices not available for this week."], None
    pc = float(prev.Close.iloc[-1])
    chg = (float(w.Close.iloc[-1]) / pc - 1) * 100
    lines = [f"NIFTY closed the week at **{w.Close.iloc[-1]:,.0f}** ({chg:+.2f}% for the week), "
             f"range {w.Low.min():,.0f} – {w.High.max():,.0f}.", "", "| Day | Close | Change |", "|---|---|---|"]
    last = pc
    for ts, r in w.iterrows():
        lines.append(f"| {ts:%a %d %b} | {r.Close:,.0f} | {(r.Close / last - 1) * 100:+.2f}% |")
        last = r.Close
    return lines, chg


def basket_section(title: str, b: pd.DataFrame, mon, fri) -> list[str]:
    out = [f"### {title}"]
    if b.empty:
        return out + ["Not recorded yet."]
    b = b.assign(d=pd.to_datetime(b.date))
    counted = b[b.note.str.startswith(("paper trade", "NO TRADE"), na=False)]
    wk = counted[(counted.d >= mon) & (counted.d <= fri)]
    if wk.empty:
        out.append("No counted days this week.")
    else:
        out += ["| Day | Stock | Side | Entry → Exit | Result |", "|---|---|---|---|---|"]
        for r in wk.itertuples():
            if r.symbol and str(r.symbol) != "nan":
                out.append(f"| {r.d:%a %d %b} | {r.symbol} | {r.side} | {r.entry_time} {float(r.entry):,.2f} → "
                           f"{r.exit_time} {float(r.exit):,.2f} | {float(r.net_pct):+.2f}% ({money(float(r.net_rupees))}) |")
            else:
                out.append(f"| {r.d:%a %d %b} | — | — | {r.note} | ₹0 |")
        out.append(f"\n**This week: {money(pd.to_numeric(wk.net_rupees).sum())}**")
    trades = counted[counted.symbol.notna() & (counted.symbol != "")]
    if len(counted):
        out.append(f"Since {counted.d.min():%d %b}: {stats_line(trades.net_pct)} · total "
                   f"**{money(pd.to_numeric(counted.net_rupees).sum())}** on ₹80,000.")
    return out


TARGET_TRADES = 35      # judge the rules only after this many counted basket trades
KEEP_PF, STOP_PF, STOP_DD = 1.1, 0.9, -6.0   # decision rules agreed on 2026-12-14


def tracker(b: pd.DataFrame, capital: float = 80_000) -> dict:
    """Progress and verdict for one basket journal (counted rows only)."""
    if b.empty:
        return {"trades": 0, "days": 0, "pf": None, "dd": 0.0, "rupees": 0.0, "verdict": "Not recorded yet", "icon": "⏳"}
    c = b[b.note.str.startswith(("paper trade", "NO TRADE"), na=False)]
    t = c[c.symbol.notna() & (c.symbol.astype(str) != "") & (c.symbol.astype(str) != "nan")]
    x = pd.to_numeric(t.net_pct, errors="coerce").dropna()
    w, l = x[x > 0].sum(), -x[x <= 0].sum()
    pf = float(w / l) if l else None
    eq = pd.to_numeric(c.net_rupees, errors="coerce").fillna(0).cumsum()
    e0 = pd.concat([pd.Series([0.0]), eq], ignore_index=True)       # start from 0 so a first loss counts
    dd = float((e0 - e0.cummax()).min() / capital * 100)
    n = len(x)
    if dd <= STOP_DD:
        v, icon = f"Stop: drawdown {dd:.1f}% is worse than {STOP_DD:.0f}%", "❌"
    elif n < TARGET_TRADES:
        v, icon = f"Too early — {TARGET_TRADES - n} more trades needed", "⏳"
    elif pf is not None and pf < STOP_PF:
        v, icon = f"Stop: profit factor below {STOP_PF}", "❌"
    elif pf is None or pf >= KEEP_PF:
        v, icon = f"Working: profit factor {KEEP_PF} or better", "✅"
    else:
        v, icon = "No clear edge yet — keep paper trading", "⚠️"
    return {"trades": n, "days": len(c), "pf": pf, "dd": dd, "rupees": float(eq.iloc[-1]) if len(eq) else 0.0,
            "verdict": v, "icon": icon, "last": str(c.date.max()) if len(c) else ""}


def tracker_section() -> list[str]:
    out = ["## 🎯 Is SRT working? (decision tracker)",
           f"Rules agreed in advance: judge after **{TARGET_TRADES} basket trades**. Profit factor {KEEP_PF}+ → working; "
           f"below {STOP_PF} → stop; a drawdown worse than {STOP_DD:.0f}% of ₹80,000 → stop at any time.", "",
           "| Basket | Progress | Trades | Profit factor | Worst drawdown | Total | Verdict |",
           "|---|---|---|---|---|---|---|"]
    for name, f in (("Market agrees (main rule)", "srt_basket_agree_journal.csv"),
                    ("First signal", "srt_basket_journal.csv")):
        k = tracker(_read(f))
        bar = "▓" * min(10, k["trades"] * 10 // TARGET_TRADES) + "░" * (10 - min(10, k["trades"] * 10 // TARGET_TRADES))
        pf = "—" if k["pf"] is None else f"{k['pf']:.2f}"
        out.append(f"| {name} | {bar} | {k['trades']}/{TARGET_TRADES} | {pf} | {k['dd']:.1f}% | {money(k['rupees'])} | "
                   f"{k['icon']} {k['verdict']} |")
    out.append("\nBacktest expectation for the basket: profit factor about 1.1–1.2, worst drawdown about −3%.")
    return out


def swing_section(mon, fri) -> list[str]:
    out = ["## 🌊 Swing trend journal (₹80,000, up to 5 stocks, held for weeks)"]
    closed, op = _read("swing_journal.csv"), _read("swing_open.csv")
    if closed.empty and op.empty:
        return out + ["No swing trades yet (counted from 14 Dec 2026)."]
    if len(closed):
        c = closed.assign(d=pd.to_datetime(closed.exit_date))
        wk = c[(c.d >= mon) & (c.d <= fri)]
        for r in wk.itertuples():
            tag = f" · portfolio {money(float(r.net_rupees))}" if r.portfolio == "yes" else ""
            out.append(f"- Closed {r.symbol}: {r.entry_date} at {float(r.entry):,.2f} → {r.exit_date} at "
                       f"{float(r.exit):,.2f} ({r.days} days) = {float(r.net_pct):+.2f}%{tag}")
        out.append(f"- All closed swing trades so far: {stats_line(c.net_pct)}.")
    port = op[op.portfolio == "yes"] if len(op) else op
    if len(port):
        out += ["", "Open in the paper portfolio:", "", "| Stock | Since | Entry | Last | Stop now | Open result |",
                "|---|---|---|---|---|---|"]
        for r in port.itertuples():
            out.append(f"| {r.symbol} | {r.entry_date} | {float(r.entry):,.2f} | {float(r.last_close):,.2f} | "
                       f"{float(r.stop_now):,.2f} | {float(r.open_pct):+.2f}% ({money(float(r.open_rupees))}) |")
    return out


def build(today: pd.Timestamp) -> tuple[str, pd.Timestamp]:
    mon, fri = week_bounds(today)
    tr, days = _read("srt_journal.csv"), _read("srt_days.csv")
    lines = [f"# Weekly report · {mon:%d %b} – {fri:%d %b %Y}", "",
             "Paper results only: the rules' trades, recorded automatically and never edited. Not advice.", ""]
    nl, _ = nifty_week(mon, fri)
    lines += ["## 📈 NIFTY this week", *nl, ""]

    lines.append("## 🧭 Day types")
    if len(days):
        dd = days.assign(d=pd.to_datetime(days.date))
        dd = dd[(dd.d >= mon) & (dd.d <= fri)]
        ni = dd[dd.kind == "index"]
        st_ = dd[dd.kind == "stock"]
        if len(ni):
            tf = ni[ni.day_type == "trend"]
            lines.append(f"- NIFTY: **{len(tf)} trend-friendly**, {len(ni) - len(tf)} sit-out (of {len(ni)} recorded days)"
                         + (f" ({', '.join(f'{d:%a}' for d in tf.d)})" if len(tf) else "") + ".")
        if len(st_):
            lines.append(f"- Stocks: {(st_.day_type == 'trend').mean() * 100:.0f}% of stock-days were trend-friendly.")
    else:
        lines.append("Not recorded yet.")
    lines.append("")

    lines.append("## 🎯 SRT signals this week")
    if len(tr):
        t = tr.assign(d=pd.to_datetime(tr.date))
        t = t[(t.d >= mon) & (t.d <= fri)]
        ti, ts_ = t[t.kind == "index"], t[t.kind == "stock"]
        lines.append(f"- **NIFTY:** {stats_line(ti.net_pct)}.")
        for r in ti.itertuples():
            lines.append(f"  - {r.d:%a}: {r.side} {r.entry_time} at {float(r.entry):,.0f} → {r.exit_time} at "
                         f"{float(r.exit):,.0f} = **{float(r.points):+.0f} points**")
        lines.append(f"- **All stock signals:** {stats_line(ts_.net_pct)}.")
        if len(ts_):
            x = ts_.assign(n=pd.to_numeric(ts_.net_pct))
            best, worst = x.loc[x.n.idxmax()], x.loc[x.n.idxmin()]
            lines.append(f"  - Best: {best.symbol} {best.side} on {best.d:%a} ({best.n:+.2f}%). "
                         f"Worst: {worst.symbol} {worst.side} on {worst.d:%a} ({worst.n:+.2f}%).")
            if "breadth" in x.columns:
                import market_breadth as MBR
                b = pd.to_numeric(x.breadth, errors="coerce")
                v = pd.Series([MBR.verdict(1 if s == "LONG" else -1, z) for s, z in zip(x.side, b)], index=x.index)
                if (v != "unknown").any():
                    lines.append(f"  - With market agreement: {stats_line(x.n[v == 'agree'])}.")
                    lines.append(f"  - Without it (mixed / against): {stats_line(x.n[v.isin(['mixed', 'against'])])}.")
    else:
        lines.append("Not recorded yet.")
    lines.append("")

    lines += ["## 💼 Paper baskets (₹80,000, one trade a day)", *basket_section(
        "First signal of the day", _read("srt_basket_journal.csv"), mon, fri), "", *basket_section(
        "First signal the market agrees with", _read("srt_basket_agree_journal.csv"), mon, fri), ""]

    lines += tracker_section() + [""]
    lines += swing_section(mon, fri) + [""]
    lines += ["## 📝 Reminders for next week",
              "- Trade only on trend-friendly days, only signals marked ✅ with the market.",
              "- One loss and done for the day. Always use the stop; size with the 📏 calculator.",
              "- A losing week is normal. Judge the rules after 2–3 months, not after one week.", ""]
    return "\n".join(lines), fri


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--week-ending", default=None)
    a = ap.parse_args()
    today = pd.Timestamp(a.week_ending) if a.week_ending else pd.Timestamp.now(tz="Asia/Kolkata").tz_localize(None)
    text, fri = build(today)
    (REPORTS / "weekly").mkdir(parents=True, exist_ok=True)
    (REPORTS / "weekly" / f"{fri:%Y-%m-%d}.md").write_text(text)
    (REPORTS / "weekly_report.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
