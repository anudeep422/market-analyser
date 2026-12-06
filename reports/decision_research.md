# "Can I buy this?" checklists — test report

Generated 2026-12-06T06:33+00:00 UTC. Long (buy) trades only. Rules were fixed in advance (not tuned on this data).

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
| **Full checklist (BUY OK only)** | 1455 trades · win 43% · avg +0.150% net · PF 1.05 | **1388 trades · win 41% · avg +0.257% net · PF 1.09** |
| Trend only (NIFTY trend + stock uptrend) | 2572 trades · win 45% · avg +0.780% net · PF 1.26 | 2048 trades · win 44% · avg +0.541% net · PF 1.19 |

₹1 lakh account, 10 positions, 1% risk each, 2021 onwards: ₹120,339 (3.2% a year, worst fall -25.1%) · NIFTY 10.8% a year

### Which checks matter? (swing)

| Removed check | Before 2021 | 2021 onwards | Check's value |
|---|---|---|---|
| NIFTY trend not falling | 1513 trades · win 43% · avg +0.171% net · PF 1.06 | 1491 trades · win 41% · avg +0.178% net · PF 1.06 | +0.078% |
| Stock long-term uptrend | 2401 trades · win 43% · avg +0.197% net · PF 1.06 | 2216 trades · win 42% · avg +0.319% net · PF 1.11 | -0.062% |
| Beating NIFTY | 1724 trades · win 42% · avg +0.107% net · PF 1.04 | 1702 trades · win 41% · avg +0.239% net · PF 1.09 | +0.018% |
| Pro score ≥ 60 | 1484 trades · win 43% · avg +0.149% net · PF 1.05 | 1408 trades · win 41% · avg +0.251% net · PF 1.09 | +0.006% |
| Not over-extended | 1937 trades · win 43% · avg +0.218% net · PF 1.07 | 1775 trades · win 42% · avg +0.329% net · PF 1.11 | -0.073% |
| Room to resistance | 2891 trades · win 44% · avg +0.614% net · PF 1.20 | 2418 trades · win 44% · avg +0.531% net · PF 1.18 | -0.275% |
| Stop size ≤ limit | 1507 trades · win 43% · avg +0.265% net · PF 1.09 | 1424 trades · win 42% · avg +0.314% net · PF 1.11 | -0.058% |

## Caveats

- Intraday: ~30 judged days is a small sample. Swing: today's large caps only (survivorship bias).
- Results date check and personal daily limits are not in the backtest (no historical data).
- Past results do not guarantee future results.