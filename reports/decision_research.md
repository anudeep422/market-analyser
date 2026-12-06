# "Can I buy this?" checklists — test report

Generated 2026-12-06T06:37+00:00 UTC. Long (buy) trades only. Rules were fixed in advance (not tuned on this data).

## Intraday checklist

50 NIFTY 50 stocks · 5-minute candles · 2026-09-07 → 2026-12-04 (60 days) · first half before 2026-10-22 · cost 0.15%.

| | First half | Second half |
|---|---|---|
| **Full checklist (BUY OK only)** | no trades | **111 trades · win 32% · avg -0.178% net · PF 0.48** |
| Simple breakout (time + opening range + VWAP) | 713 trades · win 32% · avg -0.164% net · PF 0.49 | 801 trades · win 36% · avg -0.126% net · PF 0.61 |

### Which checks matter? (checklist with one check removed)

Last column: how much the full checklist's average trade (second half) is better than without that check. Positive = the check helps.

| Removed check | First half | Second half | Check's value |
|---|---|---|---|
| India Pulse ≥ 60 | no trades | 152 trades · win 29% · avg -0.217% net · PF 0.40 | +0.039% |
| NIFTY above VWAP | no trades | 120 trades · win 35% · avg -0.138% net · PF 0.57 | -0.040% |
| NIFTY trend not falling | 32 trades · win 28% · avg -0.168% net · PF 0.50 | 138 trades · win 34% · avg -0.159% net · PF 0.52 | -0.020% |
| Stock long-term uptrend | no trades | 183 trades · win 31% · avg -0.188% net · PF 0.45 | +0.010% |
| Stock Pulse ≥ 40 | no trades | 179 trades · win 36% · avg -0.127% net · PF 0.58 | -0.052% |
| Above VWAP + EMA up | no trades | 116 trades · win 31% · avg -0.178% net · PF 0.48 | +0.000% |
| Time window | no trades | 135 trades · win 31% · avg -0.153% net · PF 0.51 | -0.025% |
| Above opening range | no trades | 130 trades · win 35% · avg -0.131% net · PF 0.57 | -0.048% |
| RSI 50–75 | no trades | 121 trades · win 33% · avg -0.160% net · PF 0.52 | -0.018% |
| Room to resistance | no trades | 141 trades · win 30% · avg -0.195% net · PF 0.44 | +0.017% |
| Stop size ≤ limit | no trades | 111 trades · win 32% · avg -0.178% net · PF 0.48 | -0.000% |

## Swing checklist

109 NSE stocks · daily · ~15 years · judged on 2021 onwards · cost 0.30%.

| | Before 2021 | 2021 onwards |
|---|---|---|
| **Full checklist (BUY OK only)** | 2452 trades · win 45% · avg +0.776% net · PF 1.26 | **1946 trades · win 42% · avg +0.278% net · PF 1.09** |
| Trend only (NIFTY trend + stock uptrend) | 2572 trades · win 45% · avg +0.780% net · PF 1.26 | 2048 trades · win 44% · avg +0.541% net · PF 1.19 |

Note: an earlier 7-check version (adding pro score, extension, room and stop size as strict checks) did worse in both periods (+0.15% / +0.26% per trade), so those became information only.

₹1 lakh account, 10 positions, 1% risk each, 2021 onwards: ₹112,135 (2.0% a year, worst fall -29.3%) · NIFTY 10.8% a year

### Which checks matter? (swing)

Deciding checks: NIFTY trend, stock uptrend, beating NIFTY. 'Adding' rows show what happens if an information-only check were made strict (positive = it would help).

| Check | Before 2021 | 2021 onwards | Value |
|---|---|---|---|
| NIFTY trend not falling | 2482 trades · win 46% · avg +0.792% net · PF 1.26 | 2112 trades · win 42% · avg +0.349% net · PF 1.12 | -0.071% |
| Stock long-term uptrend | 3524 trades · win 45% · avg +0.648% net · PF 1.21 | 2233 trades · win 41% · avg +0.035% net · PF 1.01 | +0.243% |
| Beating NIFTY | 2572 trades · win 45% · avg +0.780% net · PF 1.26 | 2048 trades · win 44% · avg +0.541% net · PF 1.19 | -0.263% |
| Adding: Pro score ≥ 60 | 2509 trades · win 44% · avg +0.591% net · PF 1.19 | 2021 trades · win 43% · avg +0.393% net · PF 1.14 | +0.114% |
| Adding: Not over-extended | 3086 trades · win 45% · avg +0.758% net · PF 1.25 | 2505 trades · win 45% · avg +0.645% net · PF 1.22 | +0.367% |
| Adding: Room to resistance | 2088 trades · win 44% · avg +0.383% net · PF 1.12 | 1879 trades · win 42% · avg +0.384% net · PF 1.13 | +0.106% |
| Adding: Stop size ≤ limit | 2557 trades · win 45% · avg +0.699% net · PF 1.23 | 2034 trades · win 41% · avg +0.133% net · PF 1.04 | -0.145% |

## Caveats

- Intraday: ~30 judged days is a small sample. Swing: today's large caps only (survivorship bias).
- Results date check and personal daily limits are not in the backtest (no historical data).
- Past results do not guarantee future results.