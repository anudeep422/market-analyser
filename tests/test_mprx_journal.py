import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mprx_journal as J  # noqa: E402


def test_add_buy_trade_net_pnl_cost_and_r():
    j = J.add_closed_trade(
        None, "infy", "BUY", 10, 100, 110, 95,
        cost_pct=0.1, opened=datetime(2026, 1, 2),
        closed=datetime(2026, 1, 2, 10),
    )
    row = j.iloc[0]
    assert row["Symbol"] == "INFY"
    assert row["Gross PnL"] == 100
    assert row["Costs"] == 1
    assert row["Net PnL"] == 99
    assert row["R Multiple"] == pytest.approx(1.98)


def test_sell_trade_pnl_is_direction_aware():
    j = J.add_closed_trade(None, "TCS", "SELL", 2, 200, 190, 210, cost_pct=0)
    assert j.iloc[0]["Net PnL"] == 20
    assert j.iloc[0]["R Multiple"] == pytest.approx(1.0)


@pytest.mark.parametrize("kwargs", [
    {"side": "HOLD"}, {"side": "BUY", "stop": 101},
    {"side": "SELL", "stop": 99}, {"quantity": 0},
    {"entry": -1}, {"exit_price": float("nan")}, {"cost_pct": -0.1},
    {"target1": 99}, {"side": "SELL", "stop": 110, "target1": 101},
])
def test_invalid_trade_inputs_rejected(kwargs):
    args = dict(symbol="INFY", side="BUY", quantity=1, entry=100,
                exit_price=105, stop=95)
    args.update(kwargs)
    with pytest.raises(ValueError):
        J.add_closed_trade(None, **args)


def test_analytics_win_rate_profit_factor_expectancy_and_drawdown():
    j = J.empty_journal()
    j = J.add_closed_trade(j, "INFY", "BUY", 1, 100, 110, 95, cost_pct=0,
                           closed=datetime(2026, 1, 1))
    j = J.add_closed_trade(j, "TCS", "BUY", 1, 100, 90, 95, cost_pct=0,
                           closed=datetime(2026, 1, 2))
    j = J.add_closed_trade(j, "INFY", "BUY", 1, 100, 105, 95, cost_pct=0,
                           closed=datetime(2026, 1, 3))
    a = J.analytics(j)
    assert a["trades"] == 3
    assert a["win_rate_pct"] == pytest.approx(66.6667)
    assert a["profit_factor"] == pytest.approx(1.5)
    assert a["net_pnl"] == 5
    assert a["expectancy_r"] == pytest.approx((2 - 2 + 1) / 3)
    assert a["max_drawdown"] == -10


def test_empty_and_no_loss_analytics_are_safe():
    assert J.analytics(None)["trades"] == 0
    j = J.add_closed_trade(None, "INFY", "BUY", 1, 100, 105, 95, cost_pct=0)
    assert J.analytics(j)["profit_factor"] is None


def test_period_and_symbol_summaries():
    j = J.empty_journal()
    j = J.add_closed_trade(j, "INFY", "BUY", 1, 100, 105, 95, cost_pct=0,
                           closed=datetime(2026, 2, 2))
    j = J.add_closed_trade(j, "TCS", "SELL", 1, 100, 105, 110, cost_pct=0,
                           closed=datetime(2026, 2, 3))
    assert len(J.period_summary(j, "W")) == 1
    syms = J.symbol_summary(j)
    assert list(syms["Symbol"]) == ["INFY", "TCS"]


def test_csv_round_trip_preserves_journal_schema(tmp_path):
    j = J.add_closed_trade(None, "SBIN", "BUY", 5, 800, 810, 790)
    path = tmp_path / "mprx.csv"
    j.to_csv(path, index=False)
    back = J.normalize(pd.read_csv(path))
    assert list(back.columns) == J.COLUMNS
    assert back.iloc[0]["Symbol"] == "SBIN"
