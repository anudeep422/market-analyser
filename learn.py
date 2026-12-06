"""Content for the 📚 Learn page: plain-language education.

Text lives here so app.py stays short. Numbers in the "What our tests found"
section are read live from the *_stats.json research files when available.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

INTRO = """
This page explains, in simple words, the terms, strategies and safety rules used across this app,
and what our own tests found. **Read it once before trading real money.**

> **Most important lesson:** no app or strategy wins every trade. You make money over time by
> taking only good trades, keeping each loss small, and letting wins be bigger than losses.
"""

TERMS = [
    # (term, simple meaning, example)
    ("Win rate", "Out of 100 trades, how many made money.", "64% = 64 wins and 36 losses."),
    ("Average win / average loss", "How much you make on a winning trade, and lose on a losing one.",
     "Win +2.5%, loss −3.4%."),
    ("Profit factor", "Total money made ÷ total money lost. Above 1 = made money.",
     "1.27 → for every ₹100 lost, ₹127 was made."),
    ("Per year (CAGR)", "How much money grows each year on average.", "20% a year: ₹1 lakh → ₹1.2 lakh in a year."),
    ("Worst fall (drawdown)", "The biggest drop from the highest point before recovering.",
     "−15%: ₹1 lakh fell to ₹85,000 at its worst."),
    ("Costs", "Brokerage + taxes (STT) + exchange charges + slippage, paid on every trade.",
     "0.3% of ₹10,000 = ₹30 per trade."),
    ("Slippage", "Getting a slightly worse price than planned because prices move fast.",
     "You wanted ₹100, got filled at ₹100.20."),
    ("Stop-loss", "A price where you exit to stop a loss from growing. Decide it BEFORE buying.",
     "Buy at ₹1,000, stop-loss ₹980 → max loss ₹20 per share."),
    ("Target", "A price where you take profit.", "Buy ₹1,000, target ₹1,040."),
    ("Risk : reward", "How much you can lose vs how much you aim to make.",
     "Risk ₹20 to make ₹40 = 1 : 2."),
    ("Position size", "How many shares to buy so a stop-loss hit loses only a small, planned amount.",
     "Capital ₹30,000, risk 1% = ₹300; risk per share ₹20 → 15 shares."),
    ("Support", "A price where buyers usually step in and the fall often stops.", "Pivot S1, swing lows."),
    ("Resistance", "A price where sellers usually appear and the rise often stops.", "Pivot R1, swing highs."),
    ("Pivot levels (R1, S1…)", "Support/resistance for today calculated from yesterday's high, low and close.",
     "Pivot ₹1,161 · R1 ₹1,170 · S1 ₹1,143."),
    ("Moving average (50-day, 200-day)", "The average price of the last 50 or 200 days. Shows the trend.",
     "Price above the 200-day = long-term uptrend."),
    ("EMA", "A moving average that reacts faster to recent prices.", "EMA 9 above EMA 20 = short-term uptrend."),
    ("RSI", "A 0–100 number: low = fell too much (oversold), high = rose too much (overbought).",
     "RSI 25 = oversold; RSI 75 = overbought."),
    ("MACD", "Shows whether a stock's push up or down is getting stronger or weaker.",
     "MACD line crossing above its signal line = the upward push is starting to grow."),
    ("ATR", "The stock's normal daily move. Keep stop-losses wider than this.", "ATR ₹35 → don't put a ₹10 stop."),
    ("Volume", "How many shares traded. Big moves on big volume are more reliable.", "3× normal volume = strong interest."),
    ("VWAP", "The day's average price weighted by volume. Above it = buyers in control today.",
     "Used only for intraday."),
    ("Opening range", "The high and low of the first 15 minutes (9:15–9:30).", "Breaking above it = possible up-move."),
    ("Gap up / gap down", "Opening well above / below yesterday's close.", "Closed ₹3,000, opened ₹3,045 = 1.5% gap up."),
    ("Uptrend / downtrend", "Prices making higher highs / lower lows over time.",
     "₹100 → ₹110 → ₹105 → ₹120: each high and low is higher = uptrend."),
    ("Market regime", "Whether NIFTY overall is rising, mixed or falling. Most stocks follow it.",
     "NIFTY above its 200-day average = bull regime; buying is safer."),
    ("Backtest", "Testing a strategy on past prices to see how it would have done.",
     "Applying today's rules to 2015–2026 prices to count wins, losses and profit."),
    ("In-sample / out-of-sample", "Rules are set on older years (practice papers), then checked on newer "
     "years they never saw (the real exam).", "Tuned on 2012–2020, judged on 2021–2026."),
    ("Survivorship bias", "Testing only on today's big companies, which ignores the ones that collapsed — "
     "makes past results look better than reality.",
     "A test from 2012 that leaves out companies which later went bankrupt."),
    ("Paper trading", "Practising with imaginary money and writing every trade down.", "Do this for 4–6 weeks first."),
    ("Delivery vs intraday", "Delivery = keep shares overnight or longer. Intraday = buy and sell the same day.",
     "Buy Monday, sell Friday = delivery. Buy 10 AM, sell 2 PM = intraday."),
    ("F&O (futures & options)", "Leveraged contracts. Most retail traders lose money here.",
     "About 9 in 10 individual F&O traders lost money in SEBI's FY26 study."),
]

STRATEGIES = {
    "📈 Momentum portfolio (monthly) — best in our tests": """
**Idea:** winners keep winning for a while. Hold the strongest stocks and swap them monthly.

**Rules:** on the last trading day of each month, hold the **15 strongest stocks** (steadiest rise over the past
12 months, skipping the latest month) that are above their 200-day average, in **equal amounts**. If NIFTY is below
its 200-day average, **hold cash**.

**Why people like it:** checked once a month, low brokerage, strong research worldwide and in India.

**Watch out:** some years are flat or negative; it can fall hard in crashes; you need patience.
Small capital may not buy one share of expensive stocks — consider a momentum index fund instead.

**In the app:** 📈 Momentum portfolio shows this month's list and share counts for your money.
""",
    "🔁 Buy the dip (mean reversion, RSI(2)) — highest win rate": """
**Idea:** a good stock in an uptrend that falls sharply for 2–3 days usually bounces.

**Rules:** stock above its 200-day average · RSI(2) below 10 (very oversold) · buy next morning ·
sell when RSI(2) rises above 70 (usually 3–6 days later).

**Why people like it:** wins often — about **64 out of 100** trades in our India test.

**Watch out:** losses are bigger than wins; in market crashes everything is oversold together and keeps
falling. As a full account it grew less than simply holding NIFTY.
""",
    "⭐ Pro swing signals (days to weeks)": """
**Idea:** buy strong stocks (beating NIFTY, rising 200-day average) when they pull back, only when the market
trend is not falling. Each setup gets a 0–100 quality score.

**Rules:** follow 📋 Today's pro list in ⭐ Pro signals; prefer **Pullback setups with score 80+**; use the
shown stop-loss and target; check with 🛡️ Risk Manager before buying.

**Watch out:** in testing it made a small profit per trade but did not beat NIFTY as a full account.
The 📒 Live journal tracks real signals — judge it after 30+ closed trades.
""",
    "⏱️ Intraday — Gap Fade (best of 5 we tested, still only break-even)": """
**Idea:** a big opening gap that starts failing in the first 15 minutes often moves back toward yesterday's close.

**Sell rules (gap up):** opens ≥1% above yesterday's close · at 9:30 price is below the open and below VWAP ·
sell · stop-loss = high of 9:15–9:30 · target = yesterday's close · exit by 3:10 PM.

**Buy rules (gap down):** the exact opposite.

**Watch out:** in our 60-day test on 109 stocks it **broke even** after costs (58% wins, ~0 profit).
Paper trade only. In the same test, four other intraday strategies lost money.
""",
    "🧭 SRT regime (NIFTY intraday filter)": """
**Idea:** only trade NIFTY intraday on days that look like trending days (narrow CPR, efficient price movement,
break of the 30-minute opening range on the right side of the average price).

**Watch out:** on its test years (2023 onwards) it was about **break-even**. Best used as a filter for days
**not** to trade intraday, and for paper trading.
""",
    "⚖️ Balanced intraday & 🧪 Strategy lab": """
Research and paper-trading tools for intraday ideas (VWAP pullbacks, liquidity-trap reversals, risk sizing and
cost checks). They never place orders. Treat any result from them as unproven until it holds up in paper trading
over several months.
""",
}

RISK_RULES = """
1. **Always use a stop-loss** — decide it before buying and place it in the broker app immediately. Never move it lower.
2. **Risk only 1% of your trading money per trade.** With ₹30,000, the most you lose on one trade is ₹300.
3. **Trade with the trend** — buy stocks above their 50- and 200-day averages, and when NIFTY is not falling.
4. **Trade less.** Only the best setups. More trades = more costs = more losses for most people.
5. **Max 2–3 trades a day; stop after 2 losses.** Pause trading if the month is down 5%.
6. **Avoid results days and big news** — prices jump past stop-losses.
7. **No borrowed money, no leverage, no F&O while learning.**
8. **Keep a journal** — every trade, why you took it, and the result. Review weekly.
9. **Paper trade 4–6 weeks first.** Use real money only if the journal shows more profit than loss after costs.
10. **Keep most savings safe** (index fund, FD) and trade only with money you can afford to lose.

The 🛡️ Risk Manager page checks rules 1–6 for every trade and blocks trades that break them.
"""

ROUTINE = """
**Every trading day**
1. **Before 9:15** — open the app and tap **Login to Paytm Money** (live prices).
2. **Morning** — check NIFTY on ⏱️ Intraday levels (type NIFTY): above VWAP = positive day.
3. **Before any trade** — 🛡️ Risk Manager → Check a trade. Only ✅ ALLOWED trades. Place the stop-loss at once.
4. **After 4:30 PM** — ⭐ Pro signals → 📋 Today's pro list for tomorrow's ideas.

**Every month (last trading day)** — 📈 Momentum portfolio: sell stocks that left the list, buy the new ones.

**Every weekend** — 🛡️ Risk Manager → 📊 Results and ⭐ Pro signals → 📒 Live journal. Are wins bigger than losses?
"""

PAGES = [
    ("Market overview", "NIFTY, Bank Nifty, Sensex, VIX; top gainers and losers; how many stocks are rising."),
    ("Stock analysis", "Full report on one stock: verdict, trend, momentum, support/resistance, fundamentals."),
    ("📈 Momentum portfolio", "This month's 15 momentum stocks and share counts for your money; test results vs NIFTY."),
    ("🛡️ Risk Manager", "Checks a trade against your rules (ALLOWED / CAUTION / BLOCKED); trade journal and results."),
    ("⭐ Pro signals", "Quality-scored swing setups; today's list; live journal of real signals."),
    ("⏱️ Intraday levels", "Live 5-minute chart with VWAP, opening range, yesterday's levels and pivots. Reading only."),
    ("🧭 SRT regime", "NIFTY intraday trend-day filter (research)."),
    ("⚖️ Balanced intraday / 🧪 Strategy lab", "Intraday research and paper-trading tools."),
    ("Buy / Sell signals", "Simple rule-based signals with their past results on each stock."),
    ("Screener", "Scan groups of stocks by RSI, signal, trend and nearness to support."),
]

SEBI = """
- SEBI found **7 out of 10** individual intraday traders in the cash market lost money (FY23).
- In futures & options, about **9 out of 10** individual traders lost money (FY26 study: 87.7%).
- Selling buy/sell tips to others needs SEBI Research Analyst registration. This app is for your own learning.
"""


def term_of_the_day(day=None) -> tuple[str, str, str, int, int]:
    """Same term all day, a new one each day, cycling through every term."""
    from datetime import date
    day = day or date.today()
    i = day.toordinal() % len(TERMS)
    term, meaning, example = TERMS[i]
    return term, meaning, example, i + 1, len(TERMS)


def _load(name: str) -> dict | None:
    try:
        return json.loads((ROOT / name).read_text())
    except Exception:
        return None


def results_rows() -> list[dict]:
    """One row per strategy from the latest research files (unseen-period numbers)."""
    rows = []
    m = _load("momentum_stats.json")
    if m and m.get("out_of_sample"):
        o, n = m["out_of_sample"], m["out_of_sample"].get("nifty", {})
        rows.append({"Strategy": "📈 Momentum (monthly)", "Test period": f"{o['start'][:4]}–{o['end'][:4]}",
                     "Win rate": "—", "Per year": f"{o['cagr_pct']:.1f}%",
                     "NIFTY per year": f"{n.get('cagr_pct', float('nan')):.1f}%",
                     "Worst fall": f"{o['max_drawdown_pct']:.1f}%", "Verdict": "✅ Beat NIFTY"})
    r = _load("meanrev_stats.json")
    if r and r.get("out_of_sample", {}).get("n"):
        o, a = r["out_of_sample"], r.get("account_oos", {})
        rows.append({"Strategy": "🔁 Buy the dip (RSI2)", "Test period": "2021–2026",
                     "Win rate": f"{o['win_rate']:.0f}%",
                     "Per year": f"{a.get('cagr_pct', float('nan')):.1f}%" if a else "—",
                     "NIFTY per year": f"{r.get('nifty_cagr_oos_pct', float('nan')):.1f}%",
                     "Worst fall": f"{a.get('max_drawdown_pct', float('nan')):.1f}%" if a else "—",
                     "Verdict": "⚠️ Wins often, grows slowly"})
    p = _load("pro_stats.json")
    if p and p.get("out_of_sample", {}).get("at_threshold", {}).get("n"):
        o = p["out_of_sample"]["at_threshold"]
        port = p.get("portfolio_oos") or {}
        rows.append({"Strategy": "⭐ Pro swing", "Test period": "2021–2026",
                     "Win rate": f"{o['win_rate']:.0f}%",
                     "Per year": f"{port['cagr_pct']:.1f}%" if port.get("cagr_pct") is not None else "—",
                     "NIFTY per year": f"{p.get('nifty_cagr_oos_pct', float('nan')):.1f}%",
                     "Worst fall": f"{port['max_drawdown_pct']:.1f}%" if port.get("max_drawdown_pct") is not None else "—",
                     "Verdict": "⚠️ Small profit, below NIFTY"})
    lab = _load("intralab_stats.json")
    if lab and lab.get("best_per_strategy"):
        best = max(lab["best_per_strategy"].values(),
                   key=lambda v: v["second_half"].get("avg_net_pct", -9) if v["second_half"].get("n") else -9)
        s = best["second_half"]
        rows.append({"Strategy": f"⏱️ Intraday (best: {best['label'].split(' · ')[0]})",
                     "Test period": f"last ~30 of {lab['days']} days",
                     "Win rate": f"{s.get('win_rate', 0):.0f}%", "Per year": "—", "NIFTY per year": "—",
                     "Worst fall": "—",
                     "Verdict": f"❌ {s.get('avg_net_pct', 0):+.3f}% per trade after costs"})
    srt = _load("srt_stats.json")
    if srt and srt.get("periods", {}).get("test", {}).get("SRT"):
        s = srt["periods"]["test"]["SRT"]
        rows.append({"Strategy": "🧭 SRT (NIFTY intraday)", "Test period": f"{srt['split'][:4]}–{srt['data_to'][:4]}",
                     "Win rate": f"{s['win_rate']:.0f}%", "Per year": "—", "NIFTY per year": "—",
                     "Worst fall": f"{s['max_dd_pct']:.1f}%",
                     "Verdict": f"❌ Break-even (PF {s['profit_factor']:.2f})"})
    return rows
