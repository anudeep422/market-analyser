import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mprx_signal_export as X  # noqa: E402


def test_build_record_preserves_real_decision_and_plan_values():
    decision = {"verdict": "BUY OK"}
    plan = {
        "verdict": "BUY OK", "status": "WAITING",
        "reason": "Setup levels calculated.",
        "signal_bar": {"High": 101.0, "Low": 99.0, "Close": 100.5},
        "execution": {"side": "BUY", "entry_trigger": 101.1,
                      "entry_limit": 101.35, "stop_loss": 98.8,
                      "target1": 103.4, "target2": 105.7, "risk_pct": 2.27},
    }
    row = X.build_signal_record(
        symbol="reliance", timeframe="5m",
        signal_time="2026-12-23T10:15:00+05:30",
        decision_result=decision, plan_result=plan, signal_bar=plan["signal_bar"], source="unit-test",
        published_at="2026-12-23T05:00:00+00:00",
    )
    assert row["symbol"] == "RELIANCE"
    assert row["plan_status"] == "WAITING"
    assert row["entry_trigger"] == 101.1
    assert row["research_only"] is True


def test_no_trade_record_does_not_invent_execution_levels():
    row = X.build_signal_record(
        symbol="TEST", timeframe="5m",
        signal_time="2026-12-23T10:15:00+05:30",
        decision_result={"verdict": "WAIT"},
        plan_result={"verdict": "WAIT", "status": "NO TRADE",
                     "reason": "Checklist not approved.", "execution": None},
        signal_bar={"High": 101.0, "Low": 99.0, "Close": 100.0}, source="unit-test", published_at="2026-12-23T05:00:00+00:00",
    )
    assert row["plan_status"] == "NO TRADE"
    assert row["entry_trigger"] == ""
    assert row["side"] == ""


def test_timestamp_must_include_timezone():
    with pytest.raises(ValueError, match="timezone"):
        X.build_signal_record(
            symbol="TEST", timeframe="5m", signal_time="2026-12-23T10:15:00",
            decision_result={}, plan_result={},
            signal_bar={"High": 101.0, "Low": 99.0, "Close": 100.0}, source="unit-test",
        )


def test_json_and_csv_export_use_versioned_stable_fields():
    row = X.build_signal_record(
        symbol="TEST", timeframe="5m",
        signal_time="2026-12-23T10:15:00+05:30",
        decision_result={"verdict": "WAIT"},
        plan_result={"verdict": "WAIT", "status": "NO TRADE",
                     "reason": "Not approved."},
        signal_bar={"High": 101.0, "Low": 99.0, "Close": 100.0}, source="unit-test", published_at="2026-12-23T05:00:00+00:00",
    )
    payload = json.loads(X.export_json([row]))
    assert payload["schema_version"] == "1.0"
    assert payload["research_only"] is True
    assert payload["signals"][0]["plan_status"] == "NO TRADE"
    csv_text = X.export_csv([row])
    assert "signal_id,symbol,timeframe" in csv_text
    assert "NO TRADE" in csv_text
