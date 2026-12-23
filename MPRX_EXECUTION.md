# MPR-X Entry and Exit Engine — v0.1

## Purpose
Create a reproducible, trigger-based execution plan from a **completed OHLCV signal candle**. This is a research/paper-trading module only; it does not connect to a broker or submit orders.

## Plan rules
- BUY trigger: completed signal-candle high plus an ATR/tick buffer.
- SELL trigger: completed signal-candle low minus an ATR/tick buffer.
- Stop: beyond the signal candle / supplied recent swing extreme, plus an ATR buffer.
- Targets: configurable R multiples from the trigger; defaults are 1R and 2R.
- Entry limit: maximum permitted chase distance from the trigger, expressed in ATR.
- Reject a setup if stop distance is outside configured minimum/maximum risk percentages.
- Expire untriggered entries after the configured entry cutoff.
- Invalidate if price reaches the stop before entry or runs beyond the permitted chase band.
- Recalculate targets from the actual/paper fill; reject fills outside the entry band or risk limits.
- Position size: floor to whole shares/lots using a user-supplied rupee risk budget.
- Trailing stop: only moves in the favourable direction and activates after a configurable R threshold.

## Price precision and execution caveats
Tick size is configurable; do not assume every NSE instrument has the same tick size. The displayed trigger/limit are levels, not guaranteed fills. OHLCV candles cannot reveal queue position, spread, intrabar path or slippage. A production execution adapter must use broker quotes/order status and exchange-specific instrument metadata. Backtests should model gap-through fills conservatively and include fees, spread and slippage.

## Initial defaults (research parameters, not optimized)
- Entry buffer: 0.05 ATR, at least one tick.
- Stop buffer: 0.15 ATR beyond structural extreme.
- Maximum chase: 0.25 ATR.
- Risk distance: 0.05% to 1.00% of entry.
- Targets: 1R and 2R.
- Last entry: 14:30 IST; time exit: 15:15 IST.

These defaults are starting hypotheses. They must be validated per instrument/timeframe and should not be presented as a proven edge.

## Decision-engine integration
`mprx_decision.py` is the fail-closed bridge to the existing `decision.py` checklist:
- It creates an MPR-X plan only when the upstream verdict is exactly `BUY OK`.
- `WAIT`, `DON'T BUY`, missing and unknown verdicts produce `NO TRADE`.
- The current decision checklist is long-only; SELL/SHORT is explicitly blocked by this bridge.
- A passing checklist does not override execution risk validation: MPR-X can still reject the plan.
- The adapter preserves the checklist output for display/audit. It does not place orders.

## Balanced Intraday dashboard
The Balanced Intraday page displays an MPR-X BUY trigger plan when its latest completed session contains a confirmed BUY signal. It derives ATR from completed 5-minute OHLC candles and shows trigger, maximum entry, stop and two targets. It evaluates later completed candles conservatively. When the latest completed candle touches the trigger, the user can manually enter a paper fill price and quantity; only then is an in-session paper position created. The tracker observes stop, Target 1, Target 2, ATR trailing stop after Target 1, and the configured time exit. Target 1 is a milestone only; no partial exit is assumed. The panel is BUY-only and sends no broker orders. Position state is held in Streamlit session state, not persisted across sessions or restarts. Verify all real executions independently.


## Completed-bar paper monitoring
`monitor_entry_bar(plan, bar, bar_time)` evaluates a completed OHLC bar without pretending that the candle's intrabar price path is known. It reports WAITING, TRIGGER TOUCHED, INVALIDATED, EXPIRED, or AMBIGUOUS. If the same bar touches both the trigger and stop, it returns AMBIGUOUS and explicitly refuses to assume an entry fill. A trigger touch is not a confirmed fill; verify the live broker quote and execution manually. This helper does not persist plans, poll data, or place orders.


## Paper position tracking
After a user manually confirms a paper fill, `create_position_state` creates an in-memory position with a whole-share quantity, entry, stop and targets. `monitor_position_bar` checks each completed OHLC bar for stop, Target 1, Target 2 and the configured time exit. Target 1 is recorded as a milestone only: the helper does not assume a partial exit or change quantity. Target 2, stop and time exit close the paper state as level events, not confirmed executions. If the same candle touches a stop and a target, the state becomes REVIEW REQUIRED because OHLC cannot reveal the intrabar sequence. After Target 1, the tracker can tighten the stop with a supplied completed-bar ATR; the new stop applies to subsequent bars, not retroactively within the candle that generated it. The helper is deterministic and does not persist state or place orders.


## MPR-X trade journal and analytics
`mprx_journal.py` records manually completed MPR-X trades separately from the general Risk Manager journal. Each row stores symbol, side, quantity, entry, exit, initial stop, optional targets, gross P&L, estimated round-trip costs, net P&L and R-multiple. Analytics include win rate, profit factor, average trade, expectancy in R, maximum peak-to-trough drawdown, weekly/monthly summaries and symbol breakdowns. The dashboard can save the CSV to the configured GitHub data branch at `journal/mprx_trades.csv`; without configured storage, records remain in the current Streamlit session and can be downloaded as CSV. Costs are user-entered estimates, not a broker-specific charge calculation. Results are only as accurate as the manually entered fills and exits.


## MPR-X historical backtester
`mprx_backtest.py` replays the Balanced Intraday signal rules over historical 5-minute OHLC candles and applies the MPR-X entry/exit plan. It uses a causal 14-bar true-range ATR by default and only looks for an entry on candles after the completed signal candle. Entry simulation is gap-aware and rejects candles that trade beyond the maximum chase band. A candle that touches the entry and a stop/target, or a position candle that touches both stop and target, is marked AMBIGUOUS and excluded from P&L rather than guessing the intrabar path. Target 1 is a milestone only; trailing-stop updates apply from the following candle. Remaining open trades are marked to the last available close. The output includes trades, per-signal diagnostics, estimated round-trip costs, net P&L, R, win rate, profit factor and drawdown.

A gap through an open position's stop is exited at the candle opening price (the worse price), rather than assuming the stale stop was available. The default cost is an editable estimate (0.15% of entry notional), not a broker-specific fee model. The backtest uses one unit per trade and reports per-unit P&L; it does not model quantity sizing, order-book queue position, partial fills, bid/ask spread, market impact, taxes/fees by instrument, or real slippage. Results must be checked across symbols and out-of-sample periods; this is not evidence of future profitability. No broker orders are sent.


## Yahoo Finance historical data

The Strategy Lab supports direct Yahoo Finance 5-minute downloads for a selected NSE stock and NIFTY 50. The adapter uses the Yahoo tickers (for example, RELIANCE.NS and ^NSEI), converts timestamps to IST, validates OHLCV, removes duplicate timestamps, and keeps only exact timestamp matches between the two instruments. The date window is capped conservatively at 59 calendar dates because Yahoo intraday retention is typically around 60 days. Yahoo may return incomplete or unavailable data for some symbols/date ranges; the adapter does not fill missing candles. Use CSV uploads or a broker/licensed data vendor for longer history and stronger data guarantees.


## MPR-X 5-minute data quality gate

`mprx_data_quality.py` checks each stock and NIFTY input before the Strategy
Lab runs a comparison. It reports row/session counts, duplicate timestamps,
missing or non-finite OHLCV values, invalid OHLC relationships, negative
volume, out-of-session bars, weekend timestamps, off-grid timestamps, and
gaps between observed 5-minute candles. It also reports exact timestamp
overlap between the stock and NIFTY series.

Structural faults (including duplicates, invalid candles, out-of-session
timestamps and off-grid bars) reject the sample. Observed intraday gaps and
stock/NIFTY timestamp mismatches produce warnings so the user can inspect
them before interpreting results. The gate does not infer missing sessions
from weekends or holidays, does not assume that a partial first/last session
is incomplete, and never fills or fabricates candles. A passing result is a
structural check only; it does not verify source-price accuracy, broker
execution quality or full-session completeness.
