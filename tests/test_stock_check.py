import numpy as np
import pandas as pd
import srt as SRT
import stock_check as SC

BASE = {"time": pd.Timestamp("2026-12-14 11:00"), "narrow": True, "cpr_pct": 20.0, "position": "FLAT",
        "stop": None, "or_h": 105.0, "or_l": 100.0, "twap": 102.0, "close": 103.0, "signals_today": 0,
        "expiry": False, "atr": 1.0}
NONE = pd.DataFrame(columns=["open", "pct"])


def test_intraday_rules():
    p = SRT.Params()
    assert SC.intraday({**BASE, "narrow": False}, 30, NONE, 0.7, p)["verdict"] == "NO TRADE"
    assert SC.intraday(BASE, 3, NONE, 0.7, p)["verdict"] == "WAIT"
    on = {**BASE, "position": "LONG", "stop": 99.0}
    assert SC.intraday(on, 30, NONE, 0.70, p)["verdict"] == "TRADE BUY"
    assert SC.intraday(on, 30, NONE, 0.50, p)["verdict"] == "SKIP"
    assert SC.intraday({**on, "position": "SHORT"}, 30, NONE, 0.30, p)["verdict"] == "TRADE SELL"
    lost = pd.DataFrame({"open": [False], "pct": [-0.4]})
    assert SC.intraday(on, 30, lost, 0.70, p)["verdict"] == "NO TRADE"
    w = SC.intraday(BASE, 30, NONE, 0.70, p)
    assert w["verdict"] == "WAIT" and "only BUYs" in w["why"]
    assert SC.intraday({**BASE, "time": pd.Timestamp("2026-12-14 14:50")}, 60, NONE, 0.7, p)["verdict"] == "NO TRADE"
    assert SC.intraday(BASE, 30, NONE, 0.7, p, is_today=False)["verdict"] == "NO TRADE"


def _daily(c):
    c = np.asarray(c, float)
    return pd.DataFrame({"Open": c, "High": c * 1.005, "Low": c * 0.995, "Close": c},
                        index=pd.bdate_range("2025-01-01", periods=len(c)))


def test_swing_and_levels():
    assert SC.swing(_daily(np.linspace(200, 100, 200)))["verdict"] == "NO"
    assert SC.swing(_daily(np.linspace(100, 200, 200)))["verdict"] in ("BUY", "HOLD")
    lv = SC.levels(_daily(np.linspace(100, 200, 200)), 150.0)
    assert all(v > 150 for _, v in lv["resistance"]) and all(v <= 150 for _, v in lv["support"])
