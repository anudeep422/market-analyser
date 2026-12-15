"""Market agreement check for SRT stock signals.

Breadth = share of NIFTY 50 stocks trading above their own session TWAP at a given 5-minute candle.
A stock BUY is "with the market" when breadth >= 65%, a SELL when breadth <= 35%; otherwise the market
is mixed. In the 60-day stock test (2026-09-11..12-10, 0.10% cost) signals with agreement had PF 1.09,
signals without it PF 0.75.
"""

from __future__ import annotations

import pandas as pd

THRESHOLD = 0.65


def above_twap(bars: pd.DataFrame) -> pd.Series:
    """1.0 where a stock's close is above its session TWAP (bars from to_5min()), else 0.0."""
    tp = (bars.High + bars.Low + bars.Close) / 3
    g = bars.groupby("date")
    twap = tp.groupby(bars.date).cumsum() / (g.cumcount() + 1)
    return (bars.Close > twap).astype(float)


def breadth(series: dict[str, pd.Series]) -> pd.Series:
    """Share of stocks above TWAP per candle (needs at least 25 stocks reporting that candle)."""
    if not series:
        return pd.Series(dtype=float)
    df = pd.DataFrame(series)
    return df.mean(axis=1).where(df.notna().sum(axis=1) >= 25)


def at_signal(series: pd.Series | None, entry_time) -> float | None:
    """Breadth on the signal candle (the candle before the entry candle), as the tests and journal use it."""
    if series is None or not len(series) or entry_time is None or pd.isna(entry_time):
        return None
    s = series.dropna()
    s = s[s.index <= pd.Timestamp(entry_time) - pd.Timedelta(minutes=5)]
    return float(s.iloc[-1]) if len(s) else None


def verdict(side: int, share: float | None, th: float = THRESHOLD) -> str:
    """"agree" / "mixed" / "against" for a signal side (+1 buy, -1 sell)."""
    if share is None or pd.isna(share):
        return "unknown"
    if (side == 1 and share >= th) or (side == -1 and share <= 1 - th):
        return "agree"
    if (side == 1 and share <= 1 - th) or (side == -1 and share >= th):
        return "against"
    return "mixed"


def explain(share: float | None, th: float = THRESHOLD) -> str:
    if share is None or pd.isna(share):
        return "Market agreement: not available right now."
    pct = share * 100
    if share >= th:
        mood = f"most stocks are rising → **BUY signals agree**, SELL signals go against the market"
    elif share <= 1 - th:
        mood = f"most stocks are falling → **SELL signals agree**, BUY signals go against the market"
    else:
        mood = "the market is **mixed** → skip new signals (they lost in testing)"
    return f"Market agreement: **{pct:.0f}%** of NIFTY 50 stocks are above their TWAP; {mood}."
