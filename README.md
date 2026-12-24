# 📈 Indian Market Analyser

> New here? Read **[HANDBOOK.md](HANDBOOK.md)** — daily routine, what runs automatically, and what to do when something breaks.

A free dashboard for analysing NSE/BSE stocks, built with Python + Streamlit.

## Features

| Page | What it does |
|---|---|
| **Buy / Sell signals** | BUY / SELL / NO TRADE call with entry, stop-loss, targets and risk:reward · buy zone & sell zone · position-size calculator · chart markers · 5-year backtest of every strategy on that stock · scanner for fresh signals |
| **📈 Momentum portfolio** | Monthly strategy: hold the 15 strongest stocks (risk-adjusted 12-month momentum, above 200-DMA), cash when NIFTY is below its 200-DMA. Tested 2021–2026 on unseen data: ~20% a year vs NIFTY ~11% (before survivorship-bias haircut). Shows this month's list with share counts for your capital |
| **🛡️ Risk Manager** | Checks every trade against your rules before you take it — stop-loss, max 1% loss with exact share count, reward:risk, trend, NIFTY, setup score, results date, daily trade/loss limits, monthly loss pause, open positions — and gives ALLOWED / CAUTION / BLOCKED. Trade journal (paper/real) with weekly and monthly results, saved to the repo's `data` branch |
| **⭐ Pro signals** | Long-only, quality-filtered setups (market trend + relative strength + trend + volume + room), 0–100 score with breakdown, confidence from a ~10-year test on ~110 stocks with costs, today's pro list, research report |
| **⏱️ Intraday levels** | Live 5-minute chart (refreshes every minute) with VWAP, EMA 9/20, opening range, previous-day high/low/close, pivots, RSI and volume; plain-language picture of the day; levels table. Analysis only — the intraday breakout signals lost money in a 60-day test (reports/intraday_research.md) |
| **🧭 SRT regime** | Session Regime Trend for NIFTY 50: trades only on narrow-CPR (trend) days when the efficiency ratio says price is trending and it breaks the 30-min opening range on the right side of TWAP; skips lunch and expiry-afternoon noise. Today's day type, live signal and trailing stop on a 5-min chart · recent trades · 9-year backtest vs Heikin Ashi (far smaller losses; roughly breakeven on 2023–2026 unseen data, so not proven profitable — reports/srt_research.md). History from github.com/technovusin/nifty50-historical-data, today from Paytm/Yahoo |
| **Market overview (home page)** | NIFTY 50, Bank Nifty, Sensex, Nifty IT, India VIX · NIFTY trend chart · advancing/declining breadth · share above 200-DMA · top gainers/losers · sector watchlist strength · selectable/custom stock watchlist with CSV export |
| **Stock analysis** (opens first) | Type any NSE/BSE stock — in the sidebar search or on the page |
| ↳ Full analysis | Written report: verdict, performance (1W–1Y), trend, momentum, levels, fundamentals, overall view, what to watch · downloadable |
| ↳ Support & resistance | Pivot levels (classic / Fibonacci / Camarilla) for the next session + swing-based zones |
| ↳ Chart | Candlesticks with SMA 20/50/200, Bollinger bands, pivot lines, volume, RSI, MACD |
| ↳ Technical signal | Score from −100 (Strong Sell) to +100 (Strong Buy) with the reasons behind it |
| ↳ Fundamentals | Market cap, P/E, P/B, EPS, ROE, debt/equity, dividend yield, margins, growth |
| **Screener** | Scan NIFTY 50, IT, Banks, Pharma, Auto, FMCG or your own list · filter by RSI, signal, trend, support distance, minimum daily volume ratio, liquidity and explainable 0–100 quality checklist · CSV download |

**Demo data** switch in the sidebar runs the whole app on generated prices when there's no internet.

## Run on your computer

```bash
git clone https://github.com/anudeep422/market-analyser.git
cd market-analyser
pip install -r requirements.txt
streamlit run app.py
```

It opens at http://localhost:8501.

## Put it online for free (Streamlit Community Cloud)

1. Go to https://share.streamlit.io and sign in with GitHub.
2. Click **Create app** → choose this repo, branch `main`, file `app.py`.
3. Click **Deploy**. In a minute or two you get a link like `https://<name>.streamlit.app`.

Every push to `main` updates the live app automatically.

## Live prices with Paytm Money (optional, free)

Paytm Money's beta historical API can supply NSE 1-minute candles, which the Intraday page aggregates into 5-minute bars. If that endpoint is unavailable or the symbol is unsupported, the page falls back to Yahoo Finance. Other dashboard pages continue to use Yahoo history with Paytm live quote overlays.

1. Create an app at developer.paytmmoney.com (Redirect URL = this app's `.streamlit.app` link).
2. In Streamlit → your app → ⋮ → Settings → **Secrets**, add:
   ```toml
   [paytm]
   api_key = "YOUR_API_KEY"
   api_secret = "YOUR_API_SECRET"
   ```
3. Each trading day, press **Login to Paytm Money** in the sidebar. The sidebar shows 🟢 when connected. The Intraday levels page prefers Paytm's historical 1-minute API (aggregated into 5-minute candles); it labels Yahoo as the fallback source. Paytm documents this historical endpoint as **Beta**, so confirm that your API app has access and validate returned candles against the broker chart.

Keep the Streamlit app private — anyone who can open it would use your Paytm login for prices.

## Saving your trade journal (Risk Manager)

1. GitHub → Settings → Developer settings → Personal access tokens → **Fine-grained tokens** → Generate new token.
2. Repository access: **Only select repositories** → `market-analyser`. Permissions → Repository → **Contents: Read and write**. Generate and copy it.
3. Streamlit → your app → ⋮ → Settings → **Secrets**, add below the Paytm section:
   ```toml
   [github]
   token = "github_pat_..."
   ```
Trades and rules are saved on a separate `data` branch, so saving never restarts the app.

## Publishing MPR-X research signals to TradeTested

This is an explicit, user-triggered research publication flow. It does not place orders or publish automatically.

1. In the Streamlit app connected to the `mpr-x-entry-exit-engine` branch, open **Balanced Intraday** and select a symbol/session with completed candles.
2. Review the generated MPR-X JSON/CSV download. Only completed Balanced Intraday BUY hits with a valid ATR are eligible; the feed is marked `research_only`.
3. In Streamlit Community Cloud → app → **Settings → Secrets**, add or reuse the existing GitHub storage secret:
   ```toml
   [github]
   token = "github_pat_..."
   repo = "anudeep422/market-analyser"
   branch = "data"
   ```
   The fine-grained token needs **Contents: Read and write** on `market-analyser`. Never commit the token to this repository or share it in chat.
4. Return to Balanced Intraday and press **Publish these signals to TradeTested feed**. The app creates the `data` branch from `main` if it does not exist, then writes `mprx/signals.json`. Because this repository is public, the published feed and its history are public. Do not publish private account or personal information.
5. The TradeTested feature branch reads that file during its site build. Until the integration is merged into production, trigger the workflow manually from TradeTested → **Actions → Build TradeTested site → Run workflow**, selecting `mprx-signal-integration`. The page will display records only when a real feed exists.
6. Verify the page's timestamp and symbol. A missing feed means nothing has been published; stale records are labelled. No sample signals should be added to test the display.

**Important:** the current export source is labelled `BALANCED BUY SIGNAL`, not the separate decision bridge's `BUY OK` verdict. Treat these as research observations only. Validate the strategy out of sample and in paper trading; this feed is not a recommendation or execution service.

## Symbols

Use NSE codes: `INFY`, `RELIANCE`, `HDFCBANK`, `M&M`, `BAJAJ-AUTO`.
The app adds `.NS` (NSE) or `.BO` (BSE) for Yahoo Finance.
Stock lists for the screener are in `data.py` (`UNIVERSES`) — edit them when index constituents change.

## Project layout

```
app.py          Streamlit pages and charts
analysis.py     Pivots, swing levels, SMA/EMA, RSI, MACD, Bollinger, ATR, signal score
data.py         Yahoo Finance data, stock lists, fundamentals
paytm.py        Paytm Money login + live quotes (overrides today's bar)
pro.py          Pro engine: filters, score, cost-aware backtest
scripts/        pro_research.py — research (10y, ~110 stocks) and daily scan, run by GitHub Actions
signals.py      Strategy plugins (pullback, breakout, MACD, MA cross, Bollinger), trade plans, backtester
tests/          Unit tests for analysis, intraday and scanner modules  (python -m pytest)
```

## Adding your own strategy

In `signals.py`, write a function that returns +1 (buy), -1 (sell) or 0 per day and decorate it:

```python
@strategy("rsi30", "RSI 30 bounce", "Buy when RSI crosses up through 30.")
def rsi30(d):
    return _combine(_cross_up(d["RSI"], 30), _cross_down(d["RSI"], 70))
```

It appears automatically in the signal page, scanner and backtest.

## Ideas for next versions

- Option chain + PCR and max pain (NSE)
- Price alerts on Telegram/WhatsApp
- Backtesting a strategy on past data
- Portfolio tracker with P&L
- Telugu language mode

## Disclaimer

For learning and research only. Not investment advice. Yahoo Finance data can be delayed
or incomplete — verify prices before trading. Intraday relative volume is now compared
against the same 5-minute slot from prior sessions. The legacy ORB backtest enforces
one trade per stock per day. Broker-grade intraday candles require a configured broker
feed; the existing optional Paytm Money integration currently supplies live quotes,
not a complete broker 5-minute candle stream.


## Scanner quality and data checks

The Screener adds a transparent 0–100 rule checklist using daily trend alignment,
EMA 9/20, RSI momentum, daily volume versus its 20-day average, and ATR as a
percentage of price. The score is a ranking aid, **not a probability or a
guarantee**. Daily volume ratio is distinct from intraday same-time-slot RVOL.

The Intraday levels page checks incoming OHLCV candle structure for missing
values, duplicate timestamps, impossible high/low relationships and negative
volume. Invalid data is stopped with a visible warning rather than silently
analysed. These checks do not prove that a provider's prices are correct or
real-time; compare broker candles before acting.


## Balanced intraday research engine

The `balanced_intraday.py` module adds a rules-based 5-minute VWAP-pullback
strategy for NSE cash intraday research. It requires aligned NIFTY VWAP direction,
EMA 9/20 trend separation, a rising/falling VWAP, RSI confirmation, same-time-slot
relative volume (minimum 1.2x), a VWAP retest/rejection candle, and a limit on
chasing extended prices. It allows at most one signal per symbol per session,
enters on the next candle open, skips setups with stop distance above 1%,
uses a 1.5R target by default, and deducts configurable round-trip costs.

Validation helpers report win rate, profit factor, net expectancy, average win/loss,
maximum drawdown, and chronological rolling out-of-sample windows. Stop is assumed
hit first when stop and target are both touched in the same candle. Results remain
research-only: do not use for live orders until verified on broker-grade historical
candles, with realistic charges/slippage, and across multiple unseen market regimes.


### Intraday regime and risk controls

The Balanced intraday page now includes a NIFTY regime classifier (bullish trend,
bearish trend, sideways/mixed, volatile, or unavailable), a minimum-history warning,
a paper position-size calculator based on rupee risk and stop distance, and a
round-trip-cost sensitivity table. The regime helper requires at least 25 valid
candles and is a simple filter, not a predictive model. Position sizing is a
calculator only; it does not submit or stage orders.

The current intraday data providers may return only a short rolling history.
The app therefore warns when fewer than 20 sessions are present. Do not interpret
small-sample win rate, profit factor, or expectancy as a validated trading edge.
The displayed chronological windows are descriptive test slices, not a true
parameter-optimizing walk-forward experiment. Estimated costs are scenarios,
not a broker-specific statutory charge calculation. Validate with several months
of complete broker-grade candles, exact NSE charges, spread and slippage before
considering any live use.


## Experimental Liquidity Trap Reversal (LTR)

The **🧪 Strategy lab** page accepts matching stock and NIFTY 5-minute CSV files
and compares LTR with the Balanced VWAP strategy on the same overlapping sessions.
It displays trade count, win rate, profit factor, net expectancy, maximum drawdown,
estimated-cost sensitivity and separate downloadable trade logs.

CSV files must contain a timestamp/datetime/date column plus `Open, High, Low,
Close, Volume`. Keep both files in the same timezone and use matching trading
sessions. See [LTR_RESEARCH.md](LTR_RESEARCH.md) for the rules and assumptions.
The lab runs locally in Streamlit; it does not place orders or use Paytm credentials.
Use long, complete broker-grade history and realistic slippage/charges. Results
from small samples are preliminary and do not establish a profitable edge.

## Public version (no broker login)

`streamlit run public_app.py` runs the same app in **public mode** (`public_mode.py`): the Paytm login and the
GitHub-saved journal/rules are switched off even if secrets exist, buy/sell instructions are shown as neutral
readings with their tested results, and an education-only notice appears on every page. Deploy it as a second
Streamlit Community Cloud app from this repo with main file `public_app.py` and **no secrets**. Test changes in
the private app first; the public app runs the same code.


## MPR-X paper journal
The experimental MPR-X module includes a separate completed-trade journal on the Balanced Intraday page. It calculates net P&L after user-entered estimated costs, R-multiple expectancy, win rate, profit factor, drawdown, weekly results and per-symbol results. When GitHub journal storage is configured, MPR-X records are saved separately at `journal/mprx_trades.csv` on the `data` branch. These manually entered paper results are descriptive only and do not establish a trading edge.


## MPR-X historical execution backtest
The Strategy Lab also replays Balanced Intraday signals through the MPR-X trigger/limit entry, structural stop, 1R/2R targets and ATR trailing-stop rules. It reports per-unit P&L after an editable estimated cost, plus signal diagnostics and ambiguous-bar counts. Ambiguous OHLC sequences are excluded rather than assigned an assumed intrabar path. The simulation is research-only and does not submit broker orders.


### Yahoo Finance 5-minute research data

The Strategy Lab can download a stock and NIFTY 50 5-minute OHLCV pair directly from Yahoo Finance. The MPR-X data-quality gate runs before backtesting and checks OHLCV structure, session boundaries, timestamp grid, observed 5-minute gaps and exact stock/NIFTY overlap. Structural faults reject the sample; gaps and alignment differences are surfaced as warnings. It does not infer exchange holidays or fabricate missing candles. It normalizes timestamps to IST, validates OHLCV values, and aligns both instruments on exact shared timestamps before running comparisons. Yahoo intraday retention is limited (typically around 60 calendar days); availability varies by ticker and missing candles are not synthesized. Use matching CSV uploads or a broker/licensed historical-data source when a longer or more complete sample is required. Yahoo data is for research only and is not a broker execution feed.


## Institutional footprint research (development)

The development branch includes `institutional_footprint.py`, a read-only cash-stock
research proxy that combines unusual rolling volume, candle close location,
session VWAP position and session price change. It labels results only as
**possible accumulation**, **possible distribution** or **no clear evidence**.

This is not institutional identification. Ordinary OHLCV does not reveal the
beneficial owner or reliably separate aggressive buyer and seller volume.
The current rolling-volume comparison is not same-time-of-day relative volume.
Yahoo candles may be delayed or incomplete. Validate any footprint against
exchange/broker data and disclosed bulk/block deals; do not use the score alone
as a trade signal. The module does not place orders and is not yet integrated
into the live dashboard.


### Institutional footprint (development branch)

The **🏦 Institutional footprint** page accepts user-uploaded NSE CSV reports:
- Security-wise delivery / Full Bhavcopy data: delivery quantity, delivery percentage, price context and a historical comparison.
- Bulk-deal and block-deal reports: disclosed client name, BUY/SELL side, quantity, date and reported price.

This is a research aid, not a live institutional order detector. Delivery quantity does not identify the beneficial owner. Bulk/block deal disclosures identify the reported client and transaction but do not prove future buying or classify every client as an institution. Upload reports downloaded from NSE's [All Reports](https://www.nseindia.com/all-reports) and [Bulk/Block Deals](https://www.nse.in/report-detail/display-bulk-and-block-deals) pages. Verify file columns and dates before interpreting results.


### NIFTY 50 multi-source footprint scan

The development dashboard can rank NIFTY 50 symbols using uploaded multi-session NSE delivery data plus optional disclosed bulk/block deals. Its evidence checklist considers changes in delivery share, delivery quantity, recent price direction and disclosed net BUY/SELL quantity. It reports the underlying metrics and evidence for each symbol.

A single-day delivery file cannot establish a historical baseline; the scanner requires at least five valid daily observations per symbol. The score is a heuristic evidence score, not a probability, institutional ownership estimate, or buy/sell recommendation. Disclosed deals are event-level reports and may not represent all market activity. No automatic data collection or order placement is performed.

### NSE daily report import and persistent history

The development Institutional Footprint page includes an on-demand NSE importer. It requests the published Capital Market daily-report metadata and downloads the latest available full bhavcopy-with-delivery, bulk-deal and block-deal files. Downloads include retries, source filename/date provenance, empty-report handling and parse validation. NSE may omit a deal report or publish it with no rows; the importer reports that rather than inventing activity.

After import, use **Save uploaded reports to history**. When the existing GitHub storage token is configured, normalized records are merged idempotently into institutional/delivery_history.csv and institutional/deals_history.csv on the separate data branch. The dashboard then displays a multi-session delivery persistence tracker. This does not write to main.

The importer is on-demand, not yet a scheduled background job. GitHub scheduled workflows only run from the repository's default branch; adding a schedule there would require changing production. We are keeping the development-only constraint and will not activate a production workflow without explicit authorization.


### Market-wide FII/FPI and DII cash-flow context

The Institutional Footprint page accepts the NSE **FII/FPI & DII Trading Activity** CSV. It normalizes daily category totals, keeps source labels, merges duplicate dates safely, and summarizes the latest session plus rolling 5- and 20-session net cash-market flows. With the existing GitHub storage token configured, the normalized history is saved to `institutional/fii_dii_history.csv` on the separate `data` branch.

These are market-wide aggregate cash-market figures, not stock-level purchases or ownership. NSE describes the exchange figures as provisional and subject to custodial confirmation; use final FPI data from NSDL/CDSL where applicable. They are context only and are not added to the stock-level footprint score. Source: [NSE FII/FPI & DII trading activity](https://www.nseindia.com/reports/fii-dii).


### On-demand FII/DII report fetch

The Institutional Footprint page now includes **Fetch latest NSE FII/DII activity**. It retrieves the latest published NSE FII/FPI and DII cash-market tables, labels NSE-only and combined NSE+BSE+MSEI records separately, and can save the normalized rows to `institutional/fii_dii_history.csv` on the separate `data` branch. CSV upload remains available as a fallback. This uses an undocumented NSE page endpoint and may need maintenance if NSE changes its response schema; missing combined data is shown as a warning, never fabricated. Figures remain provisional and market-wide, not stock-specific.
