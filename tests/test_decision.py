import sys
from datetime import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import decision as DC  # noqa: E402
import pro as PRO  # noqa: E402


def row(**kw):
    base = {"Close": 1010.0, "VWAP": 1004.0, "EMA9": 1008.0, "EMA20": 1005.0, "ORH": 1006.0,
            "RSI": 62.0, "PDH": 1060.0, "PDL": 980.0, "PDC": 1000.0}
    base.update(kw)
    return pd.Series(base, name=pd.Timestamp("2026-12-07 10:30"))


SPS = pd.Series({"SPS": 55.0, "RVOL": 1.4, "ATR5": 3.0})
NIFTY = pd.Series({"Close": 24100.0, "VWAP": 24050.0})
DAILY = {"close": 1000.0, "sma50": 950.0, "sma200": 900.0, "nifty_regime": 1}


def fails(res):
    return [c["name"] for c in res["checks"] if c["hard"] and c["ok"] is False]


def test_intraday_all_good_is_buy_ok_with_plan():
    res = DC.intraday_checks(row(), SPS, NIFTY, 72, DAILY, days_to_results=30)
    assert res["verdict"] == "BUY OK", fails(res)
    p = res["plan"]
    assert p["stop"] == pytest.approx(1005.5)            # max(VWAP 1004, 1010 - 1.5*3) = 1005.5 (risk 0.45%)
    assert p["stop"] < p["entry"] < p["target"]
    assert p["target"] - p["entry"] == pytest.approx(2 * (p["entry"] - p["stop"]))


def test_intraday_timing_failures_give_wait():
    res = DC.intraday_checks(row(Close=1005.0, ORH=1006.0), SPS, NIFTY, 72, DAILY, days_to_results=30)
    assert res["verdict"] == "WAIT" and "Broke above opening range" in fails(res)
    late = row()
    late.name = pd.Timestamp("2026-12-07 14:15")
    assert DC.intraday_checks(late, SPS, NIFTY, 72, DAILY, days_to_results=30)["verdict"] == "WAIT"


def test_intraday_market_trend_safety_failures_block():
    assert DC.intraday_checks(row(), SPS, NIFTY, 45, DAILY, days_to_results=30)["verdict"] == "DON'T BUY"
    assert DC.intraday_checks(row(), SPS, pd.Series({"Close": 24000.0, "VWAP": 24050.0}), 72, DAILY,
                              days_to_results=30)["verdict"] == "DON'T BUY"
    assert DC.intraday_checks(row(), SPS, NIFTY, 72, {**DAILY, "close": 880.0},
                              days_to_results=30)["verdict"] == "DON'T BUY"
    assert DC.intraday_checks(row(), SPS, NIFTY, 72, DAILY, days_to_results=2)["verdict"] == "DON'T BUY"
    tight_room = row(PDH=1012.0)                            # resistance just overhead
    res = DC.intraday_checks(tight_room, SPS, NIFTY, 72, DAILY, days_to_results=30)
    assert res["verdict"] == "DON'T BUY" and any("Room" in f for f in fails(res))
    blocked = DC.intraday_checks(row(), SPS, NIFTY, 72, DAILY, days_to_results=30,
                                 limits={"ok": False, "detail": "2 losses today"})
    assert blocked["verdict"] == "DON'T BUY"


def test_unknown_results_is_soft():
    res = DC.intraday_checks(row(), SPS, NIFTY, 72, DAILY, days_to_results=None)
    assert res["verdict"] == "BUY OK"
    c = [x for x in res["checks"] if "results" in x["name"]][0]
    assert c["ok"] is None and c["hard"] is False


def test_intraday_mask_matches_scalar_rules():
    idx = pd.date_range("2026-12-07 09:15", periods=30, freq="5min")
    d = pd.DataFrame({"Close": np.linspace(1000, 1012, 30), "VWAP": 1003.0, "EMA9": 1008.0, "EMA20": 1005.0,
                      "ORH": 1006.0, "RSI": 62.0, "PDH": 1080.0, "PDL": 980.0, "PDC": 1000.0}, index=idx)
    s = pd.DataFrame({"SPS": 55.0, "ATR5": 3.0}, index=idx)
    m = DC.intraday_mask(d, s, pd.Series(True, index=idx), pd.Series(72.0, index=idx),
                         pd.Series(True, index=idx), pd.Series(True, index=idx))
    assert not m[d.index.time < time(9, 45)].any()           # time window
    assert m[(d.index.time >= time(9, 45)) & (d["Close"] > 1006)].all()
    m2 = DC.intraday_mask(d, s, pd.Series(True, index=idx), pd.Series(40.0, index=idx),
                          pd.Series(True, index=idx), pd.Series(True, index=idx))
    assert not m2.any()                                       # breadth fails everything
    m3 = DC.intraday_mask(d, s, pd.Series(True, index=idx), pd.Series(40.0, index=idx),
                          pd.Series(True, index=idx), pd.Series(True, index=idx), use={"time", "orb"})
    assert m3.any()                                           # ablation subset ignores breadth


def trend_frame(n=400, start=100, end=260, wiggle=14, seed=3):
    rng = np.random.default_rng(seed)
    base = np.linspace(start, end, n) + np.sin(np.arange(n) / 6) * wiggle
    c = base + rng.normal(0, 0.5, n)
    idx = pd.bdate_range("2018-01-01", periods=n)
    return pd.DataFrame({"Open": c - 0.3, "High": c + 1.5, "Low": c - 1.5, "Close": c,
                         "Volume": 1e6 * (1 + rng.random(n))}, index=idx)


def test_swing_checks_and_mask():
    stock = trend_frame()
    nifty = trend_frame(start=100, end=130, wiggle=2, seed=4)
    d = PRO.features(stock, nifty)
    sc = PRO.score(d)
    res = DC.swing_checks(d, float(sc.iloc[-1]), days_to_results=40)
    assert res["verdict"] in ("BUY OK", "WAIT", "DON'T BUY")
    names = {c["name"] for c in res["checks"]}
    assert "Beating NIFTY over 3 months" in names and "Not over-extended" in names
    info = [c for c in res["checks"] if c["group"] == "Information"]
    assert info and all(not c["hard"] for c in info)          # information never decides
    p = res["plan"]
    assert p["stop"] < p["entry"] < p["target"]
    m = DC.swing_mask(d, sc)
    assert m.dtype == bool and m.iloc[:200].sum() == 0
    bear = PRO.features(stock, trend_frame(start=200, end=100, wiggle=2, seed=5))
    assert not DC.swing_mask(bear, PRO.score(bear))[bear["Regime"] < 0].any()


def test_nearest_above():
    assert DC.nearest_above(100, [90, 105, 110, None, float("nan")]) == 105
    assert DC.nearest_above(100, [90, 95]) is None
