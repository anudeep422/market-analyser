# Intraday plan — 60-day test

Generated 2026-11-30T16:37+00:00 UTC · 50 NIFTY 50 stocks · 5-minute candles · 2026-09-01 to 2026-11-30 (60 trading days) · costs 0.15% per round trip included.

Rules: opening-range breakout confirmed by VWAP, EMA 9/20, RSI and volume, with NIFTY on the same side of its VWAP; exit by 15:10.

Settings chosen on the first half (before 2026-10-15), judged on the second half.
Chosen: target 1.5R, breakeven off, shorts off.

## Result

- **Second half (real test):** 723 trades over 30 days · win 42% · avg -0.130% net · -0.47R · PF 0.52
- First half (tuning): 597 trades over 29 days · win 36% · avg -0.178% net · -0.65R · PF 0.36
- Profitable days in the second half: 10%

## Second half by side

- BUY: 723 trades over 30 days · win 42% · avg -0.130% net · -0.47R · PF 0.52

## Second half by signal hour

- 09:00 — 233 trades over 28 days · win 46% · avg -0.090% net · -0.32R · PF 0.69
- 10:00 — 217 trades over 30 days · win 41% · avg -0.149% net · -0.51R · PF 0.46
- 11:00 — 108 trades over 28 days · win 41% · avg -0.130% net · -0.55R · PF 0.48
- 12:00 — 78 trades over 21 days · win 36% · avg -0.196% net · -0.69R · PF 0.28
- 13:00 — 56 trades over 22 days · win 39% · avg -0.155% net · -0.63R · PF 0.38
- 14:00 — 31 trades over 14 days · win 42% · avg -0.088% net · -0.31R · PF 0.48

## All settings tried

| Target R | Breakeven R | Shorts | First half | Second half |
|---|---|---|---|---|
| 1.5 | 0.0 | True | 1214 trades over 29 days · win 43% · avg -0.130% net · -0.53R · PF 0.45 | 1150 trades over 30 days · win 41% · avg -0.135% net · -0.50R · PF 0.49 |
| 1.5 | 0.0 | False | 597 trades over 29 days · win 36% · avg -0.178% net · -0.65R · PF 0.36 | 723 trades over 30 days · win 42% · avg -0.130% net · -0.47R · PF 0.52 |
| 1.5 | 1.0 | True | 1214 trades over 29 days · win 37% · avg -0.134% net · -0.55R · PF 0.41 | 1150 trades over 30 days · win 36% · avg -0.131% net · -0.49R · PF 0.47 |
| 1.5 | 1.0 | False | 597 trades over 29 days · win 31% · avg -0.179% net · -0.65R · PF 0.33 | 723 trades over 30 days · win 37% · avg -0.120% net · -0.45R · PF 0.52 |
| 2.0 | 0.0 | True | 1214 trades over 29 days · win 37% · avg -0.121% net · -0.50R · PF 0.53 | 1150 trades over 30 days · win 37% · avg -0.121% net · -0.45R · PF 0.57 |
| 2.0 | 0.0 | False | 597 trades over 29 days · win 29% · avg -0.186% net · -0.68R · PF 0.38 | 723 trades over 30 days · win 37% · avg -0.114% net · -0.42R · PF 0.60 |
| 2.0 | 1.0 | True | 1214 trades over 29 days · win 29% · avg -0.128% net · -0.53R · PF 0.46 | 1150 trades over 30 days · win 30% · avg -0.123% net · -0.46R · PF 0.52 |
| 2.0 | 1.0 | False | 597 trades over 29 days · win 24% · avg -0.183% net · -0.66R · PF 0.34 | 723 trades over 30 days · win 31% · avg -0.112% net · -0.42R · PF 0.57 |

## Caveats

- 60 days is a short sample: one market mood can dominate. Treat this as a rough check.
- Fills assume the next candle's open; real slippage on fast breakouts can be worse.
- Yahoo's 5-minute volume for NSE is approximate.