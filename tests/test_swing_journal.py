import numpy as np
import pandas as pd
from scripts import swing_journal as SJ


def _df(closes):
    idx = pd.bdate_range("2025-01-01", periods=len(closes))
    c = np.array(closes, float)
    return pd.DataFrame({"Open": c, "High": c * 1.01, "Low": c * 0.99, "Close": c}, index=idx)


def test_breakout_entry_and_trailing_exit():
    up = list(np.linspace(100, 120, 130)) + [130, 131, 132] + [110] * 5
    t = SJ.rule_trades(_df(up), "X")
    assert t, "expected at least one trade"
    last = t[-1]
    assert last["exit_date"] is not None and last["entry"] > 100
    assert last["net_pct"] == (last["exit"] / last["entry"] - 1) * 100 - SJ.COST


def test_open_trade_and_portfolio_slots():
    t = SJ.rule_trades(_df(list(np.linspace(100, 150, 140))), "Y")
    assert t[-1]["exit_date"] is None and t[-1]["stop_now"] < t[-1]["last_close"]
    d = pd.Timestamp("2026-12-14")
    trades = [{"symbol": f"S{i}", "entry_date": d, "exit_date": None, "entry": 100.0, "mom": i / 10} for i in range(7)]
    SJ.portfolio(trades)
    taken = sorted(x["symbol"] for x in trades if x["portfolio"] == "yes")
    assert taken == ["S2", "S3", "S4", "S5", "S6"] and all(x["shares"] == 160 for x in trades if x["portfolio"] == "yes")
