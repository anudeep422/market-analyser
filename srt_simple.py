"""One plain-language box for the SRT page: what to do right now (WAIT / BUY / SELL / no trade) in simple words."""

from __future__ import annotations

import pandas as pd

import srt as SRT


def _t(ts) -> str:
    return pd.Timestamp(ts).strftime("%H:%M")


def _past_trades(dt: pd.DataFrame) -> list[str]:
    out = []
    for _, r in dt[~dt.open].iterrows():
        side = "BUY" if r.side == 1 else "SELL"
        out.append(f"{side} at ₹{r.entry:,.2f} ({_t(r.entry_time)}) → closed at ₹{r.exit:,.2f} ({_t(r.exit_time)}): "
                   f"{r.pct:+.2f}% after costs")
    return out


def simple_view(stt: dict, n_bars: int, dt: pd.DataFrame, p: SRT.Params = SRT.Params(),
                is_latest: bool = True, public: bool = False) -> dict:
    """stt: SRT.day_status() for the day; n_bars: 5-min candles of that day so far; dt: that day's trades.
    Returns {"kind": success|error|warning|info, "title": str, "lines": [str]}.
    public=True words it as neutral rule readings (education, not instructions)."""
    v = _view(stt, n_bars, dt, p, is_latest)
    return _neutral(v) if public else v


PUBLIC_WORDS = [  # (private wording, public wording) — applied in order
    ("BUY trade is ON", "Bullish setup active"), ("SELL trade is ON", "Bearish setup active"),
    ("Entered at", "Rule entry"), ("Enter at the next candle's open", "Rule entry is the next candle's open"),
    ("Stop-loss now:", "Rule's trailing stop now:"), ("Exit if price", "The rule exits if price"),
    ("BUY if a 5-minute candle", "Bullish setup if a 5-minute candle"),
    ("SELL if a 5-minute candle", "Bearish setup if a 5-minute candle"),
    ("Today's trades so far:", "Rule trades so far today:"), ("NO TRADE TODAY", "NO SETUP TODAY"),
    ("That day: NO TRADE", "That day: NO SETUP"), ("no signal, no trade", "no setup"),
    ("Don't trade the first 30 minutes.", "The rule ignores the first 30 minutes."),
    ("DONE FOR TODAY — 2 trades already taken", "RULE DONE FOR TODAY — 2 setups already"),
    ("NO NEW TRADES", "NO NEW SETUPS"), ("WAIT —", "NOT YET —"),
    ("BUY at", "Bullish setup at"), ("SELL at", "Bearish setup at"),
]


def _neutral(v: dict) -> dict:
    def w(text: str) -> str:
        for a, b in PUBLIC_WORDS:
            text = text.replace(a, b)
        return text
    lines = [w(x) for x in v["lines"] if not x.startswith(("Move your stop-loss order", "⚠️ Late?", "ℹ️ Late?"))]
    return {"kind": v["kind"], "title": w(v["title"]), "lines": lines}


LATE_TOL_PCT = 0.25   # a late entry is acceptable only within this distance of the signal's entry price


def late_note(stt: dict, dt: pd.DataFrame, p: SRT.Params = SRT.Params(), tol_pct: float = LATE_TOL_PCT) -> dict | None:
    """Warning for someone who sees an open SRT trade after its entry candle has passed.

    level "ok": still near the signal price and entries allowed now — a late entry with the same stop is acceptable.
    level "block": now inside a no-entry window (lunch, after 14:45, expiry cut) — don't enter.
    level "chase": price already moved more than tol_pct in the trade's favour — don't chase.
    None when there is no open trade or the entry candle is the latest candle (not late)."""
    if not stt or stt.get("position") not in ("LONG", "SHORT") or dt is None or not len(dt):
        return None
    op = dt[dt.open]
    if not len(op):
        return None
    r = op.iloc[-1]
    now = pd.Timestamp(stt["time"])
    if now <= pd.Timestamp(r.entry_time):
        return None
    side = 1 if stt["position"] == "LONG" else -1
    entry, close = float(r.entry), float(stt["close"])
    move = (close - entry) * side
    pct = move / entry * 100 if entry else 0.0
    t = now.time()
    blocked = p.lunch[0] <= t < p.lunch[1] or t >= p.last_entry or (bool(stt.get("expiry")) and t >= p.expiry_cut)
    head = (f"Signal entry was {_t(r.entry_time)} at ₹{entry:,.2f}; price now ₹{close:,.2f} "
            f"({abs(move):,.2f} pts {'in the trade’s favour' if move >= 0 else 'against it'}).")
    if blocked:
        level, advice = "block", ("It's now a no-entry time. If you're not in already, don't enter — "
                                  "follow it as a paper trade.")
    elif pct > tol_pct:
        level, advice = "chase", (f"The move has already gone ({pct:.2f}% > {tol_pct}%). If you're not in, "
                                  "don't chase — skip it.")
    else:
        level, advice = "ok", (f"Still within {tol_pct}% of the signal price: a late entry is acceptable only with "
                               f"the same stop ₹{stt['stop']:,.2f}.")
    return {"level": level, "text": f"Late? {head} {advice}", "entry": entry, "entry_time": _t(r.entry_time),
            "move": round(move, 2), "move_pct": round(pct, 3)}


def _view(stt: dict, n_bars: int, dt: pd.DataFrame, p: SRT.Params, is_latest: bool) -> dict:
    done = _past_trades(dt) if len(dt) else []
    done_lines = (["Today's trades so far:"] + [f"• {x}" for x in done]) if done else []

    if not is_latest:
        if not stt["narrow"]:
            return {"kind": "info", "title": "That day: NO TRADE (sit-out day)", "lines": []}
        return {"kind": "info", "title": f"That day: {len(done)} trade(s)" if done else "That day: no signal, no trade",
                "lines": [f"• {x}" for x in done]}

    t = pd.Timestamp(stt["time"]).time()
    pos = stt["position"]
    if pos in ("LONG", "SHORT"):
        side = "BUY" if pos == "LONG" else "SELL"
        exit_word = "falls to" if pos == "LONG" else "rises to"
        op = dt[dt.open] if len(dt) else dt
        if len(op):
            r = op.iloc[-1]
            lines = [f"Entered at ₹{r.entry:,.2f} ({_t(r.entry_time)}). Price now ₹{stt['close']:,.2f}."]
            ln = late_note(stt, dt, p)
            if ln:
                lines.append(("⚠️ " if ln["level"] != "ok" else "ℹ️ ") + ln["text"])
        else:
            lines = [f"Signal on the candle that just closed. Enter at the next candle's open (about ₹{stt['close']:,.2f})."]
        lines += [f"Stop-loss now: ₹{stt['stop']:,.2f}. Exit if price {exit_word} it, or at 15:10 at the latest.",
                  "Move your stop-loss order whenever this number changes (only in your favour)."]
        return {"kind": "success" if pos == "LONG" else "error", "title": f"{side} trade is ON", "lines": lines + done_lines}

    if not stt["narrow"]:
        return {"kind": "info", "title": "NO TRADE TODAY — sit-out day",
                "lines": ["The day type is not good for trend trades. Nothing to do. Check again tomorrow."]}
    if n_bars < p.or_bars:
        return {"kind": "warning", "title": "WAIT — opening range forming until 09:45",
                "lines": ["Don't trade the first 30 minutes. Note the high and the low."]}
    if stt["signals_today"] >= p.max_trades:
        return {"kind": "info", "title": "DONE FOR TODAY — 2 trades already taken", "lines": done_lines}
    if t >= p.last_entry:
        return {"kind": "info", "title": "NO NEW TRADES — after 14:45", "lines": done_lines or ["No signal came today. That's fine."]}
    if stt["expiry"] and t >= p.expiry_cut:
        return {"kind": "info", "title": "NO NEW TRADES — expiry day after 13:30", "lines": done_lines}
    buy_at, sell_at = max(stt["or_h"], stt["twap"]), min(stt["or_l"], stt["twap"])
    lines = [f"BUY if a 5-minute candle closes above ₹{buy_at:,.2f}.",
             f"SELL if a 5-minute candle closes below ₹{sell_at:,.2f}.",
             f"Price now ₹{stt['close']:,.2f}."]
    if not stt["trending"]:
        lines.append("Price is choppy right now — the signal also needs a clean move, so it may take a while.")
    if p.lunch[0] <= t < p.lunch[1]:
        return {"kind": "warning", "title": "WAIT — lunch break, no new entries until 13:15", "lines": lines + done_lines}
    return {"kind": "warning", "title": "WAIT — no signal yet", "lines": lines + done_lines}


def position_size(entry: float, stop: float, risk: float = 800, capital: float = 80_000) -> dict | None:
    """Shares so that hitting the stop loses about `risk` rupees, never more than `capital` in the trade."""
    gap = abs(entry - stop)
    if not entry or entry <= 0 or not gap or pd.isna(gap):
        return None
    by_risk, by_cash = int(risk // gap), int(capital // entry)
    n = max(0, min(by_risk, by_cash))
    return {"shares": n, "loss_at_stop": round(n * gap, 2), "value": round(n * entry, 2),
            "per_share_risk": round(gap, 2), "capped_by_cash": by_cash < by_risk}


def size_lines(stt: dict, p: SRT.Params = SRT.Params(), risk: float = 800, capital: float = 80_000) -> list[str]:
    """Plain-language share counts for the current state (open trade, or the BUY/SELL trigger levels)."""
    def line(label, entry, stop):
        z = position_size(entry, stop, risk, capital)
        if not z or not z["shares"]:
            return f"{label}: stop too wide for a ₹{risk:,.0f} risk — skip this one."
        cap = " (limited by your capital)" if z["capped_by_cash"] else ""
        return (f"{label}: **{z['shares']} shares** (≈ ₹{z['value']:,.0f}){cap}. "
                f"If the stop is hit you lose about ₹{z['loss_at_stop']:,.0f} + charges.")
    if not stt:
        return []
    pos, close, atr = stt.get("position"), stt.get("close"), stt.get("atr")
    if pos in ("LONG", "SHORT") and stt.get("stop"):
        return ["📏 " + line("Entering now", close, stt["stop"])]
    if not stt.get("narrow") or atr is None or pd.isna(atr):
        return []
    buy_at, sell_at = max(stt["or_h"], stt["twap"]), min(stt["or_l"], stt["twap"])
    return ["📏 " + line(f"If BUY triggers near ₹{buy_at:,.2f} (stop ≈ ₹{buy_at - p.k * atr:,.2f})", buy_at, buy_at - p.k * atr),
            "📏 " + line(f"If SELL triggers near ₹{sell_at:,.2f} (stop ≈ ₹{sell_at + p.k * atr:,.2f})", sell_at, sell_at + p.k * atr)]
