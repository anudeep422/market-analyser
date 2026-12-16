"""End-of-day review (run after the close by .github/workflows/review.yml).

Plain-language summary of the finished session: NIFTY, sectors, NIFTY 50 stocks up/down, market agreement
through the day, and what the SRT rules said vs what happened (including the decision tracker).
Writes reports/daily_review.md (latest) and reports/daily/<date>.md (archive). Paper / education only.

    python scripts/daily_review.py [--date YYYY-MM-DD]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
REPORTS = ROOT / "reports"

import srt  # noqa: E402

SECTORS = {"^NSEBANK": "Bank NIFTY", "^CNXIT": "IT", "^CNXAUTO": "Auto", "^CNXFMCG": "FMCG",
           "^CNXMETAL": "Metal", "^CNXPHARMA": "Pharma", "^CNXREALTY": "Realty", "^CNXENERGY": "Energy",
           "^CNXPSUBANK": "PSU Bank", "^NSEMDCP50": "Midcap 50"}


def pct(a: float, b: float) -> float:
    return (a / b - 1) * 100 if b else 0.0


def first_break(day: pd.DataFrame, p: srt.Params = srt.Params()) -> dict | None:
    """First 5-min close outside the opening range on the TWAP side, within entry hours, and its result
    at the 15:10 exit (next candle's open). Used to show what trading a sit-out day would have done."""
    if len(day) <= p.or_bars:
        return None
    oh, ol = day.High.iloc[:p.or_bars].max(), day.Low.iloc[:p.or_bars].min()
    twap = ((day.High + day.Low + day.Close) / 3).expanding().mean()
    for i in range(p.or_bars, len(day) - 1):
        t = day.index[i].time()
        if p.lunch[0] <= t < p.lunch[1] or t >= p.last_entry:
            continue
        c = day.Close.iloc[i]
        side = 1 if c > oh and c > twap.iloc[i] else -1 if c < ol and c < twap.iloc[i] else 0
        if not side:
            continue
        entry = float(day.Open.iloc[i + 1])
        ex = day[day.index.time > pd.Timestamp("15:10").time()]
        exit_ = float(ex.Open.iloc[0]) if len(ex) else float(day.Close.iloc[-1])
        return {"side": "BUY" if side == 1 else "SELL", "time": day.index[i + 1].strftime("%H:%M"),
                "entry": entry, "exit": exit_, "points": round((exit_ - entry) * side, 2), "or_h": oh, "or_l": ol}
    return None


def _yf_daily(tickers: list[str]) -> pd.DataFrame:
    import yfinance as yf
    d = yf.download(tickers, period="10d", interval="1d", auto_adjust=False, progress=False, threads=False)["Close"]
    d.index = pd.DatetimeIndex(d.index).tz_localize(None).normalize()
    return d


def market_section(day: pd.Timestamp) -> tuple[list[str], bool]:
    import yfinance as yf
    from scripts.pro_research import NIFTY50
    idx = _yf_daily(["^NSEI", "^INDIAVIX", *SECTORS])
    try:
        m5 = yf.Ticker("^NSEI").history(period="5d", interval="5m")
        m5.index = m5.index.tz_convert("Asia/Kolkata").tz_localize(None)
    except Exception:  # noqa: BLE001
        m5 = pd.DataFrame(columns=["Open", "High", "Low", "Close"])
    m = m5[m5.index.normalize() == day]
    nd = idx["^NSEI"].dropna() if "^NSEI" in idx else pd.Series(dtype=float)
    # Yahoo sometimes drops a whole session from the NIFTY daily history: fall back to 5-minute candles
    if day in nd.index:
        n_c = float(nd.loc[day])
    elif len(m):
        n_c = float(m.Close.iloc[-1])
    else:
        return [f"No NSE session found for {day:%a %d %b %Y} (holiday or data not ready)."], False
    prev_d = nd[nd.index < day]
    n_p = float(prev_d.iloc[-1]) if len(prev_d) else float("nan")
    before = m5[(m5.index.normalize() < day) & ((m5.index.normalize() > prev_d.index[-1]) if len(prev_d) else True)]
    if len(before):
        n_p = float(before.Close.iloc[-1])
    out = ["## 📈 NIFTY"]
    if len(m):
        hi_t, lo_t = m.High.idxmax(), m.Low.idxmin()
        out += [f"Open **{m.Open.iloc[0]:,.0f}** · High **{m.High.max():,.0f}** ({hi_t:%H:%M}) · "
                f"Low **{m.Low.min():,.0f}** ({lo_t:%H:%M}) · Close **{n_c:,.0f}** ({pct(n_c, n_p):+.2f}%)",
                f"Range {m.High.max() - m.Low.min():,.0f} points. Gap at open: {m.Open.iloc[0] - n_p:+,.0f} points."]
    else:
        out.append(f"Close **{n_c:,.0f}** ({pct(n_c, n_p):+.2f}%).")
    vix = idx["^INDIAVIX"].dropna()
    if len(vix) > 1 and vix.index[-1] == day:
        out.append(f"India VIX {vix.iloc[-1]:.2f} ({pct(vix.iloc[-1], vix.iloc[-2]):+.1f}%).")

    rows = []
    for s, name in SECTORS.items():
        c = idx[s].dropna() if s in idx else pd.Series(dtype=float)
        if len(c) > 1 and c.index[-1] == day:
            rows.append((name, pct(c.iloc[-1], c.iloc[-2])))
    if rows:
        rows.sort(key=lambda r: -r[1])
        out += ["", "## 🏭 Sectors", "| Sector | Change |", "|---|---|"] + [f"| {n} | {v:+.2f}% |" for n, v in rows]

    st = _yf_daily([f"{s}.NS" for s in NIFTY50])
    ch = {}
    for s in NIFTY50:
        c = st[f"{s}.NS"].dropna() if f"{s}.NS" in st else pd.Series(dtype=float)
        if len(c) > 1 and c.index[-1] == day:
            ch[s] = pct(c.iloc[-1], c.iloc[-2])
    if ch:
        c = pd.Series(ch).sort_values()
        up, dn = int((c > 0).sum()), int((c < 0).sum())
        out += ["", "## 📊 NIFTY 50 stocks",
                f"**{up} up · {dn} down.**" + (" The index hid a weak market." if dn >= 2 * up and pct(n_c, n_p) > -0.3
                                               else " The index hid a strong market." if up >= 2 * dn and pct(n_c, n_p) < 0.3
                                               else ""),
                "- Top: " + ", ".join(f"{k} {v:+.1f}%" for k, v in c.tail(5)[::-1].items()),
                "- Bottom: " + ", ".join(f"{k} {v:+.1f}%" for k, v in c.head(5).items())]
    return out, True


def srt_section(day: pd.Timestamp, now: pd.Timestamp) -> list[str]:
    import srt_journal as J
    from scripts.pro_research import NIFTY50
    import market_breadth as MBR
    ds = str(day.date())
    out = ["## 🧭 What the rules said vs what happened"]

    # NIFTY: GitHub 1-min history plus today's Yahoo 5-min candles if GitHub isn't updated yet
    nt, nd, nb = [], [], pd.DataFrame()
    try:
        import yfinance as yf
        p = srt.Params()
        base = srt.to_5min(srt.fetch_github_nifty(4))
        live = yf.Ticker("^NSEI").history(period="5d", interval="5m")
        bars, trades, ctx = srt.compute(srt.merge_live(base, live), p)
        nt, nd = J.day_rows("NIFTY 50", "index", bars, trades, ctx, p, J.completed_days(bars, ds, now))
        nd = [r for r in nd if r["date"] == ds]
        nt = [r for r in nt if r["date"] == ds]
        nb = bars[bars.date == day]
    except Exception as e:  # noqa: BLE001
        out.append(f"- NIFTY rule data not available ({e!r}).")
    if nd:
        r = nd[0]
        if r["day_type"] == "trend":
            out.append(f"- **NIFTY:** trend-friendly day (CPR rank {r['cpr_pct']:.0f}%). "
                       + ("No signal came." if not nt else ""))
            for x in nt:
                out.append(f"  - {'BUY' if x['side'] == 'LONG' else 'SELL'} {x['entry_time']} at {x['entry']:,.0f} → "
                           f"{x['exit_time']} at {x['exit']:,.0f} = **{x['points']:+.0f} points** "
                           f"({'✅' if x['net_pct'] > 0 else '❌'})")
        else:
            line = f"- **NIFTY:** sit-out day (CPR rank {r['cpr_pct']:.0f}%) → no trade."
            try:
                fb = first_break(nb)
            except Exception:  # noqa: BLE001
                fb = None
            if fb:
                ok = fb["points"] <= 0
                line += (f" A breakout trader would have {fb['side'].lower() == 'buy' and 'bought' or 'sold'} at "
                         f"{fb['time']} ({fb['entry']:,.0f}) and exited at 15:10 ({fb['exit']:,.0f}): "
                         f"**{fb['points']:+.0f} points**. "
                         + ("Skipping was right ✅" if ok else
                            "That one would have worked — sit-out days still lose on average (PF 0.75), so one day "
                            "doesn't change the rule."))
            else:
                line += " No clean breakout came either."
            out.append(line)

    # Stocks
    try:
        tr, dd, br = J.stock_rows(ds, now, NIFTY50, with_breadth=True)
    except Exception as e:  # noqa: BLE001
        return out + [f"- Stock rule data not available ({e!r})."]
    tr = [r for r in tr if r["date"] == ds]
    dd = [r for r in dd if r["date"] == ds]
    if not dd:
        return out + ["- Stock data for today not ready."]
    trend = [r for r in dd if r["day_type"] == "trend"]
    out.append(f"- **Stocks:** {len(trend)} of {len(dd)} NIFTY 50 stocks had a trend-friendly day; "
               f"{len(tr)} SRT signal{'s' if len(tr) != 1 else ''} in all.")
    if tr:
        t = pd.DataFrame(tr)
        agree = J._agrees(t)
        a, n = t[agree], t[~agree]
        if len(a):
            out += ["", "Signals the market agreed with (the ones the app says TRADE):", "",
                    "| Stock | Side | Entry | Exit | Result |", "|---|---|---|---|---|"]
            for x in a.sort_values("entry_time").itertuples():
                out.append(f"| {x.symbol} | {'BUY' if x.side == 'LONG' else 'SELL'} | {x.entry_time} {x.entry:,.2f} | "
                           f"{x.exit_time} {x.exit:,.2f} | {x.net_pct:+.2f}% {'✅' if x.net_pct > 0 else '❌'} |")
            out.append(f"\nTogether: {a.net_pct.sum():+.2f}% (average {a.net_pct.mean():+.2f}% per trade, after costs).")
            first = a.sort_values("entry_time").iloc[0]
            same, flip = a[a.side == first.side], a[a.side != first.side]
            if len(flip):
                out.append(f"- Today's first clean signal was a **{'BUY' if first.side == 'LONG' else 'SELL'}** "
                           f"({first.symbol} {first.entry_time}). Same direction: {len(same)} trades, {same.net_pct.sum():+.2f}%. "
                           f"Flips (opposite direction, the app now says SKIP): {len(flip)} trades, {flip.net_pct.sum():+.2f}%.")
        else:
            out.append("- No signal had market agreement → **no TRADE today** for stocks.")
        if len(n):
            out.append(f"- Signals the app said **SKIP** (market mixed or against): {len(n)}, together "
                       f"{n.net_pct.sum():+.2f}% ({'skipping helped ✅' if n.net_pct.sum() <= 0 else 'they would have made money today'}).")
        bk = J.basket(t, pd.DataFrame(dd), agree_only=True)
        bk = bk[bk.date == ds]
        if len(bk) and str(bk.symbol.iloc[0]):
            r = bk.iloc[0]
            out.append(f"- **Paper basket (₹80,000):** {r.symbol} {r.side} at {r.entry_time} → "
                       f"{float(r.net_pct):+.2f}% = **{'+' if r.net_rupees >= 0 else '−'}₹{abs(r.net_rupees):,.0f}**.")
    if br is not None and len(br):
        b = br[br.index.normalize() == day].dropna()
        if len(b):
            pts = b[b.index.minute.isin([0, 30])]
            out += ["", "## 🌡️ Market agreement through the day (share of NIFTY 50 above their TWAP)", "",
                    "| " + " | ".join(f"{t:%H:%M}" for t in pts.index) + " |",
                    "|" + "---|" * len(pts),
                    "| " + " | ".join(f"{v * 100:.0f}%" for v in pts.values) + " |",
                    "",
                    f"Highest {b.max() * 100:.0f}%, lowest {b.min() * 100:.0f}%. "
                    + ("It reached 65%+ (BUY signals could count). " if b.max() >= MBR.THRESHOLD else "")
                    + ("It fell to 35% or less (SELL signals could count)." if b.min() <= 1 - MBR.THRESHOLD else "")]
    return out


def build(day: pd.Timestamp, now: pd.Timestamp) -> str | None:
    mk, ok = market_section(day)
    if not ok:
        print(mk[0])
        return None
    import weekly_report as W
    lines = [f"# Day review · {day:%a %d %b %Y}", "",
             "Made automatically after the close. Paper / education only — not advice.", ""]
    lines += mk + [""] + srt_section(day, now) + [""] + W.tracker_section() + [
        "", "_The tracker counts the frozen journal, which updates after the evening run; today may appear tomorrow._"]
    return "\n".join(lines)


def days_to_review(now: pd.Timestamp, have: set[str], back: int = 4, limit: int = 3) -> list[pd.Timestamp]:
    """Finished weekdays in the last `back` days that have no review yet (GitHub schedules can run many hours
    late, so a run reviews what it missed instead of only "today")."""
    today = now.normalize()
    out = []
    for k in range(back, -1, -1):
        d = today - pd.Timedelta(days=k)
        if d.weekday() >= 5 or f"{d:%Y-%m-%d}" in have:
            continue
        if d == today and now.time() < pd.Timestamp("15:35").time():
            continue
        out.append(d)
    return out[-limit:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=None)
    a = ap.parse_args()
    now = pd.Timestamp.now(tz="Asia/Kolkata").tz_localize(None)
    folder = REPORTS / "daily"
    folder.mkdir(parents=True, exist_ok=True)
    if a.date:
        days = [pd.Timestamp(a.date)]
    else:
        days = days_to_review(now, {p.stem for p in folder.glob("*.md")})
        if not days:
            print("Nothing to review (no finished session without a review).")
            return
    for day in days:
        text = build(day, now if day == now.normalize() else day + pd.Timedelta(hours=23))
        if not text:
            continue
        (folder / f"{day:%Y-%m-%d}.md").write_text(text)
        print(text)
    latest = sorted(folder.glob("*.md"))
    if latest:
        (REPORTS / "daily_review.md").write_text(latest[-1].read_text())


if __name__ == "__main__":
    main()
