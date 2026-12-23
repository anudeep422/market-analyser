"""Stable MPR-X paper-signal export schema.

This module serializes outputs supplied by the existing decision/execution
engine. It does not discover market signals, fetch prices, or place orders.
"""
from __future__ import annotations

import csv
import io
import json
from datetime import datetime, timezone
from typing import Mapping, Sequence


SCHEMA_VERSION = "1.0"
FIELDS = (
    "schema_version", "signal_id", "symbol", "timeframe", "signal_time",
    "published_at", "decision_verdict", "plan_status", "side",
    "signal_high", "signal_low", "signal_close", "entry_trigger",
    "entry_limit", "stop_loss", "target1", "target2", "risk_pct",
    "reason", "source", "research_only",
)


def build_signal_record(
    *,
    symbol: str,
    timeframe: str,
    signal_time: str,
    decision_result: Mapping[str, object],
    plan_result: Mapping[str, object],
    source: str,
    published_at: str | None = None,
) -> dict:
    """Create one auditable record from an existing MPR-X decision and plan."""
    symbol = str(symbol).strip().upper()
    timeframe = str(timeframe).strip()
    source = str(source).strip()
    if not symbol or not timeframe or not source:
        raise ValueError("symbol, timeframe and source are required.")
    try:
        signal_dt = datetime.fromisoformat(str(signal_time).replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("signal_time must be an ISO-8601 timestamp.") from exc
    if signal_dt.tzinfo is None:
        raise ValueError("signal_time must include a timezone offset.")
    published = published_at or datetime.now(timezone.utc).isoformat()
    try:
        published_dt = datetime.fromisoformat(published.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("published_at must be an ISO-8601 timestamp.") from exc
    if published_dt.tzinfo is None:
        raise ValueError("published_at must include a timezone offset.")

    execution = plan_result.get("execution")
    execution = execution if isinstance(execution, Mapping) else {}
    bar = plan_result.get("signal_bar")
    bar = bar if isinstance(bar, Mapping) else {}
    verdict = str(plan_result.get("verdict", decision_result.get("verdict", "UNKNOWN")))
    status = str(plan_result.get("status", "NO TRADE"))
    identity = f"{symbol}|{timeframe}|{signal_dt.isoformat()}|{verdict}|{status}"
    return {
        "schema_version": SCHEMA_VERSION,
        "signal_id": identity,
        "symbol": symbol,
        "timeframe": timeframe,
        "signal_time": signal_dt.isoformat(),
        "published_at": published_dt.isoformat(),
        "decision_verdict": verdict,
        "plan_status": status,
        "side": execution.get("side", ""),
        "signal_high": bar.get("High", ""),
        "signal_low": bar.get("Low", ""),
        "signal_close": bar.get("Close", execution.get("signal_close", "")),
        "entry_trigger": execution.get("entry_trigger", ""),
        "entry_limit": execution.get("entry_limit", ""),
        "stop_loss": execution.get("stop_loss", ""),
        "target1": execution.get("target1", ""),
        "target2": execution.get("target2", ""),
        "risk_pct": execution.get("risk_pct", ""),
        "reason": str(plan_result.get("reason", "")),
        "source": source,
        "research_only": True,
    }


def export_json(records: Sequence[Mapping[str, object]]) -> str:
    """Return a versioned JSON document, preserving NO TRADE records."""
    rows = [{key: row.get(key, "") for key in FIELDS} for row in records]
    return json.dumps({"schema_version": SCHEMA_VERSION, "research_only": True,
                       "signals": rows}, indent=2, default=str)


def export_csv(records: Sequence[Mapping[str, object]]) -> str:
    """Return a CSV using the stable schema field order."""
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=FIELDS, extrasaction="ignore")
    writer.writeheader()
    for row in records:
        writer.writerow({key: row.get(key, "") for key in FIELDS})
    return stream.getvalue()
