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
