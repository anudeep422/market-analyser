# Momentum portfolio — research report

Generated 2026-11-29T12:18+00:00 UTC · 109 NSE stocks · monthly rebalance · costs 0.15% per side on every trade.

Settings chosen on 2012–2020 only (best risk-adjusted return among 24 combinations), then judged on 2021 onwards.

**Chosen:** top 15 stocks by 12-month momentum (risk-adjusted), skip last 1 month, only stocks above their 200-day average, cash when NIFTY is below its 200-day average.

## Result on unseen years (2021 onwards)

| | Momentum | NIFTY 50 |
|---|---|---|
| Per year | **20.3%** | 10.6% |
| Total | +192.9% | +79.3% |
| Worst fall | -15.3% | -17.2% |
| Sharpe | 1.24 | 0.80 |

| Year | Momentum | NIFTY 50 |
|---|---|---|
| 2021 | +50.6% | +21.5% |
| 2022 | -2.7% | +2.7% |
| 2023 | +41.0% | +19.4% |
| 2024 | +31.3% | +8.8% |
| 2025 | +9.5% | +10.1% |
| 2026 | -2.9% | -2.1% |

In-sample (2012–2020): 17.4% a year · worst fall -16.6% · Sharpe 1.31 · NIFTY 11.6% a year · worst fall -38.4% · Sharpe 0.74

## All settings tried

| Months | Stocks | Cash filter | Risk-adj | 2012–2020 | 2021+ |
|---|---|---|---|---|---|
| 6 | 10 | True | False | 15.9% a year · worst fall -25.1% · Sharpe 1.01 | 18.3% a year · worst fall -22.9% · Sharpe 0.99 |
| 6 | 10 | True | True | 14.6% a year · worst fall -23.2% · Sharpe 1.01 | 16.1% a year · worst fall -22.4% · Sharpe 0.95 |
| 6 | 10 | False | False | 22.6% a year · worst fall -39.0% · Sharpe 1.12 | 15.2% a year · worst fall -24.9% · Sharpe 0.75 |
| 6 | 10 | False | True | 20.3% a year · worst fall -39.6% · Sharpe 1.07 | 12.3% a year · worst fall -28.9% · Sharpe 0.67 |
| 6 | 15 | True | False | 16.9% a year · worst fall -26.9% · Sharpe 1.12 | 20.0% a year · worst fall -18.0% · Sharpe 1.13 |
| 6 | 15 | True | True | 15.7% a year · worst fall -21.0% · Sharpe 1.13 | 15.7% a year · worst fall -17.0% · Sharpe 0.99 |
| 6 | 15 | False | False | 21.7% a year · worst fall -40.9% · Sharpe 1.14 | 18.3% a year · worst fall -21.2% · Sharpe 0.93 |
| 6 | 15 | False | True | 20.4% a year · worst fall -38.6% · Sharpe 1.13 | 13.2% a year · worst fall -25.3% · Sharpe 0.76 |
| 6 | 20 | True | False | 16.7% a year · worst fall -22.1% · Sharpe 1.17 | 20.7% a year · worst fall -16.4% · Sharpe 1.21 |
| 6 | 20 | True | True | 15.9% a year · worst fall -20.0% · Sharpe 1.19 | 18.0% a year · worst fall -15.2% · Sharpe 1.16 |
| 6 | 20 | False | False | 21.0% a year · worst fall -41.0% · Sharpe 1.16 | 19.3% a year · worst fall -20.8% · Sharpe 1.01 |
| 6 | 20 | False | True | 20.7% a year · worst fall -37.9% · Sharpe 1.20 | 16.2% a year · worst fall -22.6% · Sharpe 0.93 |
| 12 | 10 | True | False | 18.5% a year · worst fall -23.0% · Sharpe 1.21 | 20.3% a year · worst fall -16.4% · Sharpe 1.10 |
| 12 | 10 | True | True | 17.9% a year · worst fall -20.6% · Sharpe 1.28 | 20.8% a year · worst fall -15.7% · Sharpe 1.22 |
| 12 | 10 | False | False | 24.3% a year · worst fall -42.0% · Sharpe 1.22 | 18.0% a year · worst fall -27.7% · Sharpe 0.87 |
| 12 | 10 | False | True | 22.9% a year · worst fall -42.4% · Sharpe 1.23 | 19.0% a year · worst fall -28.3% · Sharpe 0.97 |
| 12 | 15 | True | False | 17.7% a year · worst fall -16.7% · Sharpe 1.26 | 23.8% a year · worst fall -15.1% · Sharpe 1.33 |
| 12 | 15 | True | True | 17.4% a year · worst fall -16.6% · Sharpe 1.31 | 20.3% a year · worst fall -15.3% · Sharpe 1.24 |
| 12 | 15 | False | False | 22.7% a year · worst fall -41.1% · Sharpe 1.23 | 21.8% a year · worst fall -27.0% · Sharpe 1.08 |
| 12 | 15 | False | True | 22.2% a year · worst fall -40.2% · Sharpe 1.25 | 17.5% a year · worst fall -32.6% · Sharpe 0.94 |
| 12 | 20 | True | False | 17.5% a year · worst fall -14.9% · Sharpe 1.30 | 22.8% a year · worst fall -15.5% · Sharpe 1.34 |
| 12 | 20 | True | True | 16.0% a year · worst fall -17.2% · Sharpe 1.26 | 21.5% a year · worst fall -14.9% · Sharpe 1.36 |
| 12 | 20 | False | False | 21.1% a year · worst fall -41.5% · Sharpe 1.21 | 20.6% a year · worst fall -26.3% · Sharpe 1.08 |
| 12 | 20 | False | True | 20.7% a year · worst fall -36.6% · Sharpe 1.24 | 19.3% a year · worst fall -28.6% · Sharpe 1.07 |

## Caveats

- Survivorship bias: the stock list is today's large caps. Stocks that collapsed or were dropped from indices are missing, which flatters momentum results. Expect real results to be noticeably lower than shown.
- Trades assume the next day's closing price. Taxes on gains (STCG) are not included.
- Past results do not guarantee future results.