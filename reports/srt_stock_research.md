# SRT on NIFTY 50 stocks — 60-day test

50 stocks · 5-minute bars ≈ 2026-09-07 → 2026-12-04 · cost 0.10% per round trip (SRT rules unchanged from the NIFTY version; monthly expiry rule). **60 days is a thin sample** — it can rule a stock out but cannot prove one is good.

## All stocks (average per stock)

| System | Avg net % | Avg max drawdown % | Total trades | Stocks with profit |
|---|---|---|---|---|
| **SRT** | -0.44 | -3.58 | 1,199 | 21 / 50 |
| Heikin Ashi flip | -106.95 | -105.37 | 54,739 | 0 / 50 |
| Heikin Ashi 3-confirm | -41.25 | -41.36 | 24,032 | 0 / 50 |

SRT lost less than Heikin Ashi 3-confirm on **50 of 50** stocks.

Verdicts: held up 19 · only at low cost (0.05%) 7 · lost money 24 · too few trades (<5) 0

## Per stock

| Stock | Verdict | SRT trades | SRT win % | SRT net % | SRT net @0.05% | SRT max DD % | HA 3-confirm net % | HA flip net % |
|---|---|---|---|---|---|---|---|---|
| RELIANCE | held up | 33 | 52 | +8.18 | +9.83 | -2.18 | -46.18 | -100.36 |
| DRREDDY | held up | 18 | 67 | +7.88 | +8.78 | -1.12 | -44.03 | -93.27 |
| ETERNAL | held up | 21 | 57 | +6.66 | +7.71 | -2.82 | -14.92 | -107.06 |
| ADANIPORTS | held up | 27 | 52 | +5.63 | +6.98 | -1.75 | -41.17 | -104.14 |
| ICICIBANK | held up | 21 | 62 | +4.07 | +5.12 | -1.74 | -28.77 | -104.07 |
| ONGC | held up | 29 | 48 | +3.92 | +5.37 | -3.95 | -42.47 | -103.78 |
| TMPV | held up | 28 | 54 | +3.50 | +4.90 | -4.35 | -11.93 | -79.74 |
| TRENT | held up | 19 | 47 | +2.89 | +3.84 | -1.57 | -31.33 | -102.95 |
| WIPRO | held up | 18 | 56 | +2.77 | +3.67 | -1.64 | -36.16 | -104.16 |
| EICHERMOT | held up | 22 | 32 | +2.60 | +3.70 | -1.73 | -40.47 | -100.36 |
| SBIN | held up | 24 | 54 | +2.43 | +3.63 | -3.31 | -35.85 | -108.02 |
| TITAN | held up | 14 | 43 | +2.28 | +2.98 | -1.38 | -43.35 | -113.92 |
| HINDUNILVR | held up | 23 | 43 | +2.23 | +3.38 | -2.09 | -48.48 | -105.37 |
| HCLTECH | held up | 32 | 44 | +2.12 | +3.72 | -4.40 | -25.93 | -94.30 |
| MAXHEALTH | held up | 22 | 59 | +1.58 | +2.68 | -1.89 | -37.61 | -139.34 |
| M&M | held up | 25 | 52 | +1.51 | +2.76 | -3.60 | -37.97 | -98.01 |
| BAJAJ-AUTO | held up | 19 | 47 | +1.38 | +2.33 | -2.23 | -40.68 | -118.98 |
| HINDALCO | held up | 22 | 36 | +1.31 | +2.41 | -1.60 | -32.77 | -105.08 |
| TATASTEEL | held up | 21 | 52 | +0.98 | +2.04 | -2.61 | -54.44 | -106.44 |
| ULTRACEMCO | only at low cost | 26 | 35 | +0.50 | +1.80 | -2.09 | -39.77 | -102.39 |
| TCS | only at low cost | 27 | 52 | +0.17 | +1.52 | -4.24 | -27.33 | -104.11 |
| ADANIENT | only at low cost | 25 | 44 | -0.36 | +0.89 | -3.05 | -48.48 | -106.11 |
| GRASIM | only at low cost | 26 | 42 | -0.43 | +0.87 | -4.13 | -45.42 | -112.91 |
| MARUTI | only at low cost | 24 | 25 | -0.47 | +0.73 | -3.44 | -32.87 | -97.42 |
| COALINDIA | only at low cost | 25 | 40 | -0.90 | +0.35 | -2.09 | -37.53 | -114.66 |
| INDIGO | only at low cost | 28 | 50 | -1.19 | +0.21 | -3.92 | -49.73 | -124.47 |
| TATACONSUM | lost money | 27 | 44 | -1.37 | -0.02 | -3.28 | -44.05 | -94.38 |
| BHARTIARTL | lost money | 23 | 39 | -1.47 | -0.32 | -3.20 | -43.97 | -116.59 |
| SUNPHARMA | lost money | 20 | 45 | -1.54 | -0.54 | -2.75 | -66.82 | -105.79 |
| POWERGRID | lost money | 21 | 38 | -1.79 | -0.74 | -4.95 | -41.16 | -108.89 |
| BEL | lost money | 18 | 39 | -1.90 | -1.00 | -3.34 | -40.45 | -98.55 |
| HDFCBANK | lost money | 19 | 32 | -1.99 | -1.04 | -2.24 | -44.49 | -110.02 |
| ITC | lost money | 26 | 42 | -2.10 | -0.80 | -5.17 | -40.11 | -106.72 |
| AXISBANK | lost money | 24 | 33 | -2.14 | -0.94 | -4.82 | -64.92 | -112.18 |
| INFY | lost money | 26 | 31 | -2.16 | -0.86 | -3.31 | -21.61 | -108.34 |
| APOLLOHOSP | lost money | 20 | 40 | -2.19 | -1.20 | -2.82 | -49.53 | -98.96 |
| JIOFIN | lost money | 36 | 39 | -2.36 | -0.56 | -6.13 | -42.38 | -104.17 |
| LT | lost money | 20 | 40 | -2.38 | -1.38 | -3.02 | -51.36 | -110.50 |
| NESTLEIND | lost money | 32 | 41 | -2.43 | -0.83 | -2.96 | -57.10 | -101.98 |
| ASIANPAINT | lost money | 24 | 29 | -2.44 | -1.24 | -3.41 | -40.39 | -82.20 |
| BAJAJFINSV | lost money | 24 | 38 | -3.08 | -1.88 | -3.42 | -57.19 | -106.09 |
| SHRIRAMFIN | lost money | 25 | 28 | -3.14 | -1.89 | -3.40 | -52.08 | -117.03 |
| TECHM | lost money | 24 | 33 | -3.66 | -2.46 | -4.42 | -31.89 | -104.57 |
| CIPLA | lost money | 23 | 39 | -4.75 | -3.60 | -6.14 | -57.14 | -117.52 |
| BAJFINANCE | lost money | 22 | 36 | -5.42 | -4.32 | -5.29 | -36.19 | -131.46 |
| KOTAKBANK | lost money | 29 | 24 | -5.96 | -4.50 | -5.60 | -41.14 | -112.90 |
| NTPC | lost money | 22 | 32 | -6.23 | -5.13 | -6.33 | -33.06 | -110.09 |
| JSWSTEEL | lost money | 25 | 24 | -6.98 | -5.73 | -7.34 | -38.27 | -116.22 |
| SBILIFE | lost money | 27 | 41 | -7.05 | -5.70 | -8.47 | -32.96 | -119.67 |
| HDFCLIFE | lost money | 23 | 17 | -8.93 | -7.78 | -8.16 | -58.38 | -101.46 |

_Generated 2026-12-06T01:36:44+00:00 by scripts/srt_stock_research.py_
