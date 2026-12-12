import pandas as pd
import srt_simple as SS
from scripts import weekly_report as W


def test_week_bounds():
    assert W.week_bounds(pd.Timestamp("2026-12-12")) == (pd.Timestamp("2026-12-07"), pd.Timestamp("2026-12-11"))
    assert W.week_bounds(pd.Timestamp("2026-12-11")) == (pd.Timestamp("2026-12-07"), pd.Timestamp("2026-12-11"))
    assert W.week_bounds(pd.Timestamp("2026-12-14")) == (pd.Timestamp("2026-12-07"), pd.Timestamp("2026-12-11"))


def test_stats_line_and_money():
    assert W.stats_line(pd.Series(["1.0", "-0.5"])).startswith("2 trades · 50% winners")
    assert W.stats_line(pd.Series([], dtype=str)) == "no trades"
    assert W.money(-804.2) == "−₹804" and W.money(12) == "+₹12"


def test_position_size():
    z = SS.position_size(407.45, 403.21, 800, 80_000)
    assert z["shares"] == 188 and z["loss_at_stop"] <= 800 and not z["capped_by_cash"]
    z = SS.position_size(2458, 2476, 800, 80_000)
    assert z["shares"] == 32 and z["capped_by_cash"]
    assert SS.position_size(100, 100) is None
    stt = {"position": "FLAT", "close": 2461, "narrow": True, "atr": 7.45, "or_h": 2492.4, "or_l": 2470.1,
           "twap": 2475.5, "stop": None}
    assert len(SS.size_lines(stt)) == 2 and SS.size_lines({**stt, "narrow": False}) == []
