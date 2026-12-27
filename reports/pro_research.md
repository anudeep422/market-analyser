# Pro engine research report

Generated 2026-12-27T10:35+00:00 UTC · 110 NSE stocks · daily data · long only · costs 0.3% per round trip included.

Tuned on signals **before 2021-01-01**, judged on signals **after** (the out-of-sample period was never used for choosing anything).

Rules chosen from 24 combinations (in-sample only): stop 2.0×ATR, target 2.0R, breakeven after offR, breakouts on, max hold 25 days. All combinations: reports/pro_grid.csv.

## Result at the chosen minimum score (45)

- **Out-of-sample (real test):** 1663 trades · win 43% · avg +0.55% net · +0.08R · PF 1.19
- In-sample (tuning): 1843 trades · win 42% · avg +0.25% net · +0.05R · PF 1.08
- All setups, no score filter, out-of-sample: 1668 trades · win 42% · avg +0.55% net · +0.08R · PF 1.19
- NIFTY 50 buy-and-hold over the same period: 10.4% a year

Profit factor = total profit ÷ total loss. Above 1.0 makes money; 1.3+ is good; 1.6+ is strong.

## ₹1 lakh account simulation (out-of-sample)

- ₹100,000 → **₹144,309** (+44.3% total, **6.3% a year**)
- NIFTY 50 buy-and-hold: 10.4% a year
- Worst fall from a peak: -25.0% (on closed trades)
- Rules: max 15 stocks at once, risk 1% of the account per trade; 1164 trades taken, 499 skipped because the account was full

| Year | Account return |
|---|---|
| 2021 | +12.5% |
| 2022 | +5.3% |
| 2023 | +16.7% |
| 2024 | +25.9% |
| 2025 | -5.2% |
| 2026 | -12.6% |

## Out-of-sample by year

| Year | Result |
|---|---|
| 2021 | 403 trades · win 40% · avg +0.57% net · +0.04R · PF 1.17 |
| 2022 | 205 trades · win 39% · avg +0.04% net · -0.03R · PF 1.01 |
| 2023 | 378 trades · win 51% · avg +1.53% net · +0.32R · PF 1.76 |
| 2024 | 380 trades · win 45% · avg +1.07% net · +0.15R · PF 1.37 |
| 2025 | 193 trades · win 40% · avg -0.08% net · +0.03R · PF 0.97 |
| 2026 | 104 trades · win 20% · avg -2.80% net · -0.60R · PF 0.32 |

## Out-of-sample by setup and score

| Setup | Score | Trades | Win % | Avg net % | Avg R | Profit factor |
|---|---|---|---|---|---|---|
| Breakout | 0-50 | 7 | 29 | -1.55 | -0.20 | 0.55 |
| Breakout | 50-65 | 56 | 46 | +0.36 | +0.13 | 1.14 |
| Breakout | 65-80 | 210 | 37 | -0.26 | -0.04 | 0.91 |
| Breakout | 80-100 | 645 | 43 | +0.58 | +0.08 | 1.20 |
| Pullback | 0-50 | 24 | 46 | +1.36 | +0.22 | 1.66 |
| Pullback | 50-65 | 244 | 41 | +0.55 | +0.07 | 1.21 |
| Pullback | 65-80 | 359 | 43 | +0.40 | +0.05 | 1.14 |
| Pullback | 80-100 | 123 | 51 | +2.27 | +0.33 | 1.83 |
| All | 0-50 | 31 | 42 | +0.70 | +0.13 | 1.30 |
| All | 50-65 | 300 | 42 | +0.51 | +0.08 | 1.19 |
| All | 65-80 | 569 | 41 | +0.16 | +0.02 | 1.05 |
| All | 80-100 | 768 | 44 | +0.85 | +0.12 | 1.29 |

## In-sample by setup and score

| Setup | Score | Trades | Win % | Avg net % | Avg R | Profit factor |
|---|---|---|---|---|---|---|
| Breakout | 0-50 | 13 | 31 | -2.89 | -0.43 | 0.24 |
| Breakout | 50-65 | 92 | 41 | +0.34 | +0.05 | 1.11 |
| Breakout | 65-80 | 272 | 41 | +0.30 | +0.03 | 1.10 |
| Breakout | 80-100 | 647 | 43 | +0.05 | +0.03 | 1.02 |
| Pullback | 0-50 | 39 | 44 | +1.17 | +0.25 | 1.38 |
| Pullback | 50-65 | 272 | 41 | +0.06 | +0.05 | 1.02 |
| Pullback | 65-80 | 375 | 42 | +0.19 | +0.03 | 1.06 |
| Pullback | 80-100 | 151 | 46 | +1.22 | +0.14 | 1.38 |
| All | 0-50 | 52 | 40 | +0.15 | +0.08 | 1.05 |
| All | 50-65 | 364 | 41 | +0.13 | +0.05 | 1.04 |
| All | 65-80 | 647 | 41 | +0.24 | +0.03 | 1.07 |
| All | 80-100 | 798 | 43 | +0.27 | +0.05 | 1.08 |

## Caveats

- The stock list is today's large caps, so stocks that collapsed or were removed in the past are missing (survivorship bias) — real results may be lower.
- Entries at the next day's open; gaps and slippage are approximated by the cost figure.
- Past results do not guarantee future results.