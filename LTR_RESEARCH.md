# Liquidity Trap Reversal (LTR) — experimental research

LTR is a separate experimental 5-minute NSE intraday strategy. It combines
existing false-breakout/liquidity-sweep, opening-range and VWAP concepts; it is
not a proven or guaranteed edge.

## Rules
- Opening range uses bars starting 09:15 through 09:40 (09:15–09:45).
- BUY: a completed candle sweeps below opening-range low, closes back above it
  and above stock VWAP; NIFTY must be above its own intraday VWAP.
- SELL: inverse conditions above opening-range high; NIFTY must be below VWAP.
- Stock relative performance versus NIFTY must agree with trade direction.
- Signal is known at candle close; simulated entry is next candle open.
- Stop is beyond the sweep wick with a small buffer; skip risk above 1%.
- Default target 1.5R; estimated round-trip cost 0.15%; stop-first on same-bar
  stop/target collisions; time exit at/after 15:10.
- One open position per symbol; up to three entries per session parameter.
- No averaging down and no live order execution.

## Automated CSV backtest
Export matching 5-minute stock and NIFTY OHLCV candles as CSV. Each needs a
timestamp/datetime/date column plus Open, High, Low, Close and Volume columns.

    python scripts/run_ltr_backtest.py --stock INFY.csv --nifty NIFTY.csv --symbol INFY

The runner prints trade count, win rate, profit factor, net expectancy, drawdown
and cost sensitivity, then writes ltr_trades.csv. Unit tests run in the existing
GitHub Actions pytest workflow.

Use several months of complete broker-grade candles and realistic slippage and
charges before interpreting results. Short-side results are simulations only.
Small samples are not statistically reliable. This is research, not investment
advice or an instruction to place trades.
