import numpy as np
import pandas as pd
import pytest

from intraday_risk import classify_regime, cost_sensitivity, position_size


def candles(n=80, trend=0.001):
    close = 22000 * (1 + trend) ** np.arange(n)
    idx = pd.date_range("2025-01-01 09:15", periods=n, freq="5min")
    return pd.DataFrame({"Open": close * .999, "High": close * 1.001,
                         "Low": close * .998, "Close": close,
                         "Volume": 100000}, index=idx)


def test_regime_needs_enough_candles():
    result = classify_regime(candles(10))
    assert result["regime"] == "Unavailable"


def test_regime_detects_bullish_trend():
    result = classify_regime(candles(80, .001))
    assert result["regime"] == "Bullish trend"
    assert result["bias"] == 1


def test_position_size_respects_risk_and_notional_caps():
    result = position_size(100000, 0.5, 100, 98)
    assert result["shares"] == 250
    assert result["estimated_risk"] == 500
    # risk allows 10 shares (Rs100 budget / 10-pt stop) but 50% notional cap allows only 5
    capped = position_size(10000, 1, 1000, 990, 50)
    assert capped["shares"] == 5
    assert capped["capped_by_notional"]
    # wide stop: risk allows 1 share, below the cap of 5 -> risk limit wins
    risk_limited = position_size(10000, 1, 1000, 900, 50)
    assert risk_limited["shares"] == 1
    assert not risk_limited["capped_by_notional"]


def test_position_size_rejects_invalid_stop():
    with pytest.raises(ValueError):
        position_size(10000, 1, 100, 100)


def test_cost_sensitivity_reduces_expectancy():
    trades = pd.DataFrame({"Gross %": [0.5, -0.2, 0.4]})
    result = cost_sensitivity(trades, costs_pct=(0.1, 0.2))
    assert result.iloc[1]["Expectancy %"] < result.iloc[0]["Expectancy %"]
