import pytest
import pandas as pd
import numpy as np
from balanced_intraday import Params, metrics, prepare, signal_frame, walk_forward

def candles(days=8):
    idx=[]
    for day in pd.bdate_range("2025-01-01",periods=days):
        idx.extend(pd.date_range(day+pd.Timedelta(hours=9,minutes=15),periods=75,freq="5min"))
    n=len(idx); close=np.linspace(100,110,n)
    return pd.DataFrame({"Open":close-.05,"High":close+.2,"Low":close-.2,
                         "Close":close,"Volume":np.full(n,10000)},index=pd.DatetimeIndex(idx))

def test_prepare_has_causal_rvol_and_required_columns():
    d=prepare(candles())
    assert {"VWAP","EMA9","EMA20","RSI","RVOL","NiftySide"}.issubset(d.columns)
    assert d.index.is_monotonic_increasing

def test_signal_output_is_only_long_short_or_flat():
    d=prepare(candles())
    s=signal_frame(d)
    assert set(s.unique()).issubset({-1,0,1})

def test_metrics_empty_and_wins():
    assert metrics(pd.DataFrame())["trades"]==0
    t=pd.DataFrame({"Net %":[1.0,-.5,.5],"Day":pd.to_datetime(["2025-01-01","2025-01-02","2025-01-03"])})
    m=metrics(t)
    assert m["win_rate_pct"]==pytest.approx(2/3*100)
    assert m["expectancy_pct"]>0

def test_walk_forward_is_chronological():
    import pytest
    t=pd.DataFrame({"Net %":[.2]*8,"Day":pd.date_range("2025-01-01",periods=8)})
    w=walk_forward(t,train_days=3,test_days=2)
    assert len(w)==3
    assert list(w["Test start"])==sorted(w["Test start"])
