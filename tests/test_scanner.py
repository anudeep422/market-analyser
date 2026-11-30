import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import scanner as SC


def test_quality_report_accepts_valid_ohlcv():
    idx = pd.date_range("2026-11-02", periods=2, freq="D")
    d = pd.DataFrame({"Open":[10, 11], "High":[12, 13], "Low":[9, 10],
                      "Close":[11, 12], "Volume":[100, 120]}, index=idx)
    result = SC.quality_report(d)
    assert result["ok"] is True
    assert result["duplicates"] == 0
    assert result["invalid_ohlc"] == 0


def test_quality_report_flags_bad_ohlc_and_duplicate_time():
    idx = pd.DatetimeIndex(["2026-11-02", "2026-11-02"])
    d = pd.DataFrame({"Open":[10, 10], "High":[9, 12], "Low":[8, 9],
                      "Close":[10, 11], "Volume":[100, -1]}, index=idx)
    result = SC.quality_report(d)
    assert result["ok"] is False
    assert result["duplicates"] == 1
    assert result["invalid_ohlc"] == 2


def test_quality_report_handles_empty_frame():
    assert SC.quality_report(pd.DataFrame())["ok"] is False
