import pandas as pd

import mprx_data_quality as Q


def bars(times, *, base=100.0):
    idx = pd.to_datetime(times)
    return pd.DataFrame({
        "Open": [base] * len(idx),
        "High": [base + 1] * len(idx),
        "Low": [base - 1] * len(idx),
        "Close": [base + 0.5] * len(idx),
        "Volume": [1000] * len(idx),
    }, index=idx)


def test_valid_partial_session_passes_without_assuming_full_day():
    frame = bars(["2026-12-22 09:15", "2026-12-22 09:20", "2026-12-22 09:25"])
    result = Q.assess_frame(frame)
    assert result["status"] == "PASS"
    assert result["sessions"] == 1
    assert result["missing_intervals"] == 0


def test_missing_intraday_candle_is_warning():
    frame = bars(["2026-12-22 09:15", "2026-12-22 09:25"])
    result = Q.assess_frame(frame)
    assert result["status"] == "WARNING"
    assert result["missing_intervals"] == 1


def test_duplicate_timestamp_is_rejected():
    frame = bars(["2026-12-22 09:15", "2026-12-22 09:15"])
    result = Q.assess_frame(frame)
    assert result["status"] == "REJECT"
    assert result["duplicates"] == 1


def test_out_of_session_timestamp_is_rejected():
    frame = bars(["2026-12-22 09:10"])
    result = Q.assess_frame(frame)
    assert result["status"] == "REJECT"
    assert result["out_of_session"] == 1


def test_invalid_ohlc_is_rejected():
    frame = bars(["2026-12-22 09:15"])
    frame.loc[frame.index[0], "High"] = 99.0
    result = Q.assess_frame(frame)
    assert result["status"] == "REJECT"
    assert result["invalid_ohlc"] == 1


def test_negative_volume_is_rejected():
    frame = bars(["2026-12-22 09:15"])
    frame.loc[frame.index[0], "Volume"] = -1
    result = Q.assess_frame(frame)
    assert result["status"] == "REJECT"
    assert result["invalid_ohlc"] == 1


def test_weekend_candle_is_rejected():
    frame = bars(["2026-12-19 09:15"])
    result = Q.assess_frame(frame)
    assert result["status"] == "REJECT"
    assert result["weekend_rows"] == 1


def test_off_grid_timestamp_is_rejected():
    frame = bars(["2026-12-22 09:17"])
    result = Q.assess_frame(frame)
    assert result["status"] == "REJECT"
    assert result["off_grid"] == 1


def test_pair_alignment_reports_mismatched_timestamps():
    stock = bars(["2026-12-22 09:15", "2026-12-22 09:20"])
    nifty = bars(["2026-12-22 09:15", "2026-12-22 09:25"])
    result = Q.assess_pair(stock, nifty)
    assert result["status"] == "WARNING"
    assert result["shared_timestamps"] == 1
    assert result["alignment_pct"] < 100
    assert any("Timestamp mismatch" in issue for issue in result["issues"])


def test_timezone_aware_timestamps_are_converted_to_ist():
    idx = pd.date_range("2026-12-22 03:45", periods=2, freq="5min", tz="UTC")
    frame = bars(idx)
    result = Q.assess_frame(frame)
    assert result["first_timestamp"].startswith("2026-12-22 09:15:00")
    assert result["status"] == "PASS"


def test_overnight_boundary_is_not_reported_as_missing_intraday_bars():
    frame = bars([
        "2026-12-22 15:25",
        "2026-12-23 09:15",
        "2026-12-23 09:20",
    ])
    result = Q.assess_frame(frame)
    assert result["status"] == "PASS"
    assert result["sessions"] == 2
    assert result["gap_count"] == 0
    assert result["missing_intervals"] == 0


def test_missing_candle_is_still_detected_within_second_session():
    frame = bars([
        "2026-12-22 15:25",
        "2026-12-23 09:15",
        "2026-12-23 09:25",
    ])
    result = Q.assess_frame(frame)
    assert result["status"] == "WARNING"
    assert result["gap_count"] == 1
    assert result["missing_intervals"] == 1
