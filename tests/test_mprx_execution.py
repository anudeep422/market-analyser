import sys
from datetime import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mprx_execution as M  # noqa: E402


P = M.ExecutionParams(tick_size=0.05, min_risk_pct=0.05, max_risk_pct=2.0)
BAR = {"High": 101.0, "Low": 99.0, "Close": 100.5}


def test_buy_plan_has_tick_aligned_levels_and_correct_order():
    p = M.build_plan(BAR, "BUY", atr=1.0, swing_low=98.5, params=P, symbol="TEST")
    assert p["status"] == "WAITING"
    assert p["entry_trigger"] > BAR["High"]
    assert p["stop_loss"] < 98.5
    assert p["stop_loss"] < p["entry_trigger"] < p["target1"] < p["target2"]
    for key in ("entry_trigger", "entry_limit", "stop_loss", "target1", "target2"):
        assert round(p[key] / P.tick_size) == pytest.approx(p[key] / P.tick_size)


def test_sell_plan_is_mirrored():
    p = M.build_plan(BAR, "SELL", atr=1.0, swing_high=102.0, params=P)
    assert p["stop_loss"] > 102.0
    assert p["target2"] < p["target1"] < p["entry_trigger"] < p["stop_loss"]


def test_waiting_entry_then_entry_ready():
    p = M.build_plan(BAR, "BUY", atr=1.0, params=P)
    assert M.check_entry(p, p["entry_trigger"] - 0.10, time(10, 0), P)["status"] == "WAITING"
    ready = M.check_entry(p, p["entry_trigger"] + 0.05, time(10, 0), P)
    assert ready["status"] == "ENTRY READY"


def test_entry_invalidated_if_price_chased_or_stop_hit():
    p = M.build_plan(BAR, "BUY", atr=1.0, params=P)
    assert M.check_entry(p, p["entry_limit"] + 0.10, time(10, 0), P)["status"] == "INVALIDATED"
    assert M.check_entry(p, p["stop_loss"], time(10, 0), P)["status"] == "INVALIDATED"


def test_sell_entry_ready_and_chase_invalidation():
    p = M.build_plan(BAR, "SELL", atr=1.0, params=P)
    assert M.check_entry(p, p["entry_trigger"] - 0.05, time(10, 0), P)["status"] == "ENTRY READY"
    assert M.check_entry(p, p["entry_limit"] - 0.10, time(10, 0), P)["status"] == "INVALIDATED"


def test_entry_expires_after_cutoff():
    p = M.build_plan(BAR, "BUY", atr=1.0, params=P)
    assert M.check_entry(p, 100.0, time(14, 31), P)["status"] == "EXPIRED"


def test_confirm_fill_recalculates_targets_from_fill():
    p = M.build_plan(BAR, "BUY", atr=1.0, params=P)
    fill = p["entry_trigger"] + 0.05
    confirmed = M.confirm_fill(p, fill, P)
    assert confirmed["accepted"]
    assert confirmed["entry"] < confirmed["target1"] < confirmed["target2"]
    assert confirmed["target2"] - confirmed["entry"] == pytest.approx(
        2 * (confirmed["entry"] - confirmed["stop_loss"]), abs=0.051
    )


def test_confirm_fill_rejects_outside_entry_band():
    p = M.build_plan(BAR, "BUY", atr=1.0, params=P)
    assert not M.confirm_fill(p, p["entry_limit"] + 0.5, P)["accepted"]


def test_position_size_respects_risk_budget_and_lot_size():
    size = M.position_size(1000, 100, 98, lot_size=5, max_notional=20_000)
    assert size["quantity"] == 200
    assert size["estimated_max_loss"] == 400
    assert size["notional"] == 20_000


def test_trailing_stop_only_moves_in_favourable_direction():
    p = M.build_plan(BAR, "BUY", atr=1.0, params=P)
    initial = p["stop_loss"]
    assert M.trail_stop(p, p["entry_trigger"] + 0.5, 1.0, params=P) == initial
    moved = M.trail_stop(p, p["entry_trigger"] + 3.0, 1.0, params=P)
    assert moved > initial
    assert M.trail_stop(p, p["entry_trigger"] + 2.0, 1.0, moved, params=P) >= moved


def test_monitor_entry_bar_waits_until_trigger_is_touched():
    p = M.build_plan(BAR, "BUY", atr=1.0, params=P)
    waiting = M.monitor_entry_bar(p, {"High": p["entry_trigger"] - 0.05,
                                      "Low": 100.0, "Close": 100.5}, time(10, 0), P)
    assert waiting["status"] == "WAITING"
    touched = M.monitor_entry_bar(p, {"High": p["entry_trigger"],
                                      "Low": 100.0, "Close": p["entry_trigger"]}, time(10, 5), P)
    assert touched["status"] == "TRIGGER TOUCHED"


def test_monitor_entry_bar_marks_same_bar_trigger_and_stop_ambiguous():
    p = M.build_plan(BAR, "BUY", atr=1.0, params=P)
    result = M.monitor_entry_bar(p, {"High": p["entry_trigger"] + 0.05,
                                     "Low": p["stop_loss"], "Close": 100.0}, time(10, 0), P)
    assert result["status"] == "AMBIGUOUS"
    assert "Do not assume a fill" in result["reason"]


def test_monitor_entry_bar_invalidates_chase_and_expires():
    p = M.build_plan(BAR, "BUY", atr=1.0, params=P)
    chase = M.monitor_entry_bar(p, {"High": p["entry_limit"] + 0.05,
                                    "Low": 100.0, "Close": 100.5}, time(10, 0), P)
    expired = M.monitor_entry_bar(p, {"High": 101.0, "Low": 100.0,
                                      "Close": 100.5}, time(14, 31), P)
    assert chase["status"] == "INVALIDATED"
    assert expired["status"] == "EXPIRED"


def test_monitor_entry_bar_supports_sell_side():
    p = M.build_plan(BAR, "SELL", atr=1.0, params=P)
    touched = M.monitor_entry_bar(p, {"High": 100.0, "Low": p["entry_trigger"],
                                      "Close": p["entry_trigger"]}, time(10, 0), P)
    assert touched["status"] == "TRIGGER TOUCHED"
