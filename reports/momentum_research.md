# Momentum portfolio — research report

Generated 2026-12-12T21:58+00:00 UTC · 110 NSE stocks · monthly rebalance · costs 0.15% per side on every trade.

Settings chosen on 2012–2020 only (best risk-adjusted return among 24 combinations), then judged on 2021 onwards.

**Chosen:** top 20 stocks by 12-month momentum (risk-adjusted), skip last 1 month, only stocks above their 200-day average, cash when NIFTY is below its 200-day average.

## Result on unseen years (2021 onwards)

| | Momentum | NIFTY 50 |
|---|---|---|
| Per year | **21.1%** | 10.7% |
| Total | +207.5% | +81.5% |
| Worst fall | -15.2% | -17.2% |
| Sharpe | 1.34 | 0.81 |

| Year | Momentum | NIFTY 50 |
|---|---|---|
| 2021 | +56.8% | +21.5% |
| 2022 | -4.1% | +2.7% |
| 2023 | +40.2% | +19.4% |
| 2024 | +31.0% | +8.8% |
| 2025 | +11.4% | +10.1% |
| 2026 | -1.6% | -0.9% |

In-sample (2012–2020): 17.0% a year · worst fall -15.9% · Sharpe 1.33 · NIFTY 11.6% a year · worst fall -38.4% · Sharpe 0.74

## All settings tried

| Months | Stocks | Cash filter | Risk-adj | 2012–2020 | 2021+ |
|---|---|---|---|---|---|
| 6 | 10 | True | False | 16.5% a year · worst fall -21.3% · Sharpe 1.05 | 18.6% a year · worst fall -22.9% · Sharpe 1.00 |
| 6 | 10 | True | True | 14.7% a year · worst fall -23.1% · Sharpe 1.00 | 16.5% a year · worst fall -22.4% · Sharpe 0.97 |
| 6 | 10 | False | False | 23.2% a year · worst fall -39.0% · Sharpe 1.15 | 16.5% a year · worst fall -24.9% · Sharpe 0.80 |
| 6 | 10 | False | True | 20.4% a year · worst fall -39.6% · Sharpe 1.07 | 13.4% a year · worst fall -28.9% · Sharpe 0.71 |
| 6 | 15 | True | False | 17.3% a year · worst fall -23.3% · Sharpe 1.15 | 19.9% a year · worst fall -18.0% · Sharpe 1.12 |
| 6 | 15 | True | True | 16.1% a year · worst fall -19.6% · Sharpe 1.16 | 15.9% a year · worst fall -17.0% · Sharpe 1.00 |
| 6 | 15 | False | False | 22.1% a year · worst fall -40.9% · Sharpe 1.16 | 18.7% a year · worst fall -22.2% · Sharpe 0.94 |
| 6 | 15 | False | True | 20.3% a year · worst fall -39.7% · Sharpe 1.13 | 14.1% a year · worst fall -24.8% · Sharpe 0.79 |
| 6 | 20 | True | False | 17.0% a year · worst fall -20.4% · Sharpe 1.19 | 21.3% a year · worst fall -16.4% · Sharpe 1.24 |
| 6 | 20 | True | True | 16.3% a year · worst fall -18.4% · Sharpe 1.22 | 17.9% a year · worst fall -16.0% · Sharpe 1.15 |
| 6 | 20 | False | False | 21.3% a year · worst fall -41.0% · Sharpe 1.17 | 20.5% a year · worst fall -20.4% · Sharpe 1.06 |
| 6 | 20 | False | True | 21.2% a year · worst fall -37.4% · Sharpe 1.23 | 16.5% a year · worst fall -22.6% · Sharpe 0.94 |
| 12 | 10 | True | False | 18.5% a year · worst fall -21.6% · Sharpe 1.21 | 20.6% a year · worst fall -16.4% · Sharpe 1.12 |
| 12 | 10 | True | True | 18.2% a year · worst fall -19.1% · Sharpe 1.29 | 20.6% a year · worst fall -15.7% · Sharpe 1.22 |
| 12 | 10 | False | False | 23.8% a year · worst fall -42.0% · Sharpe 1.20 | 18.9% a year · worst fall -27.7% · Sharpe 0.90 |
| 12 | 10 | False | True | 23.3% a year · worst fall -42.1% · Sharpe 1.24 | 19.2% a year · worst fall -28.3% · Sharpe 0.98 |
| 12 | 15 | True | False | 17.5% a year · worst fall -17.0% · Sharpe 1.24 | 23.0% a year · worst fall -15.1% · Sharpe 1.30 |
| 12 | 15 | True | True | 17.7% a year · worst fall -16.4% · Sharpe 1.32 | 20.2% a year · worst fall -15.5% · Sharpe 1.24 |
| 12 | 15 | False | False | 22.4% a year · worst fall -41.1% · Sharpe 1.22 | 21.4% a year · worst fall -27.0% · Sharpe 1.06 |
| 12 | 15 | False | True | 22.4% a year · worst fall -40.2% · Sharpe 1.26 | 17.8% a year · worst fall -32.6% · Sharpe 0.96 |
| 12 | 20 | True | False | 17.9% a year · worst fall -14.4% · Sharpe 1.32 | 22.6% a year · worst fall -15.5% · Sharpe 1.34 |
| 12 | 20 | True | True | 17.0% a year · worst fall -15.9% · Sharpe 1.33 | 21.1% a year · worst fall -15.2% · Sharpe 1.34 |
| 12 | 20 | False | False | 21.3% a year · worst fall -41.5% · Sharpe 1.21 | 20.9% a year · worst fall -26.3% · Sharpe 1.09 |
| 12 | 20 | False | True | 21.6% a year · worst fall -36.6% · Sharpe 1.29 | 19.5% a year · worst fall -28.6% · Sharpe 1.08 |

## Caveats

- Survivorship bias: the stock list is today's large caps. Stocks that collapsed or were dropped from indices are missing, which flatters momentum results. Expect real results to be noticeably lower than shown.
- Trades assume the next day's closing price. Taxes on gains (STCG) are not included.
- Past results do not guarantee future results.