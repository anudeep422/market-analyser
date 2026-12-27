# SRT on NIFTY 50 stocks — 60-day test

50 stocks · 5-minute bars ≈ 2026-09-28 → 2026-12-24 · cost 0.10% per round trip (SRT rules unchanged from the NIFTY version; monthly expiry rule). **60 days is a thin sample** — it can rule a stock out but cannot prove one is good.

## All stocks (average per stock)

| System | Avg net % | Avg max drawdown % | Total trades | Stocks with profit |
|---|---|---|---|---|
| **SRT** | -1.13 | -4.21 | 1,243 | 19 / 50 |
| Heikin Ashi flip | -107.64 | -106.38 | 55,078 | 0 / 50 |
| Heikin Ashi 3-confirm | -42.03 | -43.95 | 24,175 | 0 / 50 |

SRT lost less than Heikin Ashi 3-confirm on **50 of 50** stocks.

Verdicts: held up 16 · only at low cost (0.05%) 7 · lost money 27 · too few trades (<5) 0

## Per stock

| Stock | Verdict | SRT trades | SRT win % | SRT net % | SRT net @0.05% | SRT max DD % | HA 3-confirm net % | HA flip net % |
|---|---|---|---|---|---|---|---|---|
| ETERNAL | held up | 25 | 48 | +5.70 | +6.95 | -2.82 | -27.90 | -102.08 |
| ADANIPORTS | held up | 21 | 57 | +5.57 | +6.62 | -1.83 | -50.38 | -105.52 |
| DRREDDY | held up | 17 | 71 | +5.28 | +6.13 | -1.26 | -50.73 | -101.16 |
| WIPRO | held up | 16 | 69 | +4.35 | +5.15 | -1.53 | -34.13 | -105.78 |
| HINDUNILVR | held up | 21 | 57 | +4.04 | +5.09 | -2.40 | -53.23 | -108.86 |
| RELIANCE | held up | 36 | 47 | +3.69 | +5.49 | -4.73 | -43.89 | -105.81 |
| TITAN | held up | 14 | 57 | +3.33 | +4.03 | -0.86 | -35.08 | -113.66 |
| HCLTECH | held up | 32 | 41 | +2.90 | +4.50 | -4.40 | -6.12 | -93.14 |
| ICICIBANK | held up | 24 | 54 | +2.43 | +3.63 | -2.83 | -30.94 | -98.75 |
| COALINDIA | held up | 24 | 46 | +2.37 | +3.57 | -1.22 | -44.91 | -115.13 |
| SBIN | held up | 23 | 57 | +1.82 | +2.97 | -3.31 | -36.46 | -114.87 |
| ADANIENT | held up | 22 | 45 | +1.62 | +2.73 | -2.67 | -49.01 | -114.55 |
| EICHERMOT | held up | 22 | 32 | +1.54 | +2.64 | -4.58 | -50.26 | -108.34 |
| ONGC | held up | 33 | 48 | +1.26 | +2.91 | -4.84 | -36.20 | -102.61 |
| MAXHEALTH | held up | 21 | 62 | +1.12 | +2.17 | -2.01 | -42.20 | -131.46 |
| HINDALCO | held up | 23 | 30 | +0.85 | +2.00 | -3.00 | -43.83 | -113.28 |
| POWERGRID | only at low cost | 20 | 50 | +0.47 | +1.47 | -2.75 | -50.87 | -108.52 |
| ASIANPAINT | only at low cost | 24 | 33 | +0.28 | +1.48 | -4.05 | -37.78 | -85.08 |
| MARUTI | only at low cost | 22 | 32 | +0.22 | +1.32 | -3.71 | -36.34 | -99.95 |
| SHRIRAMFIN | only at low cost | 18 | 44 | -0.05 | +0.85 | -2.38 | -47.49 | -115.04 |
| TATACONSUM | only at low cost | 28 | 46 | -0.50 | +0.90 | -4.21 | -38.05 | -94.90 |
| BAJAJ-AUTO | only at low cost | 21 | 43 | -0.57 | +0.47 | -3.86 | -26.14 | -120.43 |
| BHARTIARTL | only at low cost | 29 | 41 | -1.05 | +0.40 | -3.54 | -32.42 | -102.92 |
| M&M | lost money | 26 | 42 | -1.75 | -0.45 | -2.94 | -41.35 | -95.38 |
| TRENT | lost money | 21 | 38 | -1.79 | -0.74 | -2.71 | -30.69 | -117.61 |
| NESTLEIND | lost money | 34 | 47 | -1.88 | -0.18 | -3.02 | -52.13 | -102.01 |
| INFY | lost money | 26 | 35 | -2.07 | -0.77 | -4.18 | -20.44 | -106.26 |
| JIOFIN | lost money | 31 | 39 | -2.11 | -0.56 | -6.13 | -47.09 | -107.76 |
| SUNPHARMA | lost money | 27 | 37 | -2.18 | -0.83 | -4.44 | -59.17 | -108.04 |
| KOTAKBANK | lost money | 32 | 34 | -2.34 | -0.74 | -5.23 | -40.60 | -119.86 |
| ULTRACEMCO | lost money | 27 | 30 | -2.52 | -1.17 | -4.91 | -39.38 | -101.97 |
| AXISBANK | lost money | 23 | 35 | -2.60 | -1.45 | -2.57 | -59.35 | -108.58 |
| TCS | lost money | 30 | 43 | -2.65 | -1.15 | -4.19 | -28.01 | -102.49 |
| INDIGO | lost money | 26 | 42 | -2.77 | -1.47 | -3.51 | -44.02 | -116.03 |
| LT | lost money | 21 | 38 | -2.85 | -1.80 | -3.74 | -48.39 | -106.02 |
| CIPLA | lost money | 22 | 41 | -3.09 | -1.99 | -5.96 | -61.39 | -114.20 |
| GRASIM | lost money | 29 | 38 | -3.10 | -1.65 | -3.79 | -45.75 | -107.19 |
| TECHM | lost money | 23 | 35 | -3.36 | -2.21 | -4.55 | -28.23 | -102.91 |
| TATASTEEL | lost money | 30 | 43 | -3.65 | -2.15 | -6.74 | -48.68 | -117.05 |
| BAJAJFINSV | lost money | 25 | 36 | -3.80 | -2.55 | -4.45 | -62.18 | -108.11 |
| BEL | lost money | 22 | 27 | -4.06 | -2.96 | -8.28 | -48.02 | -107.10 |
| HDFCBANK | lost money | 20 | 25 | -4.28 | -3.28 | -4.86 | -51.80 | -118.91 |
| BAJFINANCE | lost money | 27 | 41 | -4.53 | -3.18 | -3.30 | -37.34 | -125.00 |
| TMPV | lost money | 23 | 39 | -4.61 | -3.46 | -7.37 | -26.27 | -81.73 |
| APOLLOHOSP | lost money | 29 | 38 | -4.74 | -3.29 | -6.41 | -60.32 | -113.56 |
| ITC | lost money | 31 | 35 | -5.99 | -4.44 | -6.97 | -25.04 | -87.55 |
| NTPC | lost money | 20 | 30 | -6.16 | -5.16 | -6.14 | -33.92 | -95.31 |
| HDFCLIFE | lost money | 25 | 20 | -7.90 | -6.65 | -7.98 | -69.02 | -114.83 |
| SBILIFE | lost money | 29 | 41 | -7.97 | -6.52 | -8.04 | -43.07 | -117.51 |
| JSWSTEEL | lost money | 28 | 25 | -8.47 | -7.08 | -9.28 | -45.74 | -117.17 |

_Generated 2026-12-27T10:37:35+00:00 by scripts/srt_stock_research.py_
