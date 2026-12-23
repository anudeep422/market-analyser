import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mprx_decision as D  # noqa: E402
import mprx_execution as M  # noqa: E402


PARAMS = M.ExecutionParams(min_risk_pct=0.05, max_risk_pct=2.0)
BAR = {"High": 101.0, "Low": 99.0, "Close": 100.5}


def test_only_buy_ok_creates_execution_plan():
    result = D.build_qualified_plan(
        {"verdict": "BUY OK", "checks": [{"name": "trend", "ok": True}]},
        BAR, 1.0, symbol="TEST", params=PARAMS,
    )
    assert result["status"] == "WAITING"
    assert result["execution"]["symbol"] == "TEST"
    assert result["execution"]["side"] == "BUY"
    assert result["checks"][0]["ok"] is True


def test_wait_and_dont_buy_fail_closed():
    for verdict in ("WAIT", "DON'T BUY", "UNKNOWN", ""):
        result = D.build_qualified_plan({"verdict": verdict}, BAR, 1.0, params=PARAMS)
        assert result["status"] == "NO TRADE"
        assert result["execution"] is None


def test_short_is_blocked_by_long_only_decision_engine():
    result = D.build_qualified_plan({"verdict": "BUY OK"}, BAR, 1.0,
                                    side="SELL", params=PARAMS)
    assert result["status"] == "NO TRADE"
    assert result["execution"] is None
    assert "long-only" in result["reason"]


def test_approved_decision_can_still_fail_execution_risk_validation():
    tight = M.ExecutionParams(min_risk_pct=5.0, max_risk_pct=6.0)
    result = D.build_qualified_plan({"verdict": "BUY OK"}, BAR, 1.0, params=tight)
    assert result["status"] == "REJECTED"
    assert result["execution"]["status"] == "REJECTED"
