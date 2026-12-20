# Indicator lab — every classic signal on NIFTY

NIFTY 50 5-minute bars, 2017-04-03 → 2026-12-18 · intraday only (flat by the close) · signal at bar close, fill at next bar open · cost 0.03% per round trip. Textbook settings, never tuned. Judged on 2023 onward.

| Signal | Variant | Trades/day | Win % | Profit factor | Net % | Max drawdown % | Losing days % | Verdict |
|---|---|---|---|---|---|---|---|---|
| RSI 30/70 | plain | 1.18 | 51 | 0.59 | -63.0 | -64.3 | 45 | Lost money |
| RSI 30/70 | trend days only | 0.59 | 49 | 0.54 | -33.4 | -34.0 | 23 | Lost money |
| MACD crossover | plain | 5.89 | 33 | 0.70 | -174.0 | -175.4 | 63 | Lost money |
| MACD crossover | trend days only | 2.95 | 33 | 0.71 | -77.2 | -78.6 | 32 | Lost money |
| EMA 9/21 crossover | plain | 3.66 | 33 | 0.89 | -47.1 | -48.8 | 56 | Lost money |
| EMA 9/21 crossover | trend days only | 1.83 | 33 | 0.93 | -12.3 | -19.2 | 28 | Lost money |
| Supertrend (10, 3) | plain | 2.53 | 39 | 0.95 | -16.0 | -26.5 | 52 | Break-even |
| Supertrend (10, 3) | trend days only | 1.25 | 40 | 1.00 | +0.8 | -9.7 | 26 | Break-even |
| Bollinger Bands (20, 2) | plain | 2.84 | 54 | 0.62 | -115.2 | -116.7 | 59 | Lost money |
| Bollinger Bands (20, 2) | trend days only | 1.45 | 52 | 0.57 | -65.4 | -66.4 | 30 | Lost money |
| Stochastic 20/80 | plain | 3.53 | 48 | 0.48 | -138.6 | -139.1 | 66 | Lost money |
| Stochastic 20/80 | trend days only | 1.74 | 47 | 0.47 | -65.8 | -65.4 | 33 | Lost money |
| Opening range breakout (30 min) | plain | 0.96 | 49 | 0.98 | -3.4 | -19.1 | 49 | Break-even |
| Opening range breakout (30 min) | trend days only | 0.48 | 46 | 0.94 | -4.3 | -13.6 | 26 | Lost money |
| Price vs VWAP/TWAP | plain | 7.85 | 20 | 0.70 | -175.1 | -174.9 | 61 | Lost money |
| Price vs VWAP/TWAP | trend days only | 3.86 | 20 | 0.74 | -68.7 | -69.0 | 29 | Lost money |
| Heikin Ashi colour | plain | 18.0 | 24 | 0.51 | -548.8 | -547.7 | 84 | Lost money |
| Heikin Ashi colour | trend days only | 9.03 | 24 | 0.49 | -267.9 | -267.6 | 42 | Lost money |

Profit factor above 1 made money after costs. Returns are summed % per trade on the index, unleveraged.

_Generated 2026-12-20T09:39:17+00:00 by scripts/indicator_research.py_
