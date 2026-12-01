# SRT on NIFTY 50 stocks — 60-day test

50 stocks · 5-minute bars ≈ 2026-09-01 → 2026-11-30 · cost 0.10% per round trip (SRT rules unchanged from the NIFTY version; monthly expiry rule). **60 days is a thin sample** — it can rule a stock out but cannot prove one is good.

## All stocks (average per stock)

| System | Avg net % | Avg max drawdown % | Total trades | Stocks with profit |
|---|---|---|---|---|
| **SRT** | -0.19 | -3.54 | 1,177 | 23 / 50 |
| Heikin Ashi flip | -107.96 | -106.35 | 54,832 | 0 / 50 |
| Heikin Ashi 3-confirm | -41.90 | -42.53 | 24,046 | 0 / 50 |

SRT lost less than Heikin Ashi 3-confirm on **50 of 50** stocks.

Verdicts: held up 21 · only at low cost (0.05%) 6 · lost money 23 · too few trades (<5) 0

## Per stock

| Stock | Verdict | SRT trades | SRT win % | SRT net % | SRT net @0.05% | SRT max DD % | HA 3-confirm net % | HA flip net % |
|---|---|---|---|---|---|---|---|---|
| RELIANCE | held up | 31 | 48 | +7.96 | +9.51 | -2.18 | -42.05 | -101.07 |
| ETERNAL | held up | 21 | 57 | +6.98 | +8.03 | -2.82 | -18.96 | -104.44 |
| DRREDDY | held up | 18 | 61 | +6.61 | +7.51 | -1.12 | -46.19 | -94.93 |
| ADANIPORTS | held up | 27 | 52 | +5.72 | +7.08 | -1.75 | -37.87 | -100.19 |
| ICICIBANK | held up | 20 | 65 | +4.82 | +5.82 | -0.85 | -34.40 | -101.19 |
| ONGC | held up | 31 | 48 | +4.33 | +5.88 | -3.07 | -46.98 | -106.35 |
| TMPV | held up | 27 | 52 | +3.79 | +5.14 | -3.70 | -14.71 | -85.61 |
| EICHERMOT | held up | 21 | 33 | +3.33 | +4.38 | -1.21 | -38.70 | -96.92 |
| TITAN | held up | 14 | 50 | +3.30 | +4.00 | -1.73 | -43.26 | -106.92 |
| TRENT | held up | 19 | 53 | +3.00 | +3.95 | -1.57 | -39.10 | -113.20 |
| HINDUNILVR | held up | 21 | 48 | +2.29 | +3.34 | -2.09 | -51.02 | -108.36 |
| HCLTECH | held up | 32 | 44 | +2.24 | +3.84 | -4.40 | -29.64 | -101.12 |
| BAJAJ-AUTO | held up | 19 | 53 | +2.21 | +3.16 | -1.49 | -34.54 | -120.83 |
| TATASTEEL | held up | 17 | 59 | +2.18 | +3.03 | -1.70 | -48.72 | -102.26 |
| SBIN | held up | 23 | 52 | +1.96 | +3.11 | -3.31 | -36.93 | -107.77 |
| WIPRO | held up | 16 | 50 | +1.82 | +2.62 | -1.64 | -33.64 | -105.97 |
| HINDALCO | held up | 23 | 39 | +1.81 | +2.96 | -1.94 | -29.69 | -103.33 |
| ULTRACEMCO | held up | 25 | 40 | +1.80 | +3.05 | -2.09 | -43.17 | -104.80 |
| ADANIENT | held up | 24 | 50 | +1.49 | +2.69 | -3.54 | -44.88 | -103.46 |
| MAXHEALTH | held up | 23 | 57 | +1.01 | +2.16 | -1.89 | -42.78 | -137.41 |
| MARUTI | held up | 24 | 29 | +0.89 | +2.08 | -3.97 | -33.45 | -99.59 |
| TCS | only at low cost | 28 | 54 | +0.81 | +2.21 | -4.24 | -30.83 | -112.03 |
| COALINDIA | only at low cost | 23 | 39 | +0.26 | +1.41 | -2.88 | -37.05 | -110.70 |
| M&M | only at low cost | 24 | 50 | -0.58 | +0.61 | -3.60 | -39.66 | -107.05 |
| INDIGO | only at low cost | 29 | 52 | -0.64 | +0.81 | -3.92 | -53.38 | -125.64 |
| BHARTIARTL | only at low cost | 24 | 42 | -0.86 | +0.34 | -3.20 | -45.36 | -118.49 |
| TATACONSUM | only at low cost | 28 | 43 | -0.87 | +0.53 | -4.09 | -47.31 | -100.06 |
| BEL | lost money | 18 | 44 | -1.35 | -0.45 | -2.58 | -45.32 | -100.77 |
| HDFCBANK | lost money | 18 | 33 | -1.51 | -0.61 | -1.99 | -39.97 | -105.67 |
| GRASIM | lost money | 26 | 38 | -1.56 | -0.26 | -4.13 | -41.26 | -113.98 |
| LT | lost money | 19 | 42 | -1.73 | -0.78 | -3.02 | -47.74 | -106.55 |
| POWERGRID | lost money | 21 | 38 | -1.79 | -0.74 | -4.95 | -43.46 | -113.30 |
| SHRIRAMFIN | lost money | 23 | 30 | -1.82 | -0.67 | -2.40 | -53.96 | -122.14 |
| APOLLOHOSP | lost money | 17 | 41 | -1.89 | -1.04 | -2.05 | -56.78 | -104.86 |
| NESTLEIND | lost money | 31 | 39 | -1.92 | -0.37 | -3.99 | -57.45 | -108.05 |
| INFY | lost money | 24 | 29 | -1.99 | -0.79 | -3.31 | -23.67 | -112.58 |
| ASIANPAINT | lost money | 25 | 32 | -2.04 | -0.79 | -3.41 | -39.42 | -83.35 |
| AXISBANK | lost money | 22 | 32 | -2.10 | -1.00 | -4.82 | -64.51 | -107.14 |
| SUNPHARMA | lost money | 20 | 40 | -2.13 | -1.13 | -2.75 | -68.53 | -109.24 |
| ITC | lost money | 25 | 40 | -2.45 | -1.20 | -5.17 | -45.03 | -110.63 |
| BAJAJFINSV | lost money | 23 | 39 | -2.87 | -1.72 | -3.42 | -55.17 | -102.31 |
| CIPLA | lost money | 21 | 43 | -2.87 | -1.82 | -4.86 | -52.96 | -116.14 |
| TECHM | lost money | 24 | 38 | -3.56 | -2.36 | -4.42 | -37.12 | -107.36 |
| JIOFIN | lost money | 37 | 35 | -3.63 | -1.78 | -6.13 | -40.53 | -101.73 |
| BAJFINANCE | lost money | 18 | 39 | -3.77 | -2.87 | -5.92 | -33.85 | -126.40 |
| SBILIFE | lost money | 27 | 41 | -6.31 | -4.96 | -8.11 | -30.92 | -121.89 |
| KOTAKBANK | lost money | 29 | 21 | -6.57 | -5.12 | -6.38 | -44.92 | -119.24 |
| NTPC | lost money | 24 | 33 | -6.92 | -5.72 | -6.56 | -39.59 | -113.54 |
| JSWSTEEL | lost money | 27 | 26 | -6.93 | -5.58 | -7.34 | -37.09 | -116.90 |
| HDFCLIFE | lost money | 26 | 23 | -9.53 | -8.23 | -9.19 | -51.32 | -94.45 |

_Generated 2026-12-01T03:31:05+00:00 by scripts/srt_stock_research.py_
