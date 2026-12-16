"""One-stock check: every rule that passed testing, one answer each for intraday and swing.

Only checks with test evidence decide the verdict; news and levels are shown for understanding only.
Evidence (60-day stock test 2026-09-11..12-10 unless noted):
  * sit-out (wide CPR) days: PF 0.75                       -> no intraday trade
  * SRT signals with market agreement PF 1.09, without 0.75 -> skip signals the market disagrees with
  * one loss and done (first loss ends the day): PF 1.17
  * swing breakout rule, 10 years: PF 1.9 (2024-26: 1.07)
"""

from __future__ import annotations

import numpy as np
import pandas as pd

import market_breadth as MBR
import srt as SRT
import srt_simple as SS

PUBLIC_VERDICT = {"TRADE BUY": "BULLISH SETUP", "TRADE SELL": "BEARISH SETUP", "NO TRADE": "NO SETUP",
                  "WAIT": "NOT YET", "SKIP": "SETUP, MARKET DISAGREES", "BUY": "BREAKOUT SETUP",
                  "HOLD": "TREND STILL UP", "NO": "NO SETUP", "EXIT": "TREND BROKEN",
                  "LATE": "SETUP ALREADY STARTED"}


def _c(name: str, ok: bool | None, detail: str, evidence: str = "") -> dict:
    return {"name": name, "ok": ok, "detail": detail, "evidence": evidence}


def intraday(stt: dict, n_bars: int, day_trades: pd.DataFrame, share: float | None,
             p: SRT.Params = SRT.Params(), is_today: bool = True, share_signal: float | None = None,
             day_dir: int | None = None) -> dict:
    """Verdict TRADE BUY / TRADE SELL / SKIP / LATE / WAIT / NO TRADE with the checks behind it.
    share: market breadth now; share_signal: breadth on the open trade's signal candle (what the tests used —
    when given, it decides market agreement for that trade); day_dir: side (+1/-1) of the day's first clean signal
    across NIFTY 50 stocks (see live_scan.py) — signals against it ("flips") lost in testing (PF 0.51 vs 1.24)."""
    checks = []
    if not stt:
        return {"verdict": "NO TRADE", "why": "No data for today.", "checks": checks}
    if not is_today:
        return {"verdict": "NO TRADE", "why": "Market closed today — this shows the last session.", "checks": checks}
    t = pd.Timestamp(stt["time"]).time()
    narrow = bool(stt["narrow"])
    checks.append(_c("Trend-friendly day", narrow, f"CPR width rank {stt['cpr_pct']:.0f}% (needs ≤ 50%)",
                     "sit-out days lost: PF 0.75"))
    closed = day_trades[~day_trades.open] if len(day_trades) else day_trades
    lost = bool(len(closed) and (closed.pct <= 0).any())
    checks.append(_c("One loss and done", not lost,
                     "a trade already lost today" if lost else "no losing trade today", "PF 1.17 with this rule"))
    pos = stt["position"]
    side = {"LONG": 1, "SHORT": -1}.get(pos, 0)
    buy_at, sell_at = max(stt["or_h"], stt["twap"]), min(stt["or_l"], stt["twap"])
    lean = 1 if share is not None and share >= MBR.THRESHOLD else -1 if share is not None and share <= 1 - MBR.THRESHOLD else 0
    mk = "not available" if share is None else f"{share * 100:.0f}% of NIFTY 50 stocks above their TWAP"

    if not narrow:
        return {"verdict": "NO TRADE", "why": "Sit-out day for this stock (wide CPR). Nothing to do today.",
                "checks": checks}
    if lost:
        return {"verdict": "NO TRADE", "why": "One loss and done — a trade already lost today.", "checks": checks}
    if n_bars < p.or_bars:
        return {"verdict": "WAIT", "why": "Opening range forms until 09:45. Don't trade the first 30 minutes.",
                "checks": checks, "levels": None}
    if side:
        if share_signal is not None:
            v = MBR.verdict(side, share_signal)
            mk = (f"{share_signal * 100:.0f}% at the signal candle"
                  + (f" (now {share * 100:.0f}%)" if share is not None else ""))
        else:
            v = MBR.verdict(side, share)
        checks.append(_c("SRT signal", True, f"{pos} — stop now ₹{stt['stop']:,.2f}", "core rule"))
        checks.append(_c("Market agreement", v == "agree", f"{mk} → {v}", "with: PF 1.09 · without: PF 0.75"))
        if v == "agree" and day_dir in (1, -1):
            same = side == day_dir
            checks.append(_c("Same direction as today's first signal", same,
                             f"today's first clean signal was a {'BUY' if day_dir == 1 else 'SELL'}",
                             "same: PF 1.24 · flip: PF 0.51"))
            if not same:
                return {"verdict": "SKIP", "why": f"SRT {('BUY' if side == 1 else 'SELL')} signal, but today's first clean "
                        f"signal was a {'BUY' if day_dir == 1 else 'SELL'}. Signals that flip the day's direction lost "
                        "in testing.", "checks": checks}
        if v == "agree":
            late = SS.late_note(stt, day_trades, p)
            checks.append(_c("On time", late is None or late["level"] == "ok",
                             "entry candle is the latest candle" if late is None else
                             f"signal was {late['entry_time']} at ₹{late['entry']:,.2f}; now "
                             f"{late['move_pct']:+.2f}% from it", "late entries in no-entry times or after the move = chasing"))
            started = (f"The setup started at {late['entry_time']} (rule entry ₹{late['entry']:,.2f}); "
                       "its entry candle has passed.") if late else ""
            if late and late["level"] != "ok":
                return {"verdict": "LATE", "why": late["text"], "why_public": started, "checks": checks, "late": late}
            return {"verdict": "TRADE BUY" if side == 1 else "TRADE SELL", "late": late,
                    "why": f"SRT {('BUY' if side == 1 else 'SELL')} signal and the market agrees. "
                           f"Stop ₹{stt['stop']:,.2f}; exit by 15:10." + (f" {late['text']}" if late else ""),
                    "why_public": f"SRT {('bullish' if side == 1 else 'bearish')} setup and the market agrees. "
                                  f"Rule stop ₹{stt['stop']:,.2f}; the rule exits by 15:10. {started}".strip(),
                    "checks": checks,
                    "entry": stt["close"], "stop": stt["stop"]}
        return {"verdict": "SKIP", "why": f"SRT gave a {('BUY' if side == 1 else 'SELL')} signal, but the market is "
                f"{v}. Signals like this lost in testing.", "checks": checks}
    checks.append(_c("SRT signal", None, f"none yet · BUY above ₹{buy_at:,.2f} · SELL below ₹{sell_at:,.2f}",
                     "core rule"))
    if stt["signals_today"] >= p.max_trades:
        return {"verdict": "NO TRADE", "why": "Two signals already today — done for the day.", "checks": checks}
    if t >= p.last_entry or (stt["expiry"] and t >= p.expiry_cut):
        return {"verdict": "NO TRADE", "why": "Too late for new trades today.", "checks": checks}
    checks.append(_c("Market agreement", None, f"{mk} → " + ("favours BUYs" if lean == 1 else "favours SELLs"
                     if lean == -1 else "mixed: a signal now would be skipped"), "with: PF 1.09 · without: PF 0.75"))
    lunch = p.lunch[0] <= t < p.lunch[1]
    if day_dir in (1, -1):
        lean = day_dir if lean in (0, day_dir) else 0
    return {"verdict": "WAIT", "why": ("Lunch break — no new entries until 13:15. " if lunch else "No signal yet. ")
            + f"BUY if a 5-minute candle closes above ₹{buy_at:,.2f}; SELL if below ₹{sell_at:,.2f}"
            + (" — only BUYs would count right now." if lean == 1 else " — only SELLs would count right now."
               if lean == -1 else " — and the market must pick a side first."),
            "checks": checks, "buy_at": buy_at, "sell_at": sell_at}


def swing(daily: pd.DataFrame, high_days: int = 20, trend_days: int = 100, k: float = 3.0) -> dict:
    """Swing trend rule on daily candles (last row = latest finished day): BUY / HOLD / EXIT / NO."""
    from scripts import swing_journal as SJ
    d = daily[["Open", "High", "Low", "Close"]].dropna()
    if len(d) < trend_days + 20:
        return {"verdict": "NO", "why": "Not enough daily history (needs about 6 months).", "checks": []}
    C = d.Close
    hh = float(C.shift(1).rolling(high_days).max().iloc[-1])
    sma = float(C.rolling(trend_days).mean().iloc[-1])
    last = float(C.iloc[-1])
    checks = [_c("Above 100-day average", last > sma, f"close ₹{last:,.2f} vs average ₹{sma:,.2f}", "swing rule"),
              _c("New 20-day high", last > hh, f"close ₹{last:,.2f} vs previous 20-day high ₹{hh:,.2f}", "swing rule")]
    trades = SJ.rule_trades(d, "X")
    op = trades[-1] if trades and trades[-1]["exit_date"] is None else None
    if op is not None:
        fresh = (d.index[-1] - pd.Timestamp(op["entry_date"])).days <= 5
        checks.append(_c("Trend still up", True, f"in the rule since {op['entry_date']:%d %b} at ₹{op['entry']:,.2f}; "
                         f"stop now ₹{op['stop_now']:,.2f}", "10-year PF 1.9 · 2024–26 PF 1.07"))
        return {"verdict": "BUY" if fresh else "HOLD",
                "why": (f"Fresh breakout (started {op['entry_date']:%d %b}). " if fresh else
                        f"The trend that started {op['entry_date']:%d %b} is still on — hold if you own it; "
                        "a late buy has a weaker edge. ") + f"Sell if a close falls below ₹{op['stop_now']:,.2f}.",
                "checks": checks, "stop": op["stop_now"], "entry": last}
    if last > hh and last > sma:
        pc = C.shift(1)
        tr = pd.concat([d.High - d.Low, (d.High - pc).abs(), (d.Low - pc).abs()], axis=1).max(axis=1)
        stop = max(last - k * float(tr.rolling(14).mean().iloc[-1]), sma)
        return {"verdict": "BUY", "why": f"New 20-day high above the 100-day average — buy at the next open. "
                f"First stop ≈ ₹{stop:,.2f}.", "checks": checks, "entry": last, "stop": stop}
    if trades and trades[-1]["exit_date"] is not None and (d.index[-1] - pd.Timestamp(trades[-1]["exit_date"])).days <= 3:
        return {"verdict": "EXIT", "why": "The swing trend just ended (stop hit). Sell if you still hold it.",
                "checks": checks}
    if last <= sma:
        return {"verdict": "NO", "why": f"Downtrend: below the 100-day average (₹{sma:,.2f}). No swing buy.",
                "checks": checks}
    return {"verdict": "NO", "why": f"Uptrend, but no breakout yet. A close above ₹{hh:,.2f} would be a buy signal.",
            "checks": checks}


def levels(daily: pd.DataFrame, price: float) -> dict:
    """Pivot supports/resistances for today plus recent swing levels, split around the current price."""
    d = daily[["High", "Low", "Close"]].dropna()
    h, l, c = (float(d[k].iloc[-1]) for k in ("High", "Low", "Close"))
    pv = (h + l + c) / 3
    lv = {"R2": pv + (h - l), "R1": 2 * pv - l, "Pivot": pv, "S1": 2 * pv - h, "S2": pv - (h - l),
          "Yesterday high": h, "Yesterday low": l,
          "20-day high": float(d.High.tail(20).max()), "20-day low": float(d.Low.tail(20).min()),
          "6-month low": float(d.Low.tail(126).min()), "6-month high": float(d.High.tail(126).max())}
    merged: dict[float, list[str]] = {}
    for k, v in lv.items():                      # same price from several sources -> one level
        merged.setdefault(round(v, 1), []).append(k)
    lv = {" / ".join(ks): v for v, ks in merged.items()}
    above = sorted(((v, k) for k, v in lv.items() if v > price))[:3]
    below = sorted(((v, k) for k, v in lv.items() if v <= price), reverse=True)[:3]
    return {"resistance": [(k, round(v, 2)) for v, k in above], "support": [(k, round(v, 2)) for v, k in below]}


def news_url(symbol: str) -> str:
    import urllib.parse
    q = urllib.parse.quote(f'"{symbol}" share OR stock when:7d')
    return f"https://news.google.com/rss/search?q={q}&hl=en-IN&gl=IN&ceid=IN:en"


def fetch_news(symbol: str, limit: int = 6) -> list[dict]:
    import urllib.request
    import morning_brief as MB
    req = urllib.request.Request(news_url(symbol), headers={"User-Agent": "Mozilla/5.0 (market-check)"})
    with urllib.request.urlopen(req, timeout=12) as r:
        return MB.parse_feed(r.read().decode("utf-8", "replace"), limit)
