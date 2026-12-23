"""MPR-X entry/exit planning primitives.

Research and paper-trading only. This module creates trigger-based trade plans
from completed OHLCV signal candles; it does not submit broker orders and cannot
guarantee a fill at a displayed price.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time
import math
from typing import Mapping


@dataclass(frozen=True)
class ExecutionParams:
    tick_size: float = 0.05
    entry_buffer_atr: float = 0.05
    stop_buffer_atr: float = 0.15
    max_chase_atr: float = 0.25
    min_risk_pct: float = 0.05
    max_risk_pct: float = 1.00
    target1_r: float = 1.0
    target2_r: float = 2.0
    last_entry_time: time = time(14, 30)
    exit_time: time = time(15, 15)


def _price(value: float, tick: float, direction: str) -> float:
    """Round a price to a valid tick; direction is 'up' or 'down'."""
    if not math.isfinite(value) or value <= 0 or not math.isfinite(tick) or tick <= 0:
        raise ValueError("Prices and tick size must be finite and positive.")
    units = value / tick
    rounded = math.ceil(units - 1e-10) if direction == "up" else math.floor(units + 1e-10)
    return round(rounded * tick, 8)


def _side(value: str) -> int:
    s = value.strip().upper()
    if s in {"BUY", "LONG"}:
        return 1
    if s in {"SELL", "SHORT"}:
        return -1
    raise ValueError("side must be BUY/LONG or SELL/SHORT")


def build_plan(
    signal_bar: Mapping[str, float],
    side: str,
    atr: float,
    swing_low: float | None = None,
    swing_high: float | None = None,
    params: ExecutionParams = ExecutionParams(),
    symbol: str = "",
) -> dict:
    """Build a trigger, bounded entry, structural stop and R-multiple targets.

    The signal_bar must be a completed candle. Long entry triggers above its
    high; short entry triggers below its low. A structural stop sits beyond the
    signal/swing extreme with an ATR buffer.
    """
    direction = _side(side)
    try:
        high, low = float(signal_bar["High"]), float(signal_bar["Low"])
        close = float(signal_bar["Close"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("signal_bar needs numeric High, Low and Close.") from exc
    if not all(math.isfinite(x) and x > 0 for x in (high, low, close)):
        raise ValueError("Signal candle prices must be finite and positive.")
    if high < low or not low <= close <= high:
        raise ValueError("Invalid signal candle: require Low <= Close <= High.")
    if not math.isfinite(atr) or atr <= 0:
        raise ValueError("ATR must be finite and positive.")
    if params.max_chase_atr < 0 or params.entry_buffer_atr < 0 or params.stop_buffer_atr < 0:
        raise ValueError("ATR buffers cannot be negative.")
    if params.target1_r <= 0 or params.target2_r <= params.target1_r:
        raise ValueError("Targets must be positive and target2_r > target1_r.")

    entry_buffer = max(params.tick_size, params.entry_buffer_atr * atr)
    stop_buffer = params.stop_buffer_atr * atr
    if direction > 0:
        trigger = _price(high + entry_buffer, params.tick_size, "up")
        structural_low = min(low, float(swing_low)) if swing_low is not None else low
        stop = _price(structural_low - stop_buffer, params.tick_size, "down")
        max_entry = _price(trigger + params.max_chase_atr * atr, params.tick_size, "down")
        risk = trigger - stop
        side_name, order_instruction = "BUY", "BUY STOP-LIMIT"
    else:
        trigger = _price(low - entry_buffer, params.tick_size, "down")
        structural_high = max(high, float(swing_high)) if swing_high is not None else high
        stop = _price(structural_high + stop_buffer, params.tick_size, "up")
        max_entry = _price(trigger - params.max_chase_atr * atr, params.tick_size, "up")
        risk = stop - trigger
        side_name, order_instruction = "SELL", "SELL STOP-LIMIT"

    risk_pct = risk / trigger * 100
    valid = risk > 0 and params.min_risk_pct <= risk_pct <= params.max_risk_pct
    reason = "Setup levels calculated." if valid else (
        f"Risk distance {risk_pct:.3f}% is outside allowed "
        f"{params.min_risk_pct:.3f}%–{params.max_risk_pct:.3f}%."
    )
    t1 = _price(trigger + direction * params.target1_r * risk, params.tick_size,
                "up" if direction > 0 else "down")
    t2 = _price(trigger + direction * params.target2_r * risk, params.tick_size,
                "up" if direction > 0 else "down")
    return {
        "symbol": symbol, "side": side_name, "order_instruction": order_instruction,
        "status": "WAITING" if valid else "REJECTED", "signal_close": close,
        "entry_trigger": trigger, "entry_limit": max_entry, "stop_loss": stop,
        "target1": t1, "target2": t2, "risk_per_share": round(risk, 8),
        "risk_pct": round(risk_pct, 6), "target1_r": params.target1_r,
        "target2_r": params.target2_r,
        "last_entry_time": params.last_entry_time.strftime("%H:%M"),
        "exit_time": params.exit_time.strftime("%H:%M"), "reason": reason,
    }


def check_entry(
    plan: Mapping[str, object],
    current_price: float,
    current_time: time | datetime | None = None,
    params: ExecutionParams = ExecutionParams(),
) -> dict:
    """Check whether a waiting trigger is still actionable at the observed price."""
    if plan.get("status") == "REJECTED":
        return {"status": "NO TRADE", "reason": str(plan.get("reason", "Plan rejected."))}
    if not math.isfinite(current_price) or current_price <= 0:
        raise ValueError("current_price must be finite and positive.")
    now = current_time.time() if isinstance(current_time, datetime) else current_time
    cutoff = time.fromisoformat(str(plan.get("last_entry_time", params.last_entry_time.strftime("%H:%M"))))
    if now is not None and now > cutoff:
        return {"status": "EXPIRED", "reason": "Entry cutoff has passed."}

    side = _side(str(plan["side"]))
    trigger, limit, stop = (float(plan[k]) for k in ("entry_trigger", "entry_limit", "stop_loss"))
    if side > 0:
        if current_price <= stop:
            return {"status": "INVALIDATED", "reason": "Price reached the stop level before entry."}
        if current_price > limit:
            return {"status": "INVALIDATED", "reason": "Price moved beyond the maximum permitted chase price."}
        if current_price >= trigger:
            return {"status": "ENTRY READY", "proposed_fill": current_price,
                    "reason": "Trigger crossed and price remains inside the entry limit."}
    else:
        if current_price >= stop:
            return {"status": "INVALIDATED", "reason": "Price reached the stop level before entry."}
        if current_price < limit:
            return {"status": "INVALIDATED", "reason": "Price moved beyond the maximum permitted chase price."}
        if current_price <= trigger:
            return {"status": "ENTRY READY", "proposed_fill": current_price,
                    "reason": "Trigger crossed and price remains inside the entry limit."}
    return {"status": "WAITING", "reason": "Entry trigger has not been reached."}


def confirm_fill(
    plan: Mapping[str, object],
    fill_price: float,
    params: ExecutionParams = ExecutionParams(),
) -> dict:
    """Recalculate risk and targets from the actual/paper fill price."""
    if plan.get("status") == "REJECTED":
        return {"accepted": False, "status": "NO TRADE", "reason": str(plan.get("reason", ""))}
    if not math.isfinite(fill_price) or fill_price <= 0:
        raise ValueError("fill_price must be finite and positive.")
    side = _side(str(plan["side"]))
    trigger, limit, stop = (float(plan[k]) for k in ("entry_trigger", "entry_limit", "stop_loss"))
    inside = trigger <= fill_price <= limit if side > 0 else limit <= fill_price <= trigger
    if not inside:
        return {"accepted": False, "status": "NO TRADE",
                "reason": "Fill is outside the permitted entry range; do not chase."}
    risk = fill_price - stop if side > 0 else stop - fill_price
    risk_pct = risk / fill_price * 100
    if risk <= 0 or not params.min_risk_pct <= risk_pct <= params.max_risk_pct:
        return {"accepted": False, "status": "NO TRADE",
                "reason": f"Actual fill risk {risk_pct:.3f}% is outside configured limits."}
    t1 = _price(fill_price + side * params.target1_r * risk, params.tick_size,
                "up" if side > 0 else "down")
    t2 = _price(fill_price + side * params.target2_r * risk, params.tick_size,
                "up" if side > 0 else "down")
    return {
        "accepted": True, "status": "TRADE PLAN CONFIRMED", "side": str(plan["side"]),
        "entry": _price(fill_price, params.tick_size, "up" if side > 0 else "down"),
        "stop_loss": stop, "target1": t1, "target2": t2,
        "risk_per_share": round(risk, 8), "risk_pct": round(risk_pct, 6),
        "reward_risk_target1": params.target1_r, "reward_risk_target2": params.target2_r,
    }


def position_size(
    risk_budget: float,
    entry: float,
    stop_loss: float,
    lot_size: int = 1,
    max_notional: float | None = None,
) -> dict:
    """Calculate whole shares/lots from a rupee risk budget; no order is placed."""
    if not all(math.isfinite(x) and x > 0 for x in (risk_budget, entry, stop_loss)):
        raise ValueError("Risk budget, entry and stop-loss must be finite and positive.")
    if lot_size < 1:
        raise ValueError("lot_size must be at least 1.")
    per_unit_risk = abs(entry - stop_loss)
    if per_unit_risk <= 0:
        raise ValueError("Entry and stop-loss must differ.")
    quantity = math.floor(risk_budget / per_unit_risk / lot_size) * lot_size
    if max_notional is not None:
        if not math.isfinite(max_notional) or max_notional <= 0:
            raise ValueError("max_notional must be finite and positive.")
        quantity = min(quantity, math.floor(max_notional / entry / lot_size) * lot_size)
    quantity = max(0, quantity)
    return {
        "quantity": quantity, "lot_size": lot_size,
        "risk_per_unit": round(per_unit_risk, 8),
        "estimated_max_loss": round(quantity * per_unit_risk, 2),
        "notional": round(quantity * entry, 2), "risk_budget": risk_budget,
    }


def trail_stop(
    plan: Mapping[str, object],
    current_price: float,
    atr: float,
    current_stop: float | None = None,
    activation_r: float = 1.0,
    atr_multiple: float = 1.0,
    params: ExecutionParams = ExecutionParams(),
) -> float:
    """Return a one-way ATR trailing stop, activated after a favourable R move."""
    if not all(math.isfinite(x) and x > 0 for x in (current_price, atr)):
        raise ValueError("current_price and ATR must be finite and positive.")
    if activation_r < 0 or atr_multiple <= 0:
        raise ValueError("activation_r must be nonnegative and atr_multiple positive.")
    side = _side(str(plan["side"]))
    entry = float(plan.get("entry", plan.get("entry_trigger")))
    original_stop = float(plan["stop_loss"])
    stop_now = original_stop if current_stop is None else float(current_stop)
    risk = abs(entry - original_stop)
    favourable = (current_price - entry) * side
    if favourable < activation_r * risk:
        return stop_now
    candidate = current_price - side * atr_multiple * atr
    if side > 0:
        new_stop = max(stop_now, entry, candidate)
        return _price(new_stop, params.tick_size, "down")
    new_stop = min(stop_now, entry, candidate)
    return _price(new_stop, params.tick_size, "up")


def monitor_entry_bar(
    plan: Mapping[str, object],
    bar: Mapping[str, float],
    bar_time: time | datetime | None = None,
    params: ExecutionParams = ExecutionParams(),
) -> dict:
    """Conservatively evaluate one completed OHLC bar against an unfilled plan.

    This does not infer an intrabar fill. If a bar touches both the trigger and
    the stop, its price path is unknowable from OHLC and the result is AMBIGUOUS.
    """
    if plan.get("status") == "REJECTED":
        return {"status": "NO TRADE", "reason": str(plan.get("reason", "Plan rejected."))}
    try:
        high, low, close = (float(bar[k]) for k in ("High", "Low", "Close"))
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("bar needs numeric High, Low and Close.") from exc
    if not all(math.isfinite(x) and x > 0 for x in (high, low, close)):
        raise ValueError("Bar prices must be finite and positive.")
    if high < low or not low <= close <= high:
        raise ValueError("Invalid bar: require Low <= Close <= High.")
    now = bar_time.time() if isinstance(bar_time, datetime) else bar_time
    cutoff = time.fromisoformat(str(plan.get("last_entry_time", params.last_entry_time.strftime("%H:%M"))))
    if now is not None and now > cutoff:
        return {"status": "EXPIRED", "reason": "Entry cutoff has passed."}

    side = _side(str(plan["side"]))
    trigger = float(plan["entry_trigger"])
    limit = float(plan["entry_limit"])
    stop = float(plan["stop_loss"])
    if side > 0:
        stop_touched = low <= stop
        trigger_touched = high >= trigger
        chase_exceeded = high > limit
    else:
        stop_touched = high >= stop
        trigger_touched = low <= trigger
        chase_exceeded = low < limit

    if stop_touched and trigger_touched:
        return {"status": "AMBIGUOUS", "reason": "The same OHLC bar touched both entry trigger and stop; intrabar order is unknown. Do not assume a fill."}
    if stop_touched:
        return {"status": "INVALIDATED", "reason": "Stop level was touched before a confirmed entry."}
    if chase_exceeded:
        return {"status": "INVALIDATED", "reason": "Bar traded beyond the maximum permitted entry price."}
    if trigger_touched:
        return {"status": "TRIGGER TOUCHED", "reason": "Trigger was touched within the permitted range; verify live quote and fill manually."}
    return {"status": "WAITING", "reason": "Completed bar did not reach the entry trigger."}


def create_position_state(
    confirmed_fill: Mapping[str, object],
    quantity: int,
    params: ExecutionParams = ExecutionParams(),
) -> dict:
    """Create an in-memory paper position from a manually confirmed fill."""
    if not confirmed_fill.get("accepted"):
        raise ValueError("A position requires an accepted confirmed fill.")
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 1:
        raise ValueError("quantity must be a positive whole number.")
    side = _side(str(confirmed_fill["side"]))
    entry = float(confirmed_fill["entry"])
    stop = float(confirmed_fill["stop_loss"])
    target1 = float(confirmed_fill["target1"])
    target2 = float(confirmed_fill["target2"])
    if not all(math.isfinite(x) and x > 0 for x in (entry, stop, target1, target2)):
        raise ValueError("Position levels must be finite and positive.")
    if side > 0 and not stop < entry < target1 < target2:
        raise ValueError("Invalid long position level ordering.")
    if side < 0 and not target2 < target1 < entry < stop:
        raise ValueError("Invalid short position level ordering.")
    return {
        "status": "OPEN", "side": str(confirmed_fill["side"]).upper(),
        "entry": entry, "stop_loss": stop, "initial_stop_loss": stop,
        "target1": target1, "target2": target2,
        "quantity": quantity, "target1_hit": False,
        "entry_risk_per_unit": abs(entry - stop),
        "exit_time": params.exit_time.strftime("%H:%M"),
        "reason": "Paper position manually confirmed; no broker order was placed.",
    }


def monitor_position_bar(
    position: Mapping[str, object],
    bar: Mapping[str, float],
    bar_time: time | datetime | None = None,
    params: ExecutionParams = ExecutionParams(),
    atr: float | None = None,
    activation_r: float = 1.0,
    atr_multiple: float = 1.0,
) -> dict:
    """Update paper position state from a completed OHLC bar.

    If stop and target levels occur in the same bar, return REVIEW REQUIRED:
    OHLC does not disclose which level was reached first. No partial exit or
    fill is assumed; target milestones are observational only.
    """
    if position.get("status") != "OPEN":
        return {**dict(position), "event": "NO CHANGE",
                "reason": "Position is already closed or requires review."}
    try:
        high, low, close = (float(bar[k]) for k in ("High", "Low", "Close"))
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("bar needs numeric High, Low and Close.") from exc
    if not all(math.isfinite(x) and x > 0 for x in (high, low, close)):
        raise ValueError("Bar prices must be finite and positive.")
    if high < low or not low <= close <= high:
        raise ValueError("Invalid bar: require Low <= Close <= High.")

    side = _side(str(position["side"]))
    stop = float(position["stop_loss"])
    target1 = float(position["target1"])
    target2 = float(position["target2"])
    if activation_r < 0 or atr_multiple <= 0:
        raise ValueError("activation_r must be nonnegative and atr_multiple positive.")
    opened = bar.get("Open")
    if opened is not None:
        opened = float(opened)
        if not math.isfinite(opened) or opened <= 0:
            raise ValueError("Open price must be finite and positive.")
        # A gap through the stop exits at the opening price, not the stale stop.
        if (side > 0 and opened <= stop) or (side < 0 and opened >= stop):
            return {**dict(position), "status": "CLOSED",
                    "event": "GAP THROUGH STOP", "exit_reference": opened,
                    "reason": "The candle opened beyond the protective stop; simulated exit uses the worse opening price."}
    stop_hit = low <= stop if side > 0 else high >= stop
    t1_hit = high >= target1 if side > 0 else low <= target1
    t2_hit = high >= target2 if side > 0 else low <= target2
    if stop_hit and (t1_hit or t2_hit):
        return {**dict(position), "status": "REVIEW REQUIRED",
                "event": "AMBIGUOUS BAR",
                "reason": "The same completed bar touched the stop and a target. Intrabar order is unknown; reconcile against broker/exchange data."}
    if stop_hit:
        return {**dict(position), "status": "CLOSED",
                "event": "STOP TOUCHED",
                "exit_reference": stop,
                "reason": "Stop level touched on a completed bar; verify actual exit and slippage manually."}
    if t2_hit:
        return {**dict(position), "status": "CLOSED",
                "target1_hit": True, "event": "TARGET 2 TOUCHED",
                "exit_reference": target2,
                "reason": "Target 2 touched. This is a level alert, not a simulated or broker-confirmed exit."}
    if t1_hit and not bool(position.get("target1_hit", False)):
        updated = {**dict(position), "target1_hit": True,
                   "event": "TARGET 1 TOUCHED",
                   "reason": "Target 1 touched. Position remains open; no partial exit is assumed."}
    else:
        updated = {**dict(position), "event": "NO LEVEL HIT",
                   "reason": "Position remains open; no stop or target level was touched."}

    now = bar_time.time() if isinstance(bar_time, datetime) else bar_time
    exit_at = time.fromisoformat(str(position.get("exit_time", params.exit_time.strftime("%H:%M"))))
    if now is not None and now >= exit_at:
        return {**updated, "status": "CLOSED", "event": "TIME EXIT",
                "exit_reference": close,
                "reason": "Configured time exit reached; verify actual exit price manually."}
    if atr is not None and updated.get("target1_hit"):
        if not math.isfinite(atr) or atr <= 0:
            raise ValueError("atr must be finite and positive when supplied.")
        trailing_plan = {
            "side": updated["side"], "entry": updated["entry"],
            "stop_loss": updated["initial_stop_loss"],
        }
        new_stop = trail_stop(
            trailing_plan, close, atr,
            current_stop=float(updated["stop_loss"]),
            activation_r=activation_r, atr_multiple=atr_multiple, params=params,
        )
        if new_stop != float(updated["stop_loss"]):
            updated = {**updated, "stop_loss": new_stop,
                       "trailing_stop_active": True,
                       "reason": "Target 1 milestone recorded; ATR trailing stop tightened. Verify broker execution manually."}
    return {**updated, "status": "OPEN"}
