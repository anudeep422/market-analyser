# SRT on NIFTY 50 stocks — 60-day test

50 stocks · 5-minute bars ≈ 2026-09-03 → 2026-12-02 · cost 0.10% per round trip (SRT rules unchanged from the NIFTY version; monthly expiry rule). **60 days is a thin sample** — it can rule a stock out but cannot prove one is good.

## All stocks (average per stock)

| System | Avg net % | Avg max drawdown % | Total trades | Stocks with profit |
|---|---|---|---|---|
| **SRT** | -0.18 | -3.52 | 1,177 | 24 / 50 |
| Heikin Ashi flip | -105.78 | -104.01 | 54,036 | 0 / 50 |
| Heikin Ashi 3-confirm | -40.94 | -41.16 | 23,736 | 0 / 50 |

SRT lost less than Heikin Ashi 3-confirm on **50 of 50** stocks.

Verdicts: held up 22 · only at low cost (0.05%) 4 · lost money 24 · too few trades (<5) 0

## Per stock

| Stock | Verdict | SRT trades | SRT win % | SRT net % | SRT net @0.05% | SRT max DD % | HA 3-confirm net % | HA flip net % |
|---|---|---|---|---|---|---|---|---|
| RELIANCE | held up | 33 | 52 | +8.48 | +10.13 | -2.18 | -45.20 | -100.88 |
| DRREDDY | held up | 17 | 65 | +6.98 | +7.83 | -1.12 | -46.10 | -92.64 |
| ETERNAL | held up | 20 | 55 | +6.95 | +7.95 | -2.82 | -13.81 | -101.87 |
| ADANIPORTS | held up | 26 | 50 | +5.42 | +6.72 | -1.75 | -41.28 | -103.54 |
| ICICIBANK | held up | 19 | 68 | +5.28 | +6.23 | -0.85 | -27.63 | -98.15 |
| TMPV | held up | 27 | 52 | +3.79 | +5.14 | -3.70 | -15.20 | -80.76 |
| EICHERMOT | held up | 21 | 33 | +3.50 | +4.55 | -0.86 | -39.14 | -102.55 |
| ONGC | held up | 32 | 47 | +3.46 | +5.06 | -3.95 | -45.55 | -102.67 |
| HINDUNILVR | held up | 22 | 50 | +3.24 | +4.34 | -2.09 | -48.68 | -103.87 |
| TRENT | held up | 18 | 50 | +2.72 | +3.62 | -1.57 | -35.91 | -108.95 |
| TITAN | held up | 13 | 46 | +2.43 | +3.08 | -1.38 | -46.24 | -107.87 |
| WIPRO | held up | 17 | 53 | +2.39 | +3.24 | -1.64 | -33.38 | -101.91 |
| HCLTECH | held up | 32 | 44 | +2.25 | +3.85 | -4.40 | -27.53 | -95.34 |
| BAJAJ-AUTO | held up | 19 | 53 | +2.21 | +3.16 | -1.49 | -36.28 | -117.73 |
| SBIN | held up | 23 | 52 | +1.96 | +3.11 | -3.31 | -33.90 | -103.71 |
| TATASTEEL | held up | 18 | 56 | +1.64 | +2.54 | -1.96 | -50.08 | -102.70 |
| ADANIENT | held up | 24 | 50 | +1.49 | +2.69 | -3.54 | -44.54 | -106.06 |
| HINDALCO | held up | 22 | 36 | +1.37 | +2.47 | -1.77 | -28.89 | -104.15 |
| ULTRACEMCO | held up | 24 | 38 | +1.37 | +2.57 | -2.09 | -43.65 | -102.82 |
| MAXHEALTH | held up | 24 | 58 | +1.33 | +2.53 | -1.89 | -41.89 | -131.43 |
| M&M | held up | 25 | 52 | +1.00 | +2.25 | -3.60 | -38.35 | -103.63 |
| MARUTI | held up | 24 | 29 | +0.89 | +2.08 | -3.97 | -35.57 | -96.73 |
| TCS | only at low cost | 28 | 54 | +0.81 | +2.21 | -4.24 | -26.08 | -104.42 |
| COALINDIA | only at low cost | 22 | 41 | +0.41 | +1.51 | -2.09 | -36.73 | -110.15 |
| BHARTIARTL | only at low cost | 24 | 42 | -0.86 | +0.34 | -3.20 | -47.86 | -114.85 |
| INDIGO | only at low cost | 28 | 50 | -1.19 | +0.21 | -3.92 | -47.79 | -121.01 |
| HDFCBANK | lost money | 18 | 33 | -1.51 | -0.61 | -1.99 | -40.22 | -105.67 |
| GRASIM | lost money | 26 | 38 | -1.56 | -0.26 | -4.13 | -43.79 | -110.93 |
| BEL | lost money | 18 | 39 | -1.62 | -0.72 | -2.58 | -39.72 | -97.47 |
| TATACONSUM | lost money | 27 | 41 | -1.69 | -0.34 | -3.94 | -44.01 | -95.67 |
| LT | lost money | 19 | 42 | -1.73 | -0.78 | -3.02 | -48.40 | -109.89 |
| POWERGRID | lost money | 21 | 38 | -1.79 | -0.74 | -4.95 | -43.31 | -105.06 |
| INFY | lost money | 24 | 29 | -1.99 | -0.79 | -3.31 | -20.73 | -108.08 |
| ASIANPAINT | lost money | 25 | 32 | -2.04 | -0.79 | -3.41 | -39.04 | -80.92 |
| AXISBANK | lost money | 22 | 32 | -2.10 | -1.00 | -4.82 | -64.64 | -108.14 |
| SUNPHARMA | lost money | 20 | 40 | -2.13 | -1.13 | -2.75 | -68.68 | -107.25 |
| NESTLEIND | lost money | 33 | 39 | -2.36 | -0.71 | -3.99 | -59.54 | -105.07 |
| APOLLOHOSP | lost money | 18 | 39 | -2.39 | -1.49 | -2.05 | -54.32 | -102.39 |
| ITC | lost money | 25 | 40 | -2.45 | -1.20 | -5.17 | -41.91 | -108.28 |
| BAJAJFINSV | lost money | 23 | 39 | -2.87 | -1.72 | -3.42 | -56.88 | -101.80 |
| SHRIRAMFIN | lost money | 25 | 28 | -2.90 | -1.65 | -3.40 | -51.73 | -119.38 |
| TECHM | lost money | 24 | 38 | -3.56 | -2.36 | -4.42 | -28.94 | -104.01 |
| JIOFIN | lost money | 38 | 37 | -3.61 | -1.71 | -6.13 | -40.25 | -101.22 |
| CIPLA | lost money | 23 | 43 | -3.63 | -2.48 | -5.53 | -52.95 | -113.06 |
| BAJFINANCE | lost money | 19 | 37 | -4.19 | -3.24 | -5.16 | -32.63 | -127.26 |
| KOTAKBANK | lost money | 28 | 25 | -5.29 | -3.89 | -6.38 | -42.01 | -116.68 |
| SBILIFE | lost money | 27 | 41 | -6.31 | -4.96 | -8.11 | -28.44 | -119.69 |
| JSWSTEEL | lost money | 26 | 27 | -6.38 | -5.08 | -7.34 | -37.35 | -115.01 |
| NTPC | lost money | 22 | 32 | -6.56 | -5.46 | -6.12 | -33.79 | -108.86 |
| HDFCLIFE | lost money | 24 | 25 | -7.88 | -6.68 | -8.29 | -56.52 | -97.06 |

_Generated 2026-12-02T04:32:22+00:00 by scripts/srt_stock_research.py_
