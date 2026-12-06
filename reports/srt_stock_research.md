# SRT on NIFTY 50 stocks — 60-day test

50 stocks · 5-minute bars ≈ 2026-09-07 → 2026-12-04 · cost 0.10% per round trip (SRT rules unchanged from the NIFTY version; monthly expiry rule). **60 days is a thin sample** — it can rule a stock out but cannot prove one is good.

## All stocks (average per stock)

| System | Avg net % | Avg max drawdown % | Total trades | Stocks with profit |
|---|---|---|---|---|
| **SRT** | -0.38 | -3.55 | 1,199 | 21 / 50 |
| Heikin Ashi flip | -106.91 | -105.30 | 54,735 | 0 / 50 |
| Heikin Ashi 3-confirm | -41.33 | -41.44 | 24,036 | 0 / 50 |

SRT lost less than Heikin Ashi 3-confirm on **50 of 50** stocks.

Verdicts: held up 19 · only at low cost (0.05%) 9 · lost money 22 · too few trades (<5) 0

## Per stock

| Stock | Verdict | SRT trades | SRT win % | SRT net % | SRT net @0.05% | SRT max DD % | HA 3-confirm net % | HA flip net % |
|---|---|---|---|---|---|---|---|---|
| RELIANCE | held up | 33 | 52 | +8.10 | +9.75 | -2.18 | -46.27 | -101.78 |
| DRREDDY | held up | 18 | 67 | +7.88 | +8.78 | -1.12 | -44.11 | -93.82 |
| ETERNAL | held up | 21 | 57 | +6.66 | +7.71 | -2.82 | -14.85 | -107.18 |
| ADANIPORTS | held up | 27 | 52 | +5.65 | +7.00 | -1.75 | -41.09 | -109.91 |
| ICICIBANK | held up | 21 | 62 | +4.07 | +5.12 | -1.74 | -29.14 | -103.96 |
| ONGC | held up | 29 | 48 | +3.48 | +4.93 | -3.95 | -41.11 | -102.45 |
| TMPV | held up | 28 | 54 | +3.12 | +4.52 | -4.35 | -11.51 | -80.30 |
| EICHERMOT | held up | 22 | 32 | +3.10 | +4.20 | -1.73 | -39.95 | -101.55 |
| TRENT | held up | 19 | 47 | +2.89 | +3.84 | -1.57 | -32.23 | -103.56 |
| SBIN | held up | 24 | 54 | +2.79 | +3.99 | -3.31 | -36.03 | -108.64 |
| WIPRO | held up | 18 | 56 | +2.77 | +3.67 | -1.64 | -35.80 | -105.41 |
| HINDUNILVR | held up | 23 | 48 | +2.55 | +3.70 | -1.93 | -49.52 | -105.06 |
| TITAN | held up | 14 | 43 | +2.28 | +2.98 | -1.38 | -43.10 | -113.29 |
| M&M | held up | 25 | 52 | +1.76 | +3.01 | -3.60 | -37.97 | -98.78 |
| MAXHEALTH | held up | 22 | 59 | +1.64 | +2.74 | -1.89 | -37.61 | -139.34 |
| HCLTECH | held up | 32 | 44 | +1.60 | +3.20 | -4.40 | -25.96 | -95.14 |
| BAJAJ-AUTO | held up | 19 | 47 | +1.38 | +2.33 | -2.23 | -40.83 | -119.42 |
| HINDALCO | held up | 22 | 36 | +1.25 | +2.35 | -1.60 | -32.53 | -104.95 |
| TATASTEEL | held up | 21 | 52 | +1.06 | +2.12 | -2.61 | -53.59 | -105.32 |
| ULTRACEMCO | only at low cost | 26 | 38 | +0.32 | +1.62 | -2.09 | -42.48 | -102.35 |
| TCS | only at low cost | 27 | 52 | +0.25 | +1.60 | -4.24 | -27.33 | -102.88 |
| ADANIENT | only at low cost | 25 | 44 | -0.33 | +0.92 | -3.01 | -48.08 | -106.22 |
| MARUTI | only at low cost | 24 | 25 | -0.33 | +0.87 | -3.29 | -34.07 | -97.06 |
| GRASIM | only at low cost | 26 | 42 | -0.43 | +0.87 | -4.13 | -45.20 | -113.33 |
| TATACONSUM | only at low cost | 27 | 48 | -0.70 | +0.65 | -3.28 | -43.65 | -93.98 |
| COALINDIA | only at low cost | 25 | 40 | -0.90 | +0.35 | -2.09 | -37.53 | -114.51 |
| INDIGO | only at low cost | 28 | 50 | -1.19 | +0.21 | -3.92 | -50.69 | -124.36 |
| ITC | only at low cost | 26 | 46 | -1.23 | +0.07 | -5.17 | -40.43 | -106.39 |
| BHARTIARTL | lost money | 23 | 39 | -1.47 | -0.32 | -3.20 | -44.08 | -116.04 |
| SUNPHARMA | lost money | 20 | 45 | -1.54 | -0.54 | -2.75 | -66.83 | -104.07 |
| AXISBANK | lost money | 24 | 38 | -1.73 | -0.53 | -4.82 | -64.45 | -111.48 |
| POWERGRID | lost money | 21 | 38 | -1.79 | -0.74 | -4.95 | -42.82 | -108.27 |
| HDFCBANK | lost money | 19 | 32 | -1.91 | -0.96 | -2.15 | -44.80 | -109.93 |
| INFY | lost money | 26 | 31 | -1.93 | -0.63 | -3.09 | -21.20 | -100.56 |
| BEL | lost money | 18 | 39 | -2.05 | -1.15 | -3.34 | -42.64 | -99.29 |
| LT | lost money | 20 | 40 | -2.38 | -1.38 | -3.02 | -51.36 | -109.85 |
| JIOFIN | lost money | 36 | 39 | -2.40 | -0.60 | -6.13 | -42.86 | -104.39 |
| NESTLEIND | lost money | 32 | 41 | -2.43 | -0.83 | -2.96 | -56.34 | -102.99 |
| ASIANPAINT | lost money | 24 | 29 | -2.44 | -1.24 | -3.41 | -40.70 | -83.17 |
| BAJAJFINSV | lost money | 24 | 38 | -2.53 | -1.33 | -3.42 | -57.19 | -106.04 |
| APOLLOHOSP | lost money | 20 | 40 | -2.66 | -1.66 | -2.82 | -49.67 | -99.14 |
| TECHM | lost money | 24 | 33 | -2.98 | -1.78 | -4.42 | -32.48 | -104.03 |
| SHRIRAMFIN | lost money | 25 | 28 | -3.15 | -1.90 | -3.40 | -51.79 | -117.97 |
| BAJFINANCE | lost money | 22 | 36 | -4.90 | -3.80 | -4.76 | -35.43 | -131.58 |
| CIPLA | lost money | 23 | 39 | -5.27 | -4.12 | -6.14 | -56.22 | -116.60 |
| KOTAKBANK | lost money | 29 | 24 | -5.73 | -4.28 | -5.37 | -42.48 | -113.76 |
| NTPC | lost money | 22 | 32 | -6.23 | -5.13 | -6.33 | -32.05 | -109.28 |
| JSWSTEEL | lost money | 25 | 24 | -6.98 | -5.73 | -7.34 | -37.34 | -115.11 |
| SBILIFE | lost money | 27 | 41 | -7.05 | -5.70 | -8.47 | -33.08 | -120.17 |
| HDFCLIFE | lost money | 23 | 17 | -8.93 | -7.78 | -8.16 | -58.20 | -100.67 |

_Generated 2026-12-06T12:21:12+00:00 by scripts/srt_stock_research.py_
