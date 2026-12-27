# Momentum portfolio — research report

Generated 2026-12-27T10:37+00:00 UTC · 110 NSE stocks · monthly rebalance · costs 0.15% per side on every trade.

Settings chosen on 2012–2020 only (best risk-adjusted return among 24 combinations), then judged on 2021 onwards.

**Chosen:** top 20 stocks by 12-month momentum (risk-adjusted), skip last 1 month, only stocks above their 200-day average, cash when NIFTY is below its 200-day average.

## Result on unseen years (2021 onwards)

| | Momentum | NIFTY 50 |
|---|---|---|
| Per year | **20.9%** | 10.2% |
| Total | +205.7% | +77.0% |
| Worst fall | -15.2% | -17.2% |
| Sharpe | 1.33 | 0.78 |

| Year | Momentum | NIFTY 50 |
|---|---|---|
| 2021 | +56.8% | +21.5% |
| 2022 | -4.1% | +2.7% |
| 2023 | +40.2% | +19.4% |
| 2024 | +31.0% | +8.8% |
| 2025 | +11.4% | +10.1% |
| 2026 | -2.2% | -3.3% |

In-sample (2012–2020): 17.3% a year · worst fall -15.9% · Sharpe 1.36 · NIFTY 11.6% a year · worst fall -38.4% · Sharpe 0.74

## All settings tried

| Months | Stocks | Cash filter | Risk-adj | 2012–2020 | 2021+ |
|---|---|---|---|---|---|
| 6 | 10 | True | False | 16.3% a year · worst fall -21.3% · Sharpe 1.04 | 18.1% a year · worst fall -22.9% · Sharpe 0.98 |
| 6 | 10 | True | True | 14.5% a year · worst fall -23.1% · Sharpe 1.00 | 16.1% a year · worst fall -22.4% · Sharpe 0.95 |
| 6 | 10 | False | False | 23.0% a year · worst fall -39.0% · Sharpe 1.14 | 16.0% a year · worst fall -24.9% · Sharpe 0.78 |
| 6 | 10 | False | True | 20.2% a year · worst fall -39.6% · Sharpe 1.06 | 13.0% a year · worst fall -28.9% · Sharpe 0.70 |
| 6 | 15 | True | False | 17.2% a year · worst fall -23.3% · Sharpe 1.14 | 19.2% a year · worst fall -18.0% · Sharpe 1.09 |
| 6 | 15 | True | True | 16.0% a year · worst fall -19.6% · Sharpe 1.15 | 15.3% a year · worst fall -17.0% · Sharpe 0.97 |
| 6 | 15 | False | False | 22.0% a year · worst fall -40.9% · Sharpe 1.15 | 18.1% a year · worst fall -22.2% · Sharpe 0.92 |
| 6 | 15 | False | True | 20.2% a year · worst fall -39.7% · Sharpe 1.12 | 13.5% a year · worst fall -24.8% · Sharpe 0.77 |
| 6 | 20 | True | False | 16.9% a year · worst fall -20.4% · Sharpe 1.18 | 20.8% a year · worst fall -16.4% · Sharpe 1.22 |
| 6 | 20 | True | True | 16.1% a year · worst fall -18.4% · Sharpe 1.21 | 17.3% a year · worst fall -16.0% · Sharpe 1.13 |
| 6 | 20 | False | False | 21.1% a year · worst fall -41.0% · Sharpe 1.17 | 19.9% a year · worst fall -20.4% · Sharpe 1.04 |
| 6 | 20 | False | True | 21.1% a year · worst fall -37.4% · Sharpe 1.22 | 16.0% a year · worst fall -22.6% · Sharpe 0.92 |
| 12 | 10 | True | False | 18.8% a year · worst fall -21.6% · Sharpe 1.23 | 20.5% a year · worst fall -16.4% · Sharpe 1.11 |
| 12 | 10 | True | True | 18.3% a year · worst fall -19.1% · Sharpe 1.31 | 20.7% a year · worst fall -15.7% · Sharpe 1.22 |
| 12 | 10 | False | False | 24.2% a year · worst fall -42.0% · Sharpe 1.21 | 18.7% a year · worst fall -27.7% · Sharpe 0.90 |
| 12 | 10 | False | True | 23.5% a year · worst fall -42.1% · Sharpe 1.25 | 19.3% a year · worst fall -28.3% · Sharpe 0.99 |
| 12 | 15 | True | False | 17.9% a year · worst fall -17.0% · Sharpe 1.27 | 22.7% a year · worst fall -15.1% · Sharpe 1.28 |
| 12 | 15 | True | True | 17.9% a year · worst fall -16.4% · Sharpe 1.34 | 20.1% a year · worst fall -15.5% · Sharpe 1.23 |
| 12 | 15 | False | False | 22.7% a year · worst fall -41.1% · Sharpe 1.24 | 21.1% a year · worst fall -27.0% · Sharpe 1.05 |
| 12 | 15 | False | True | 22.6% a year · worst fall -40.2% · Sharpe 1.27 | 17.7% a year · worst fall -32.6% · Sharpe 0.96 |
| 12 | 20 | True | False | 18.2% a year · worst fall -14.4% · Sharpe 1.35 | 22.4% a year · worst fall -15.5% · Sharpe 1.33 |
| 12 | 20 | True | True | 17.3% a year · worst fall -15.9% · Sharpe 1.36 | 20.9% a year · worst fall -15.2% · Sharpe 1.33 |
| 12 | 20 | False | False | 21.6% a year · worst fall -41.5% · Sharpe 1.23 | 20.7% a year · worst fall -26.3% · Sharpe 1.08 |
| 12 | 20 | False | True | 21.8% a year · worst fall -36.6% · Sharpe 1.30 | 19.2% a year · worst fall -28.6% · Sharpe 1.07 |

## Caveats

- Survivorship bias: the stock list is today's large caps. Stocks that collapsed or were dropped from indices are missing, which flatters momentum results. Expect real results to be noticeably lower than shown.
- Trades assume the next day's closing price. Taxes on gains (STCG) are not included.
- Past results do not guarantee future results.