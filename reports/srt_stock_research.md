# SRT on NIFTY 50 stocks — 60-day test

50 stocks · 5-minute bars ≈ 2026-09-22 → 2026-12-18 · cost 0.10% per round trip (SRT rules unchanged from the NIFTY version; monthly expiry rule). **60 days is a thin sample** — it can rule a stock out but cannot prove one is good.

## All stocks (average per stock)

| System | Avg net % | Avg max drawdown % | Total trades | Stocks with profit |
|---|---|---|---|---|
| **SRT** | -1.15 | -4.04 | 1,234 | 18 / 50 |
| Heikin Ashi flip | -107.80 | -105.98 | 54,967 | 0 / 50 |
| Heikin Ashi 3-confirm | -42.75 | -43.07 | 24,154 | 0 / 50 |

SRT lost less than Heikin Ashi 3-confirm on **50 of 50** stocks.

Verdicts: held up 17 · only at low cost (0.05%) 8 · lost money 25 · too few trades (<5) 0

## Per stock

| Stock | Verdict | SRT trades | SRT win % | SRT net % | SRT net @0.05% | SRT max DD % | HA 3-confirm net % | HA flip net % |
|---|---|---|---|---|---|---|---|---|
| DRREDDY | held up | 17 | 71 | +6.43 | +7.28 | -0.84 | -53.79 | -98.90 |
| RELIANCE | held up | 35 | 51 | +6.30 | +8.05 | -3.33 | -42.40 | -105.17 |
| ADANIPORTS | held up | 23 | 52 | +4.23 | +5.38 | -1.45 | -47.97 | -106.02 |
| ETERNAL | held up | 24 | 50 | +4.12 | +5.32 | -2.82 | -27.20 | -102.61 |
| TITAN | held up | 15 | 53 | +3.29 | +4.04 | -0.90 | -36.67 | -109.77 |
| HINDUNILVR | held up | 22 | 50 | +3.06 | +4.16 | -2.40 | -52.30 | -110.31 |
| SBIN | held up | 26 | 58 | +2.67 | +3.97 | -3.31 | -39.87 | -111.37 |
| ICICIBANK | held up | 23 | 57 | +2.61 | +3.76 | -2.46 | -31.70 | -103.31 |
| WIPRO | held up | 17 | 59 | +2.06 | +2.91 | -0.79 | -36.82 | -104.66 |
| ONGC | held up | 32 | 50 | +1.79 | +3.39 | -4.84 | -37.89 | -103.44 |
| EICHERMOT | held up | 22 | 32 | +1.55 | +2.65 | -4.58 | -51.05 | -102.45 |
| HCLTECH | held up | 31 | 42 | +1.54 | +3.09 | -4.40 | -10.97 | -91.40 |
| ADANIENT | held up | 24 | 50 | +1.23 | +2.42 | -2.67 | -51.76 | -111.57 |
| BAJAJ-AUTO | held up | 21 | 48 | +1.12 | +2.17 | -3.31 | -28.29 | -115.38 |
| HINDALCO | held up | 23 | 30 | +1.09 | +2.24 | -2.49 | -40.87 | -113.07 |
| COALINDIA | held up | 25 | 40 | +0.98 | +2.23 | -1.22 | -45.11 | -115.56 |
| POWERGRID | held up | 18 | 50 | +0.69 | +1.59 | -2.75 | -49.78 | -104.04 |
| TRENT | only at low cost | 22 | 41 | +0.33 | +1.43 | -2.71 | -28.98 | -109.20 |
| BHARTIARTL | only at low cost | 25 | 44 | -0.26 | +0.99 | -3.20 | -35.74 | -107.74 |
| MARUTI | only at low cost | 23 | 30 | -0.31 | +0.84 | -3.21 | -38.86 | -94.07 |
| NESTLEIND | only at low cost | 30 | 50 | -0.59 | +0.91 | -3.02 | -53.88 | -106.37 |
| SHRIRAMFIN | only at low cost | 18 | 44 | -0.68 | +0.22 | -2.48 | -55.00 | -115.15 |
| ASIANPAINT | only at low cost | 25 | 32 | -0.91 | +0.34 | -4.05 | -39.39 | -86.63 |
| MAXHEALTH | only at low cost | 22 | 55 | -1.06 | +0.04 | -2.01 | -42.11 | -136.80 |
| M&M | only at low cost | 26 | 46 | -1.28 | +0.01 | -3.03 | -39.00 | -93.89 |
| TATACONSUM | lost money | 27 | 44 | -1.47 | -0.12 | -4.21 | -46.01 | -100.40 |
| SUNPHARMA | lost money | 24 | 38 | -1.50 | -0.30 | -4.44 | -61.33 | -104.69 |
| LT | lost money | 19 | 42 | -1.64 | -0.69 | -3.02 | -51.55 | -106.65 |
| KOTAKBANK | lost money | 29 | 38 | -1.67 | -0.22 | -5.23 | -40.17 | -121.96 |
| INDIGO | lost money | 27 | 44 | -2.23 | -0.88 | -3.92 | -45.50 | -118.76 |
| AXISBANK | lost money | 22 | 36 | -2.34 | -1.24 | -3.52 | -60.87 | -110.39 |
| TECHM | lost money | 21 | 33 | -2.44 | -1.39 | -4.42 | -32.89 | -114.70 |
| ULTRACEMCO | lost money | 27 | 30 | -2.52 | -1.17 | -4.91 | -46.49 | -103.87 |
| TATASTEEL | lost money | 26 | 42 | -2.61 | -1.31 | -5.69 | -49.09 | -116.56 |
| TMPV | lost money | 25 | 44 | -2.66 | -1.41 | -6.54 | -26.13 | -81.33 |
| TCS | lost money | 31 | 45 | -2.69 | -1.14 | -4.24 | -29.88 | -104.61 |
| INFY | lost money | 26 | 31 | -3.00 | -1.70 | -3.29 | -20.80 | -109.64 |
| HDFCBANK | lost money | 21 | 29 | -3.06 | -2.01 | -3.89 | -48.79 | -114.19 |
| GRASIM | lost money | 29 | 38 | -3.14 | -1.69 | -3.64 | -41.87 | -107.49 |
| CIPLA | lost money | 23 | 39 | -3.16 | -2.01 | -6.21 | -61.61 | -115.27 |
| JIOFIN | lost money | 33 | 39 | -3.50 | -1.85 | -6.13 | -46.89 | -108.89 |
| BAJFINANCE | lost money | 23 | 43 | -3.99 | -2.84 | -3.25 | -32.45 | -125.64 |
| APOLLOHOSP | lost money | 27 | 37 | -4.15 | -2.80 | -6.19 | -55.91 | -110.29 |
| BAJAJFINSV | lost money | 25 | 36 | -4.45 | -3.20 | -5.28 | -62.86 | -107.96 |
| ITC | lost money | 29 | 38 | -5.35 | -3.90 | -6.03 | -27.12 | -95.82 |
| BEL | lost money | 22 | 23 | -6.63 | -5.53 | -7.90 | -52.42 | -107.37 |
| NTPC | lost money | 24 | 29 | -7.25 | -6.05 | -6.24 | -31.55 | -99.51 |
| SBILIFE | lost money | 29 | 41 | -8.38 | -6.93 | -9.10 | -41.83 | -117.27 |
| JSWSTEEL | lost money | 30 | 27 | -8.46 | -6.96 | -9.28 | -44.86 | -116.51 |
| HDFCLIFE | lost money | 26 | 19 | -9.29 | -7.99 | -7.28 | -61.25 | -111.54 |

_Generated 2026-12-20T09:39:10+00:00 by scripts/srt_stock_research.py_
