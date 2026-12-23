import numpy as np
import pandas as pd
import institutional_footprint as F

def make_bars(n=30):
    idx = pd.date_range("2026-12-22 09:15", periods=n, freq="5min")
    close = np.linspace(100, 103, n)
    return pd.DataFrame({"Open": close - 0.2, "High": close + 0.3,
                         "Low": close - 0.3, "Close": close,
                         "Volume": [1000] * n}, index=idx)

def test_insufficient_data_is_transparent():
    r = F.analyse_footprint(make_bars(10))
    assert r["status"] == "INSUFFICIENT DATA" and r["score"] == 0

def test_missing_columns_are_reported():
    r = F.analyse_footprint(pd.DataFrame({"Close": [100]}))
    assert "Missing columns" in r["reasons"][0]

def test_normal_volume_does_not_create_volume_surges():
    r = F.analyse_footprint(make_bars())
    assert r["volume_surge_bars"] == 0 and r["status"] == "PROXY ONLY"

def test_large_high_close_volume_bars_raise_buy_pressure_proxy():
    d = make_bars()
    d.loc[d.index[-3:], "Volume"] = 5000
    d.loc[d.index[-3:], "Open"] = d.loc[d.index[-3:], "Close"] - 0.1
    d.loc[d.index[-3:], "Low"] = d.loc[d.index[-3:], "Close"] - 0.5
    d.loc[d.index[-3:], "High"] = d.loc[d.index[-3:], "Close"] + 0.1
    r = F.analyse_footprint(d)
    assert r["volume_surge_bars"] >= 1
    assert r["buy_pressure_bars"] >= 1

def test_invalid_ohlc_rows_are_excluded():
    d = make_bars()
    d.loc[d.index[-1], "High"] = 1
    r = F.analyse_footprint(d)
    assert r["bars"] == 29
