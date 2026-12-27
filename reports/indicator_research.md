# Indicator lab — every classic signal on NIFTY

NIFTY 50 5-minute bars, 2017-04-03 → 2026-12-24 · intraday only (flat by the close) · signal at bar close, fill at next bar open · cost 0.03% per round trip. Textbook settings, never tuned. Judged on 2023 onward.

| Signal | Variant | Trades/day | Win % | Profit factor | Net % | Max drawdown % | Losing days % | Verdict |
|---|---|---|---|---|---|---|---|---|
| RSI 30/70 | plain | 1.18 | 51 | 0.58 | -63.7 | -64.3 | 45 | Lost money |
| RSI 30/70 | trend days only | 0.59 | 49 | 0.54 | -33.4 | -34.0 | 23 | Lost money |
| MACD crossover | plain | 5.89 | 33 | 0.70 | -174.8 | -176.2 | 64 | Lost money |
| MACD crossover | trend days only | 2.95 | 33 | 0.71 | -78.5 | -79.8 | 32 | Lost money |
| EMA 9/21 crossover | plain | 3.65 | 33 | 0.89 | -46.1 | -48.8 | 56 | Lost money |
| EMA 9/21 crossover | trend days only | 1.83 | 33 | 0.94 | -12.2 | -19.2 | 28 | Lost money |
| Supertrend (10, 3) | plain | 2.52 | 39 | 0.96 | -15.0 | -26.5 | 52 | Break-even |
| Supertrend (10, 3) | trend days only | 1.25 | 40 | 1.00 | +0.6 | -9.7 | 26 | Break-even |
| Bollinger Bands (20, 2) | plain | 2.84 | 54 | 0.62 | -116.0 | -116.7 | 59 | Lost money |
| Bollinger Bands (20, 2) | trend days only | 1.45 | 52 | 0.57 | -65.3 | -66.4 | 30 | Lost money |
| Stochastic 20/80 | plain | 3.53 | 48 | 0.49 | -138.2 | -139.1 | 66 | Lost money |
| Stochastic 20/80 | trend days only | 1.74 | 47 | 0.47 | -65.6 | -65.4 | 33 | Lost money |
| Opening range breakout (30 min) | plain | 0.96 | 49 | 0.98 | -3.5 | -19.1 | 49 | Break-even |
| Opening range breakout (30 min) | trend days only | 0.48 | 46 | 0.94 | -4.4 | -13.6 | 26 | Lost money |
| Price vs VWAP/TWAP | plain | 7.84 | 20 | 0.70 | -175.1 | -174.9 | 61 | Lost money |
| Price vs VWAP/TWAP | trend days only | 3.85 | 20 | 0.74 | -69.0 | -69.4 | 29 | Lost money |
| Heikin Ashi colour | plain | 18.0 | 24 | 0.51 | -550.6 | -549.5 | 84 | Lost money |
| Heikin Ashi colour | trend days only | 9.03 | 24 | 0.49 | -269.4 | -269.1 | 42 | Lost money |

Profit factor above 1 made money after costs. Returns are summed % per trade on the index, unleveraged.

_Generated 2026-12-27T10:37:40+00:00 by scripts/indicator_research.py_
