import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import meanrev as MR  # noqa: E402


def frame(close, start="2018-01-01"):
    close = np.asarray(close, float)
    idx = pd.bdate_range(start, periods=len(close))
    return pd.DataFrame({"Open": close, "High": close * 1.005, "Low": close * 0.995,
                         "Close": close, "Volume": 1e6}, index=idx)


def uptrend_with_dip(dip_at=260, dip=(0.97, 0.95, 0.93), bounce=True):
    c = list(np.linspace(100, 160, dip_at))
    base = c[-1]
    c += [base * x for x in dip]
    if bounce:
        c += [base * x for x in (0.95, 0.98, 1.0, 1.01, 1.02)] + [base * 1.02] * 10
    else:
        c += list(np.linspace(base * 0.92, base * 0.70, 15))
    return frame(c)


def test_buys_dip_in_uptrend_and_sells_bounce():
    df = uptrend_with_dip()
    d = MR.features(df, None)
    en = MR.entries(d, MR.MRParams(market_filter=False))
    assert en.iloc[:200].sum() == 0               # no signals before a 200-DMA exists
    assert en.any()
    t = MR.simulate(d, MR.MRParams(market_filter=False))
    assert len(t) >= 1
    first = t.iloc[0]
    assert first["Outcome"] == "Bounce exit" and first["Net %"] > 0
    assert first["Entry date"] > first["Signal date"]          # next-day entry
    assert first["Net %"] == pytest.approx(first["Gross %"] - 0.30)


def test_no_buys_in_downtrend():
    df = frame(np.linspace(200, 100, 400) + np.sin(np.arange(400)) * 3)
    d = MR.features(df, None)
    assert not MR.entries(d, MR.MRParams(market_filter=False)).any()


def test_market_filter_blocks_when_nifty_weak():
    df = uptrend_with_dip()
    weak = frame(np.linspace(200, 100, len(df)))
    d = MR.features(df, weak)
    assert not MR.entries(d, MR.MRParams(market_filter=True)).any()
    assert MR.entries(d, MR.MRParams(market_filter=False)).any()


def test_stop_limits_loss_and_time_exit():
    df = uptrend_with_dip(bounce=False)
    d = MR.features(df, None)
    no_stop = MR.simulate(d, MR.MRParams(market_filter=False))
    with_stop = MR.simulate(d, MR.MRParams(market_filter=False, stop_atr=3.0))
    assert no_stop.iloc[0]["Outcome"] in ("Time", "Bounce exit")
    assert with_stop.iloc[0]["Outcome"] == "Stop"
    assert with_stop.iloc[0]["Net %"] > no_stop.iloc[0]["Net %"]


def test_one_position_at_a_time():
    rng = np.random.default_rng(0)
    c = 100 * np.exp(np.cumsum(rng.normal(0.0008, 0.02, 1500)))
    d = MR.features(frame(c), None)
    t = MR.simulate(d, MR.MRParams(market_filter=False))
    assert len(t) > 10
    assert (t["Entry date"].iloc[1:].to_numpy() >= t["Exit date"].iloc[:-1].to_numpy()).all()
    assert (t["Days"] <= 10).all()


def test_stats_and_account():
    t = pd.DataFrame({"Symbol": ["A", "B", "C"], "Outcome": ["Bounce exit"] * 3,
                      "Entry date": pd.to_datetime(["2022-01-03", "2022-01-03", "2022-02-01"]),
                      "Exit date": pd.to_datetime(["2022-01-10", "2022-01-12", "2022-02-08"]),
                      "RSI2": [3.0, 8.0, 5.0], "Net %": [2.0, -1.0, 1.0], "Days": [5, 7, 5]})
    s = MR.stats(t)
    assert s["n"] == 3 and s["win_rate"] == pytest.approx(200 / 3)
    assert s["profit_factor"] == pytest.approx(3.0)
    acc = MR.account(t, slots=1)
    assert acc["trades_taken"] == 2                  # B skipped: only one slot, A first (lower RSI2)
    assert acc["end_capital"] == pytest.approx(100_000 * 1.02 * 1.01)


def test_grid_and_labels():
    assert len(MR.GRID) == 24 and all(p.label() for p in MR.GRID)
