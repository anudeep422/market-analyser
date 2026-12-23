import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mprx_backtest as BT  # noqa: E402
import mprx_execution as EX  # noqa: E402


def _bars():
    idx = pd.date_range("2026-01-05 09:15", periods=20, freq="5min")
    d = pd.DataFrame({
        "Open": 100.0, "High": 101.0, "Low": 99.0, "Close": 100.5,
        "Volume": 1000, "VWAP": 100.0, "EMA9": 101.0, "EMA20": 100.0,
        "RSI": 60.0, "NiftySide": 1, "RVOL": 2.0,
    }, index=idx)
    return d


def _signals(monkeypatch, d, signal_pos=14):
    s = pd.Series(0, index=d.index, dtype=int)
    s.iloc[signal_pos] = 1
    monkeypatch.setattr(BT.BI, "signal_frame", lambda *_args, **_kwargs: s)


def _params():
    return EX.ExecutionParams(
        tick_size=0.05, min_risk_pct=0.01, max_risk_pct=5.0,
        last_entry_time=pd.Timestamp("14:30").time(),
        exit_time=pd.Timestamp("15:15").time(),
    )


def test_backtest_simulates_entry_and_target2(monkeypatch):
    d = _bars()
    _signals(monkeypatch, d)
    plan = EX.build_plan(d.iloc[14], "BUY", 2.0, params=_params())
    d.iloc[15, d.columns.get_loc("Open")] = 100.8
    d.iloc[15, d.columns.get_loc("High")] = plan["entry_trigger"] + 0.05
    d.iloc[15, d.columns.get_loc("Low")] = 100.0
    d.iloc[15, d.columns.get_loc("Close")] = plan["entry_trigger"]
    d.iloc[16, d.columns.get_loc("Open")] = plan["entry_trigger"]
    d.iloc[16, d.columns.get_loc("High")] = plan["target2"] + 0.1
    d.iloc[16, d.columns.get_loc("Low")] = plan["entry_trigger"]
    d.iloc[16, d.columns.get_loc("Close")] = plan["target2"]

    result = BT.run_backtest(d, execution_params=_params(), symbol="TEST", cost_pct=0.10)
    assert len(result["trades"]) == 1
    trade = result["trades"].iloc[0]
    assert trade["Outcome"] == "TARGET 2 TOUCHED"
    assert trade["Entry"] == pytest.approx(plan["entry_trigger"])
    assert trade["Exit"] == pytest.approx(plan["target2"])
    assert trade["Costs"] > 0
    assert result["metrics"]["trades"] == 1


def test_backtest_excludes_ambiguous_stop_target_bar(monkeypatch):
    d = _bars()
    _signals(monkeypatch, d)
    plan = EX.build_plan(d.iloc[14], "BUY", 2.0, params=_params())
    d.iloc[15, d.columns.get_loc("High")] = plan["entry_trigger"] + 0.05
    d.iloc[15, d.columns.get_loc("Low")] = 100.0
    d.iloc[16, d.columns.get_loc("High")] = plan["target1"] + 0.1
    d.iloc[16, d.columns.get_loc("Low")] = plan["stop_loss"] - 0.1

    result = BT.run_backtest(d, execution_params=_params(), symbol="TEST")
    assert result["trades"].empty
    assert "AMBIGUOUS" in result["diagnostics"]["Status"].tolist()


def test_backtest_invalidates_entry_bar_that_exceeds_chase_band(monkeypatch):
    d = _bars()
    _signals(monkeypatch, d)
    plan = EX.build_plan(d.iloc[14], "BUY", 2.0, params=_params())
    d.iloc[15, d.columns.get_loc("High")] = plan["target1"] + 0.1
    d.iloc[15, d.columns.get_loc("Low")] = 100.0

    result = BT.run_backtest(d, execution_params=_params(), symbol="TEST")
    assert result["trades"].empty
    assert result["diagnostics"].iloc[0]["Status"] == "INVALIDATED"


def test_backtest_invalidates_pre_entry_stop_touch(monkeypatch):
    d = _bars()
    _signals(monkeypatch, d)
    plan = EX.build_plan(d.iloc[14], "BUY", 2.0, params=_params())
    d.iloc[15, d.columns.get_loc("High")] = plan["entry_trigger"] - 0.1
    d.iloc[15, d.columns.get_loc("Low")] = plan["stop_loss"] - 0.1

    result = BT.run_backtest(d, execution_params=_params(), symbol="TEST")
    assert result["trades"].empty
    assert result["diagnostics"].iloc[0]["Status"] == "INVALIDATED"


def test_backtest_requires_valid_ohlc():
    d = _bars()
    d.iloc[0, d.columns.get_loc("High")] = 90.0
    with pytest.raises(ValueError, match="Invalid OHLC"):
        BT.run_backtest(d, execution_params=_params())


def test_metrics_empty_is_safe():
    m = BT.metrics(pd.DataFrame(columns=BT.TRADE_COLUMNS))
    assert m["trades"] == 0
    assert m["profit_factor"] is None



def test_backtest_supports_short_side_and_target2(monkeypatch):
    d = _bars()
    _signals(monkeypatch, d)
    signal = pd.Series(0, index=d.index, dtype=int)
    signal.iloc[14] = -1
    monkeypatch.setattr(BT.BI, "signal_frame", lambda *_args, **_kwargs: signal)
    plan = EX.build_plan(d.iloc[14], "SELL", 2.0, params=_params())
    d.iloc[15, d.columns.get_loc("Open")] = 99.2
    d.iloc[15, d.columns.get_loc("High")] = 100.5
    d.iloc[15, d.columns.get_loc("Low")] = plan["entry_trigger"] - 0.05
    d.iloc[15, d.columns.get_loc("Close")] = plan["entry_trigger"]
    d.iloc[16, d.columns.get_loc("Open")] = plan["entry_trigger"]
    d.iloc[16, d.columns.get_loc("High")] = 99.0
    d.iloc[16, d.columns.get_loc("Low")] = plan["target2"] - 0.1
    d.iloc[16, d.columns.get_loc("Close")] = plan["target2"]

    result = BT.run_backtest(d, execution_params=_params(), symbol="TEST")
    assert len(result["trades"]) == 1
    trade = result["trades"].iloc[0]
    assert trade["Side"] == "SELL"
    assert trade["Outcome"] == "TARGET 2 TOUCHED"
    assert trade["Exit"] < trade["Entry"]



def test_backtest_rejects_missing_or_negative_volume():
    d = _bars().drop(columns=["Volume"])
    with pytest.raises(ValueError, match="Volume"):
        BT.run_backtest(d, execution_params=_params())
    d = _bars()
    d.iloc[0, d.columns.get_loc("Volume")] = -1
    with pytest.raises(ValueError, match="Volume"):
        BT.run_backtest(d, execution_params=_params())
