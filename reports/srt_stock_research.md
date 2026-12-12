# SRT on NIFTY 50 stocks — 60-day test

50 stocks · 5-minute bars ≈ 2026-09-15 → 2026-12-11 · cost 0.10% per round trip (SRT rules unchanged from the NIFTY version; monthly expiry rule). **60 days is a thin sample** — it can rule a stock out but cannot prove one is good.

## All stocks (average per stock)

| System | Avg net % | Avg max drawdown % | Total trades | Stocks with profit |
|---|---|---|---|---|
| **SRT** | -0.63 | -3.86 | 1,188 | 21 / 50 |
| Heikin Ashi flip | -107.39 | -106.07 | 54,843 | 0 / 50 |
| Heikin Ashi 3-confirm | -41.07 | -42.12 | 24,020 | 0 / 50 |

SRT lost less than Heikin Ashi 3-confirm on **50 of 50** stocks.

Verdicts: held up 17 · only at low cost (0.05%) 13 · lost money 20 · too few trades (<5) 0

## Per stock

| Stock | Verdict | SRT trades | SRT win % | SRT net % | SRT net @0.05% | SRT max DD % | HA 3-confirm net % | HA flip net % |
|---|---|---|---|---|---|---|---|---|
| ETERNAL | held up | 21 | 57 | +7.27 | +8.32 | -2.82 | -13.89 | -99.90 |
| DRREDDY | held up | 17 | 71 | +6.97 | +7.82 | -1.12 | -40.15 | -96.79 |
| ADANIPORTS | held up | 24 | 58 | +6.37 | +7.57 | -1.75 | -46.09 | -104.42 |
| RELIANCE | held up | 34 | 53 | +6.26 | +7.96 | -3.05 | -42.98 | -99.03 |
| TITAN | held up | 13 | 54 | +3.25 | +3.90 | -0.90 | -39.01 | -112.71 |
| WIPRO | held up | 17 | 59 | +2.91 | +3.76 | -1.33 | -36.09 | -102.14 |
| HCLTECH | held up | 30 | 43 | +2.88 | +4.38 | -4.40 | -12.35 | -94.78 |
| ICICIBANK | held up | 23 | 52 | +2.75 | +3.90 | -1.89 | -29.09 | -104.82 |
| HINDALCO | held up | 21 | 43 | +2.64 | +3.69 | -2.49 | -38.61 | -111.22 |
| SBIN | held up | 24 | 58 | +2.49 | +3.69 | -3.31 | -38.84 | -108.54 |
| TMPV | held up | 26 | 46 | +2.14 | +3.44 | -6.16 | -17.46 | -80.56 |
| HINDUNILVR | held up | 22 | 45 | +1.73 | +2.83 | -2.40 | -48.00 | -114.44 |
| COALINDIA | held up | 23 | 43 | +1.42 | +2.57 | -1.22 | -44.98 | -119.04 |
| TATASTEEL | held up | 22 | 55 | +1.24 | +2.34 | -2.61 | -53.62 | -111.35 |
| TRENT | held up | 21 | 38 | +1.17 | +2.22 | -1.64 | -31.91 | -114.00 |
| ONGC | held up | 29 | 48 | +1.10 | +2.55 | -4.63 | -41.05 | -104.34 |
| MAXHEALTH | held up | 21 | 57 | +0.90 | +1.95 | -1.89 | -40.98 | -139.22 |
| M&M | only at low cost | 26 | 46 | +0.49 | +1.79 | -3.60 | -34.69 | -98.88 |
| BAJAJ-AUTO | only at low cost | 20 | 45 | +0.44 | +1.44 | -3.31 | -33.21 | -118.32 |
| ADANIENT | only at low cost | 23 | 48 | +0.43 | +1.58 | -2.67 | -50.42 | -105.30 |
| EICHERMOT | only at low cost | 24 | 25 | +0.10 | +1.30 | -4.58 | -44.31 | -103.54 |
| POWERGRID | only at low cost | 17 | 41 | -0.21 | +0.64 | -3.31 | -47.16 | -114.43 |
| INDIGO | only at low cost | 27 | 52 | -0.42 | +0.93 | -3.92 | -48.84 | -125.47 |
| MARUTI | only at low cost | 22 | 27 | -0.45 | +0.65 | -2.87 | -31.66 | -92.42 |
| LT | only at low cost | 19 | 53 | -0.49 | +0.46 | -3.02 | -52.87 | -109.69 |
| NESTLEIND | only at low cost | 28 | 50 | -0.64 | +0.76 | -2.96 | -53.74 | -103.78 |
| TCS | only at low cost | 30 | 50 | -0.76 | +0.74 | -4.24 | -26.57 | -100.16 |
| TECHM | only at low cost | 22 | 41 | -0.81 | +0.29 | -4.42 | -30.15 | -102.92 |
| BHARTIARTL | only at low cost | 25 | 40 | -1.01 | +0.24 | -3.20 | -41.62 | -112.63 |
| GRASIM | only at low cost | 28 | 39 | -1.26 | +0.14 | -4.13 | -37.47 | -113.55 |
| SHRIRAMFIN | lost money | 21 | 33 | -1.30 | -0.25 | -3.40 | -52.63 | -112.42 |
| ASIANPAINT | lost money | 24 | 29 | -1.63 | -0.43 | -4.05 | -33.96 | -85.51 |
| TATACONSUM | lost money | 28 | 43 | -2.00 | -0.60 | -3.45 | -44.54 | -93.00 |
| AXISBANK | lost money | 22 | 36 | -2.07 | -0.97 | -4.82 | -61.95 | -109.91 |
| BAJAJFINSV | lost money | 22 | 41 | -2.12 | -1.02 | -3.47 | -57.85 | -102.90 |
| INFY | lost money | 26 | 31 | -2.53 | -1.23 | -2.61 | -23.71 | -106.46 |
| ULTRACEMCO | lost money | 27 | 26 | -2.57 | -1.22 | -4.25 | -37.68 | -100.68 |
| ITC | lost money | 28 | 43 | -2.82 | -1.42 | -5.17 | -34.67 | -104.14 |
| APOLLOHOSP | lost money | 24 | 38 | -3.11 | -1.91 | -4.09 | -52.60 | -104.41 |
| HDFCBANK | lost money | 20 | 25 | -3.26 | -2.26 | -3.89 | -48.98 | -114.70 |
| JIOFIN | lost money | 34 | 38 | -3.27 | -1.57 | -6.13 | -45.39 | -103.04 |
| BAJFINANCE | lost money | 20 | 45 | -3.50 | -2.50 | -4.48 | -36.23 | -124.19 |
| KOTAKBANK | lost money | 29 | 31 | -4.21 | -2.76 | -5.23 | -38.23 | -119.01 |
| SUNPHARMA | lost money | 24 | 33 | -4.32 | -3.12 | -4.44 | -64.17 | -100.25 |
| BEL | lost money | 19 | 26 | -5.19 | -4.24 | -5.98 | -45.41 | -103.11 |
| JSWSTEEL | lost money | 27 | 30 | -6.04 | -4.68 | -7.74 | -44.78 | -117.33 |
| NTPC | lost money | 21 | 29 | -6.29 | -5.24 | -6.14 | -32.17 | -102.47 |
| CIPLA | lost money | 22 | 32 | -7.06 | -5.96 | -6.80 | -55.48 | -120.40 |
| SBILIFE | lost money | 26 | 38 | -8.02 | -6.72 | -8.47 | -37.46 | -123.12 |
| HDFCLIFE | lost money | 25 | 20 | -9.25 | -8.00 | -8.48 | -57.71 | -104.03 |

_Generated 2026-12-12T21:33:10+00:00 by scripts/srt_stock_research.py_
