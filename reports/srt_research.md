# SRT (Session Regime Trend) — research report

NIFTY 50, 5-minute bars built from 1-minute data, 2017-04-03 → 2026-11-30. Intraday only, signal at bar
close, fill at next bar open, cost 0.03% per round trip. Returns are summed % moves per trade
(unleveraged, not compounded). Rules chosen on data before 2023-01-01; everything after is the untouched test.

## Test period (2023-01-01 onward) — never used for tuning

| System | Net % | Max drawdown % | Trades | Win % | Profit factor | Losing days % | Worst day % |
|---|---|---|---|---|---|---|---|
| **SRT** | -4.2 | -13.3 | 473 | 39.5 | 0.93 | 23.3 | -1.45 |
| Heikin Ashi flip | -557.0 | -556.0 | 18,177 | 24.8 | 0.51 | 83.5 | -2.52 |
| Heikin Ashi 3-confirm | -235.3 | -239.2 | 7,963 | 30.5 | 0.65 | 69.7 | -2.68 |

## Full period

| System | Net % | Max drawdown % | Trades | Win % | Profit factor | Losing days % | Worst day % |
|---|---|---|---|---|---|---|---|
| **SRT** | 34.6 | -13.3 | 1,184 | 42.1 | 1.22 | 22.5 | -1.45 |
| Heikin Ashi flip | -1332.1 | -1331.4 | 45,151 | 25.8 | 0.56 | 82.4 | -4.79 |
| Heikin Ashi 3-confirm | -523.7 | -525.8 | 19,688 | 31.4 | 0.72 | 65.7 | -6.37 |

**SRT by year:** 2017: -6.0% · 2018: +4.5% · 2019: +13.0% · 2020: +14.3% · 2021: +1.8% · 2022: +11.2% · 2023: +1.8% · 2024: +1.7% · 2025: -8.5% · 2026: +0.9%

**Cost sensitivity (test period net %):** 0.03%: -4.2% · 0.05%: -13.6% · 0.08%: -27.8%

## Verdict

- SRT loses far less than Heikin Ashi: much smaller drawdown, far fewer losing days and about 40x fewer trades.
- On the test period SRT is roughly breakeven, so it is **not proven profitable** on its own. Costs matter a lot.
- Use it as a regime filter (when *not* to trade intraday) and paper-trade it before risking money.

_Generated 2026-12-01T02:49:09+00:00 by scripts/srt_research.py_
