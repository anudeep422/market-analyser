# Intraday strategy lab — 60-day test

Generated 2026-11-29T03:22+00:00 UTC · 109 NSE stocks · 5-minute candles · 2026-08-31 to 2026-11-27 (60 days) · costs 0.15% per round trip.

Each strategy's settings were chosen on days before 2026-10-14 only, then judged on the days after.

## Best version of each strategy — judged on the second half

| Strategy (chosen on first half) | First half (tuning) | Second half (real test) |
|---|---|---|
| Wide opening-range breakout · target 2R | 2307 trades · win 45% · avg -0.089% net (+0.061% before costs) · PF 0.78 | **2287 trades · win 47% · avg -0.034% net (+0.116% before costs) · PF 0.92** |
| Gap and go · gap ≥1% · target 1R | 71 trades · win 32% · avg -0.430% net (-0.280% before costs) · PF 0.39 | **128 trades · win 53% · avg -0.132% net (+0.018% before costs) · PF 0.75** |
| VWAP pullback · target 3R | 548 trades · win 37% · avg -0.083% net (+0.067% before costs) · PF 0.73 | **563 trades · win 41% · avg -0.012% net (+0.138% before costs) · PF 0.96** |
| Gap fade · gap ≥1% | 70 trades · win 50% · avg -0.083% net (+0.067% before costs) · PF 0.78 | **139 trades · win 58% · avg +0.005% net (+0.155% before costs) · PF 1.01** |
| Relative-strength leader · target 1R | 276 trades · win 38% · avg -0.361% net (-0.211% before costs) · PF 0.42 | **448 trades · win 52% · avg -0.015% net (+0.135% before costs) · PF 0.96** |

**Overall pick on the first half:** Gap fade · gap ≥1% → second half: 139 trades · win 58% · avg +0.005% net (+0.155% before costs) · PF 1.01

**Strategies still profitable on the second half (profit factor > 1, 20+ trades):** Gap fade · gap ≥1%

## Every setting tried

| Setting | First half | Second half |
|---|---|---|
| Wide opening-range breakout · target 1R | 2307 trades · win 46% · avg -0.115% net (+0.035% before costs) · PF 0.71 | 2287 trades · win 49% · avg -0.066% net (+0.084% before costs) · PF 0.84 |
| Wide opening-range breakout · target 1R · breakeven at 1R | 2307 trades · win 46% · avg -0.115% net (+0.035% before costs) · PF 0.71 | 2287 trades · win 49% · avg -0.066% net (+0.084% before costs) · PF 0.84 |
| Wide opening-range breakout · target 1.5R | 2307 trades · win 45% · avg -0.094% net (+0.056% before costs) · PF 0.77 | 2287 trades · win 47% · avg -0.040% net (+0.110% before costs) · PF 0.91 |
| Wide opening-range breakout · target 1.5R · breakeven at 1R | 2307 trades · win 43% · avg -0.096% net (+0.054% before costs) · PF 0.76 | 2287 trades · win 46% · avg -0.044% net (+0.106% before costs) · PF 0.90 |
| Wide opening-range breakout · target 2R | 2307 trades · win 45% · avg -0.089% net (+0.061% before costs) · PF 0.78 | 2287 trades · win 47% · avg -0.034% net (+0.116% before costs) · PF 0.92 |
| Wide opening-range breakout · target 2R · breakeven at 1R | 2307 trades · win 43% · avg -0.091% net (+0.059% before costs) · PF 0.77 | 2287 trades · win 45% · avg -0.039% net (+0.111% before costs) · PF 0.91 |
| Gap and go · gap ≥1% · target 1R | 71 trades · win 32% · avg -0.430% net (-0.280% before costs) · PF 0.39 | 128 trades · win 53% · avg -0.132% net (+0.018% before costs) · PF 0.75 |
| Gap and go · gap ≥2% · target 1R | 16 trades · win 38% · avg -0.655% net (-0.505% before costs) · PF 0.32 | 30 trades · win 47% · avg -0.102% net (+0.048% before costs) · PF 0.79 |
| Gap and go · gap ≥1% · target 2R | 71 trades · win 23% · avg -0.550% net (-0.400% before costs) · PF 0.28 | 128 trades · win 45% · avg -0.050% net (+0.100% before costs) · PF 0.91 |
| Gap and go · gap ≥2% · target 2R | 16 trades · win 25% · avg -0.937% net (-0.787% before costs) · PF 0.14 | 30 trades · win 43% · avg -0.017% net (+0.133% before costs) · PF 0.96 |
| VWAP pullback · target 1.5R | 548 trades · win 42% · avg -0.122% net (+0.028% before costs) · PF 0.60 | 563 trades · win 48% · avg -0.039% net (+0.111% before costs) · PF 0.86 |
| VWAP pullback · target 1.5R · breakeven at 1R | 548 trades · win 36% · avg -0.125% net (+0.025% before costs) · PF 0.57 | 563 trades · win 41% · avg -0.058% net (+0.092% before costs) · PF 0.79 |
| VWAP pullback · target 2R | 548 trades · win 38% · avg -0.111% net (+0.039% before costs) · PF 0.65 | 563 trades · win 44% · avg -0.023% net (+0.127% before costs) · PF 0.92 |
| VWAP pullback · target 2R · breakeven at 1R | 548 trades · win 33% · avg -0.113% net (+0.037% before costs) · PF 0.62 | 563 trades · win 36% · avg -0.042% net (+0.108% before costs) · PF 0.85 |
| VWAP pullback · target 3R | 548 trades · win 37% · avg -0.083% net (+0.067% before costs) · PF 0.73 | 563 trades · win 41% · avg -0.012% net (+0.138% before costs) · PF 0.96 |
| VWAP pullback · target 3R · breakeven at 1R | 548 trades · win 31% · avg -0.094% net (+0.056% before costs) · PF 0.68 | 563 trades · win 33% · avg -0.033% net (+0.117% before costs) · PF 0.89 |
| Gap fade · gap ≥1% | 70 trades · win 50% · avg -0.083% net (+0.067% before costs) · PF 0.78 | 139 trades · win 58% · avg +0.005% net (+0.155% before costs) · PF 1.01 |
| Gap fade · gap ≥1.5% | 29 trades · win 34% · avg -0.293% net (-0.143% before costs) · PF 0.42 | 73 trades · win 52% · avg -0.075% net (+0.075% before costs) · PF 0.83 |
| Gap fade · gap ≥2% | 15 trades · win 20% · avg -0.546% net (-0.396% before costs) · PF 0.14 | 32 trades · win 56% · avg +0.064% net (+0.214% before costs) · PF 1.14 |
| Gap fade · gap ≥3% | 7 trades · win 29% · avg -0.728% net (-0.578% before costs) · PF 0.20 | 12 trades · win 50% · avg -0.197% net (-0.047% before costs) · PF 0.67 |
| Relative-strength leader · target 1R | 276 trades · win 38% · avg -0.361% net (-0.211% before costs) · PF 0.42 | 448 trades · win 52% · avg -0.015% net (+0.135% before costs) · PF 0.96 |
| Relative-strength leader · target 2R | 276 trades · win 34% · avg -0.371% net (-0.221% before costs) · PF 0.42 | 448 trades · win 50% · avg +0.002% net (+0.152% before costs) · PF 1.00 |
| Relative-strength leader · target 3R | 276 trades · win 33% · avg -0.385% net (-0.235% before costs) · PF 0.40 | 448 trades · win 50% · avg +0.009% net (+0.159% before costs) · PF 1.02 |

## Caveats

- About 30 test days is a small sample; one market mood can dominate. A strategy needs to keep working in live paper trading before it is trusted.
- Entries at the next candle's open; real fills on fast moves can be worse.
- Short trades assume intraday shorting in the cash market (allowed, must close same day).