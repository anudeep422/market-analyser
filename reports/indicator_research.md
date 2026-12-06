# Indicator lab — every classic signal on NIFTY

NIFTY 50 5-minute bars, 2017-04-03 → 2026-12-04 · intraday only (flat by the close) · signal at bar close, fill at next bar open · cost 0.03% per round trip. Textbook settings, never tuned. Judged on 2023 onward.

| Signal | Variant | Trades/day | Win % | Profit factor | Net % | Max drawdown % | Losing days % | Verdict |
|---|---|---|---|---|---|---|---|---|
| RSI 30/70 | plain | 1.18 | 51 | 0.58 | -63.5 | -64.3 | 46 | Lost money |
| RSI 30/70 | trend days only | 0.59 | 49 | 0.53 | -33.2 | -34.0 | 24 | Lost money |
| MACD crossover | plain | 5.89 | 33 | 0.70 | -171.2 | -172.6 | 63 | Lost money |
| MACD crossover | trend days only | 2.96 | 33 | 0.72 | -75.6 | -76.9 | 32 | Lost money |
| EMA 9/21 crossover | plain | 3.65 | 33 | 0.89 | -45.9 | -47.3 | 56 | Lost money |
| EMA 9/21 crossover | trend days only | 1.84 | 33 | 0.93 | -12.7 | -19.2 | 28 | Lost money |
| Supertrend (10, 3) | plain | 2.53 | 39 | 0.95 | -15.4 | -26.5 | 52 | Break-even |
| Supertrend (10, 3) | trend days only | 1.26 | 40 | 1.00 | +0.8 | -9.7 | 26 | Break-even |
| Bollinger Bands (20, 2) | plain | 2.85 | 54 | 0.62 | -115.0 | -116.7 | 59 | Lost money |
| Bollinger Bands (20, 2) | trend days only | 1.46 | 52 | 0.57 | -65.4 | -66.4 | 31 | Lost money |
| Stochastic 20/80 | plain | 3.53 | 48 | 0.48 | -136.9 | -138.6 | 66 | Lost money |
| Stochastic 20/80 | trend days only | 1.75 | 47 | 0.47 | -65.1 | -65.4 | 34 | Lost money |
| Opening range breakout (30 min) | plain | 0.96 | 49 | 0.97 | -4.7 | -19.1 | 49 | Break-even |
| Opening range breakout (30 min) | trend days only | 0.48 | 46 | 0.94 | -4.8 | -13.6 | 26 | Lost money |
| Price vs VWAP/TWAP | plain | 7.84 | 20 | 0.70 | -173.0 | -172.2 | 61 | Lost money |
| Price vs VWAP/TWAP | trend days only | 3.87 | 20 | 0.74 | -69.0 | -69.0 | 29 | Lost money |
| Heikin Ashi colour | plain | 18.01 | 24 | 0.51 | -542.6 | -541.5 | 84 | Lost money |
| Heikin Ashi colour | trend days only | 9.06 | 24 | 0.49 | -265.5 | -265.2 | 42 | Lost money |

Profit factor above 1 made money after costs. Returns are summed % per trade on the index, unleveraged.

_Generated 2026-12-06T09:40:05+00:00 by scripts/indicator_research.py_
