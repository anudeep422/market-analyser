# Owner's handbook — SRT market analyser

A plain-language guide to running this app without help. Nothing here needs coding.

## 1. Your daily routine (trading days)

| Time (IST) | What to do | Where |
|---|---|---|
| ~08:35–09:10 | Read the **☀️ Morning briefing**: is NIFTY a trend-friendly day (narrow CPR) or a sit-out day? Which stocks are trend-friendly? Global cues and news. | App → Morning briefing |
| 09:45 onwards | Open **🔎 Check now** (refresh every few minutes). Only rows marked **TRADE** pass every rule. **LATE** = the move already started, don't chase. **SKIP** = a rule failed. | App → Check now |
| Any time | For one stock, use the one-stock check: it lists every rule and says TRADE / WAIT / SKIP / LATE. | App → 🚦 One-stock check |
| 12:00–13:15, after 14:45 | No new entries (tested to lose). On NIFTY expiry day (Tuesday) no entries after 13:30. | — |
| 15:10 | Every intraday position closed. | Your broker |
| After 15:51 | Read the **🌇 Day review**: what the rules did today, what would have happened. | App → Day review |
| Saturday | Read the **📅 Weekly report** and the decision tracker. | App → Weekly report |

**Not trading is a strategy.** A sit-out day, no TRADE rows, or a SKIP means do nothing.

## 2. The rules in one place

- **Day type:** CPR narrower than half of the last 59 days → trend-friendly. Otherwise sit out.
- **Entry:** price breaks the 30-minute opening range, on the right side of TWAP, with a clean move (ER ≥ 0.50). Enter at the next candle's open.
- **Market agreement (stocks):** a BUY needs ≥ 65% of NIFTY 50 stocks above their TWAP at the signal candle; a SELL needs ≤ 35%.
- **No flip (stocks):** once the day's first agreeing signal is a BUY (or SELL), skip signals in the opposite direction (tested: same side PF 1.24, flips PF 0.51).
- **Stop:** 3.5 × ATR trailing stop. **Max 2 entries a day.** Flat by 15:10.
- **Size:** risk a fixed small amount per trade (the size calculator does it). Never add to a loser.

## 3. Is it working? (decision tracker)

The weekly report counts paper basket trades.
- After **35 trades**: profit factor ≥ 1.1 → keep going; below 0.9 → stop and rethink.
- **At any time**: a drawdown worse than −6% of ₹80,000 → stop.
Between 0.9 and 1.1 → keep paper trading only.

## 4. What runs by itself (GitHub Actions)

All schedules live in `.github/workflows/` — nothing depends on Claude.

| Workflow | When (IST, Mon–Fri unless stated) | What it does |
|---|---|---|
| Morning briefing (`brief.yml`) | 08:34, backup 09:08 | Writes the morning briefing |
| Day review (`review.yml`) | 15:51, backup 18:13 | Writes `reports/daily/<date>.md`; catches up on the last 4 days if runs were missed |
| Pro research and daily scan (`pro.yml`) | 16:17; Sunday 08:53 full research | Daily scan, paper journal, research refresh |
| Weekly report (`weekly.yml`) | Saturday 09:47, backup Sunday 10:59 | Weekly report + decision tracker |
| Python tests (`tests.yml`) | On every push | Runs the 200+ tests |

The public education site (TradeTested, separate repo) rebuilds itself from this repo's code every weekday morning.

## 5. When something goes wrong

| Symptom | Likely cause | Fix |
|---|---|---|
| Email "Run failed" from GitHub | Yahoo data hiccup, usually | GitHub → Actions → the red run → **Re-run jobs**. Several days in a row → needs a code fix. |
| Report missing for a day | GitHub started the schedule hours late or skipped it | Wait for the backup run, or Actions → the workflow → **Run workflow**. The day review fills missed days by itself. |
| A day shows "No NSE session" though the market was open | Yahoo's NIFTY daily history is missing that day | Already handled (filled from 5-minute data). If it reappears, re-run the workflow next day. |
| App shows an error / is asleep | Streamlit Community Cloud put it to sleep or it crashed | Open the app → **Manage app → Reboot app** (share.streamlit.io). |
| Numbers look stale | Caches (5 min intraday, 6 h daily) | Press **Refresh** on Check now, or reboot the app. |
| Workflows stopped running | GitHub disables schedules after 60 days without a commit | Actions → the workflow → **Enable workflow** (the daily report commits normally prevent this). |

## 6. Public vs private

The public app (tradetested.streamlit.app) runs in public mode: neutral wording, no buy/sell calls, and **Check now** is hidden. Keep it that way — the site is education only, and the author is not a SEBI-registered adviser.

## 7. Safety reminders

- Trade small. Brokerage and taxes are real costs; fewer trades is usually better.
- SEBI found about 9 in 10 individual F&O traders lost money (FY22–FY24).
- Set a daily loss limit and stop when it is hit.
