import numpy as np
import pandas as pd
import pytest
from liquidity_trap import Params, backtest, cost_sensitivity, metrics, prepare, signal_frame

def make_session(long_signal=False, short_signal=False):
    idx=pd.date_range("2025-01-02 09:15",periods=14,freq="5min")
    close=np.full(14,100.0); op=close.copy(); hi=close+0.15; lo=close-0.15; vol=np.full(14,10000.0)
    if long_signal:
        lo[7]=99.60; op[7]=99.90; close[7]=100.05; hi[7]=100.10
        op[8]=100.06; close[8]=100.25; hi[8]=100.30; lo[8]=100.00
    if short_signal:
        hi[7]=100.40; op[7]=100.10; close[7]=99.95; lo[7]=99.90
        op[8]=99.94; close[8]=99.75; hi[8]=100.00; lo[8]=99.70
    return pd.DataFrame({"Open":op,"High":hi,"Low":lo,"Close":close,"Volume":vol},index=idx)

def make_nifty(stock):
    n=stock.copy(); n["Open"]=100.0
    # Keep NIFTY above its VWAP for long, below for short.
    n["Close"]=np.linspace(100.0,100.3,len(n))
    n["High"]=n[["Open","Close"]].max(axis=1)+0.2
    n["Low"]=n[["Open","Close"]].min(axis=1)-0.2
    return n

def test_opening_range_is_fixed_after_first_six_bars():
    raw=make_session(long_signal=True); d=prepare(raw,make_nifty(raw))
    assert d.ORH.iloc[-1] == pytest.approx(100.15)
    assert d.ORL.iloc[-1] == pytest.approx(99.85)

def test_long_signal_requires_sweep_reentry_vwap_and_nifty_alignment():
    raw=make_session(long_signal=True); d=prepare(raw,make_nifty(raw))
    assert signal_frame(d).iloc[7] == 1
    d.loc[d.index[7],"NiftySide"]=-1
    assert signal_frame(d).iloc[7] == 0

def test_next_bar_open_entry_and_stop_buffer():
    raw=make_session(long_signal=True); d=prepare(raw,make_nifty(raw))
    trades=backtest(d,Params(cost_pct=0.15))
    assert len(trades)==1
    assert trades.iloc[0]["Entry time"]==raw.index[8]
    assert trades.iloc[0]["Entry"]==pytest.approx(raw.Open.iloc[8])
    assert trades.iloc[0]["Stop"]<raw.Low.iloc[7]
    assert trades.iloc[0]["Net %"]==pytest.approx(trades.iloc[0]["Gross %"]-0.15)

def test_missing_nifty_means_no_trade():
    raw=make_session(long_signal=True)
    assert signal_frame(prepare(raw)).eq(0).all()

def test_metrics_and_cost_sensitivity():
    raw=make_session(long_signal=True); t=backtest(prepare(raw,make_nifty(raw)))
    assert metrics(t)["trades"]==1
    assert list(cost_sensitivity(t,(0.1,0.2))["Cost %"])==[0.1,0.2]
