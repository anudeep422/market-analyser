# Mean reversion (Connors RSI(2) / IBS) — research report

Generated 2026-11-29T03:57+00:00 UTC · 108 NSE stocks · daily data · long only · costs 0.3% per round trip.

Settings chosen on signals before 2021-01-01 (best total profit among 24), judged on signals after.

**Chosen:** RSI(2)<10 · exit RSI(2)>70 · no stop

## Result

- **2021 onwards (real test):** 4454 trades · **win 64%** · avg +0.34% (wins +2.49%, losses -3.41%) · PF 1.27
- Before 2021 (tuning): 5310 trades · **win 65%** · avg +0.38% (wins +2.66%, losses -3.81%) · PF 1.29
- **₹1 lakh account, 10 positions at a time, 2021 onwards:** ₹112,008 (1.9% a year, worst fall -30.8%) · NIFTY 10.7% a year

## 2021 onwards by year

| Year | Result |
|---|---|
| 2021 | 1007 trades · **win 64%** · avg +0.51% (wins +2.85%, losses -3.69%) · PF 1.38 |
| 2022 | 615 trades · **win 57%** · avg -0.03% (wins +2.74%, losses -3.71%) · PF 0.98 |
| 2023 | 740 trades · **win 66%** · avg +0.40% (wins +2.08%, losses -2.85%) · PF 1.41 |
| 2024 | 967 trades · **win 65%** · avg +0.64% (wins +2.73%, losses -3.23%) · PF 1.56 |
| 2025 | 674 trades · **win 67%** · avg +0.42% (wins +2.03%, losses -2.89%) · PF 1.45 |
| 2026 | 451 trades · **win 59%** · avg -0.41% (wins +2.22%, losses -4.14%) · PF 0.76 |

## Every setting tried

| Setting | Before 2021 | 2021 onwards |
|---|---|---|
| RSI(2)<10 · exit above 5-day avg · no stop · NIFTY filter | 4629 trades · **win 63%** · avg +0.30% (wins +2.28%, losses -3.04%) · PF 1.27 | 3994 trades · **win 63%** · avg +0.30% (wins +2.11%, losses -2.73%) · PF 1.29 |
| RSI(2)<10 · exit above 5-day avg · no stop | 5572 trades · **win 63%** · avg +0.25% (wins +2.32%, losses -3.30%) · PF 1.20 | 4685 trades · **win 62%** · avg +0.22% (wins +2.11%, losses -2.84%) · PF 1.21 |
| RSI(2)<10 · exit above 5-day avg · stop 3×ATR · NIFTY filter | 4783 trades · **win 63%** · avg +0.18% (wins +2.32%, losses -3.40%) · PF 1.14 | 4148 trades · **win 63%** · avg +0.24% (wins +2.16%, losses -3.01%) · PF 1.21 |
| RSI(2)<10 · exit above 5-day avg · stop 3×ATR | 5769 trades · **win 63%** · avg +0.17% (wins +2.36%, losses -3.55%) · PF 1.13 | 4873 trades · **win 62%** · avg +0.15% (wins +2.14%, losses -3.12%) · PF 1.13 |
| RSI(2)<10 · exit RSI(2)>70 · no stop · NIFTY filter | 4419 trades · **win 65%** · avg +0.43% (wins +2.62%, losses -3.58%) · PF 1.34 | 3793 trades · **win 64%** · avg +0.43% (wins +2.48%, losses -3.25%) · PF 1.37 |
| RSI(2)<10 · exit RSI(2)>70 · no stop | 5310 trades · **win 65%** · avg +0.38% (wins +2.66%, losses -3.81%) · PF 1.29 | 4454 trades · **win 64%** · avg +0.34% (wins +2.49%, losses -3.41%) · PF 1.27 |
| RSI(2)<10 · exit RSI(2)>70 · stop 3×ATR · NIFTY filter | 4583 trades · **win 64%** · avg +0.28% (wins +2.67%, losses -4.03%) · PF 1.20 | 3961 trades · **win 64%** · avg +0.35% (wins +2.54%, losses -3.61%) · PF 1.27 |
| RSI(2)<10 · exit RSI(2)>70 · stop 3×ATR | 5526 trades · **win 64%** · avg +0.26% (wins +2.72%, losses -4.19%) · PF 1.18 | 4656 trades · **win 64%** · avg +0.24% (wins +2.54%, losses -3.78%) · PF 1.17 |
| RSI(2)<5 · exit above 5-day avg · no stop · NIFTY filter | 2424 trades · **win 63%** · avg +0.42% (wins +2.40%, losses -3.00%) · PF 1.38 | 2123 trades · **win 63%** · avg +0.43% (wins +2.22%, losses -2.63%) · PF 1.45 |
| RSI(2)<5 · exit above 5-day avg · no stop | 2967 trades · **win 63%** · avg +0.37% (wins +2.48%, losses -3.27%) · PF 1.31 | 2524 trades · **win 63%** · avg +0.36% (wins +2.20%, losses -2.71%) · PF 1.35 |
| RSI(2)<5 · exit above 5-day avg · stop 3×ATR · NIFTY filter | 2490 trades · **win 63%** · avg +0.30% (wins +2.44%, losses -3.36%) · PF 1.24 | 2181 trades · **win 63%** · avg +0.35% (wins +2.24%, losses -2.90%) · PF 1.33 |
| RSI(2)<5 · exit above 5-day avg · stop 3×ATR | 3053 trades · **win 63%** · avg +0.29% (wins +2.51%, losses -3.52%) · PF 1.22 | 2597 trades · **win 63%** · avg +0.27% (wins +2.22%, losses -3.00%) · PF 1.24 |
| RSI(2)<5 · exit RSI(2)>70 · no stop · NIFTY filter | 2372 trades · **win 65%** · avg +0.61% (wins +2.80%, losses -3.48%) · PF 1.50 | 2076 trades · **win 66%** · avg +0.57% (wins +2.55%, losses -3.20%) · PF 1.52 |
| RSI(2)<5 · exit RSI(2)>70 · no stop | 2897 trades · **win 65%** · avg +0.50% (wins +2.85%, losses -3.85%) · PF 1.37 | 2471 trades · **win 65%** · avg +0.45% (wins +2.54%, losses -3.41%) · PF 1.38 |
| RSI(2)<5 · exit RSI(2)>70 · stop 3×ATR · NIFTY filter | 2439 trades · **win 65%** · avg +0.46% (wins +2.84%, losses -3.99%) · PF 1.33 | 2142 trades · **win 66%** · avg +0.47% (wins +2.58%, losses -3.54%) · PF 1.39 |
| RSI(2)<5 · exit RSI(2)>70 · stop 3×ATR | 2986 trades · **win 65%** · avg +0.40% (wins +2.89%, losses -4.21%) · PF 1.27 | 2553 trades · **win 65%** · avg +0.35% (wins +2.57%, losses -3.75%) · PF 1.26 |
| IBS<0.2 + 2 down days · exit above 5-day avg · no stop · NIFTY filter | 5823 trades · **win 61%** · avg +0.13% (wins +2.01%, losses -2.83%) · PF 1.12 | 5208 trades · **win 63%** · avg +0.19% (wins +1.91%, losses -2.70%) · PF 1.19 |
| IBS<0.2 + 2 down days · exit above 5-day avg · no stop | 6931 trades · **win 62%** · avg +0.15% (wins +2.07%, losses -2.93%) · PF 1.13 | 6092 trades · **win 62%** · avg +0.15% (wins +1.90%, losses -2.77%) · PF 1.14 |
| IBS<0.2 + 2 down days · exit above 5-day avg · stop 3×ATR · NIFTY filter | 5913 trades · **win 61%** · avg +0.02% (wins +2.04%, losses -3.16%) · PF 1.02 | 5290 trades · **win 63%** · avg +0.10% (wins +1.93%, losses -2.99%) · PF 1.09 |
| IBS<0.2 + 2 down days · exit above 5-day avg · stop 3×ATR | 7045 trades · **win 62%** · avg +0.06% (wins +2.09%, losses -3.20%) · PF 1.05 | 6197 trades · **win 62%** · avg +0.06% (wins +1.92%, losses -3.05%) · PF 1.05 |
| IBS<0.2 + 2 down days · exit RSI(2)>70 · no stop · NIFTY filter | 5524 trades · **win 64%** · avg +0.25% (wins +2.30%, losses -3.45%) · PF 1.20 | 4929 trades · **win 65%** · avg +0.31% (wins +2.24%, losses -3.21%) · PF 1.27 |
| IBS<0.2 + 2 down days · exit RSI(2)>70 · no stop | 6573 trades · **win 65%** · avg +0.26% (wins +2.38%, losses -3.61%) · PF 1.20 | 5754 trades · **win 64%** · avg +0.25% (wins +2.24%, losses -3.32%) · PF 1.21 |
| IBS<0.2 + 2 down days · exit RSI(2)>70 · stop 3×ATR · NIFTY filter | 5630 trades · **win 64%** · avg +0.10% (wins +2.34%, losses -3.89%) · PF 1.07 | 5030 trades · **win 65%** · avg +0.20% (wins +2.26%, losses -3.58%) · PF 1.16 |
| IBS<0.2 + 2 down days · exit RSI(2)>70 · stop 3×ATR | 6710 trades · **win 64%** · avg +0.15% (wins +2.42%, losses -3.94%) · PF 1.11 | 5877 trades · **win 64%** · avg +0.13% (wins +2.26%, losses -3.68%) · PF 1.10 |

## Caveats

- Today's large caps only (survivorship bias): stocks that collapsed are missing, which flatters 'buy the dip' strategies in particular.
- Entries and exits at the next day's open. Taxes on gains not included.