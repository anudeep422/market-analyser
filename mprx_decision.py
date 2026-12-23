"""Bridge tested decision checks to MPR-X trigger-based execution plans.

This adapter is deliberately fail-closed: an execution plan is created only
when the upstream decision engine returns BUY OK. It never places orders.
"""
from __future__ import annotations

from typing import Mapping

import mprx_execution as M


def build_qualified_plan(
    decision_result: Mapping[str, object],
    signal_bar: Mapping[str, float],
    atr: float,
    *,
    symbol: str = "",
    side: str = "BUY",
    swing_low: float | None = None,
    swing_high: float | None = None,
    params: M.ExecutionParams = M.ExecutionParams(),
) -> dict:
    """Convert a passing decision result into an MPR-X plan.

    WAIT and DON'T BUY are blocked. The current decision checklist is long-only,
    so SELL/SHORT is blocked rather than silently treating it as a qualified setup.
    """
    verdict = str(decision_result.get("verdict", "")).strip().upper()
    if verdict != "BUY OK":
        return {
            "status": "NO TRADE",
            "verdict": verdict or "UNKNOWN",
            "reason": "Decision checklist has not approved this setup; no execution plan created.",
            "checks": decision_result.get("checks", []),
            "execution": None,
        }

    if str(side).strip().upper() not in {"BUY", "LONG"}:
        return {
            "status": "NO TRADE",
            "verdict": verdict,
            "reason": "The connected decision checklist is long-only; short execution is not qualified.",
            "checks": decision_result.get("checks", []),
            "execution": None,
        }

    plan = M.build_plan(
        signal_bar=signal_bar,
        side="BUY",
        atr=atr,
        swing_low=swing_low,
        params=params,
        symbol=symbol,
    )
    return {
        "status": plan["status"],
        "verdict": verdict,
        "reason": plan["reason"],
        "checks": decision_result.get("checks", []),
        "execution": plan,
    }
