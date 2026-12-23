import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mprx_yahoo as Y  # noqa: E402


def _frame(index):
    return pd.DataFrame({
        "Open": [100.0] * len(index), "High": [101.0] * len(index),
        "Low": [99.0] * len(index), "Close": [100.5] * len(index),
        "Volume": [1000] * len(index),
    }, index=index)


def test_normalize_intraday_converts_timezone_to_ist_naive():
    idx = pd.date_range("2026-12-01 03:45", periods=2, freq="5min", tz="UTC")
    result = Y.normalize_intraday(_frame(idx))
    assert result.index.tz is None
    assert result.index[0] == pd.Timestamp("2026-12-01 09:15")


def test_normalize_intraday_deduplicates_and_sorts():
    idx = pd.DatetimeIndex(["2026-12-01 09:20", "2026-12-01 09:15", "2026-12-01 09:20"])
    result = Y.normalize_intraday(_frame(idx))
    assert result.index.is_monotonic_increasing
    assert result.index.is_unique
    assert len(result) == 2


def test_normalize_intraday_rejects_invalid_ohlc():
    frame = _frame(pd.date_range("2026-12-01 09:15", periods=1, freq="5min"))
    frame.iloc[0, frame.columns.get_loc("High")] = 90
    with pytest.raises(ValueError, match="invalid OHLC"):
        Y.normalize_intraday(frame)


def test_download_pair_aligns_exact_timestamps():
    base = pd.Timestamp("2026-12-01 09:15")
    stock = _frame(pd.DatetimeIndex([base, base + pd.Timedelta(minutes=5)]))
    nifty = _frame(pd.DatetimeIndex([base + pd.Timedelta(minutes=5), base + pd.Timedelta(minutes=10)]))
    calls = []
    def fake(ticker, start, end, interval):
        calls.append((ticker, start, end, interval))
        return stock if ticker == "ABC.NS" else nifty
    result = Y.download_pair("ABC.NS", "^NSEI", date(2026, 12, 1), date(2026, 12, 2),
                             downloader=fake)
    assert result["shared_candles"] == 1
    assert result["stock"].index.equals(result["nifty"].index)
    assert len(calls) == 2
    assert calls[0][3] == "5m"


def test_download_pair_rejects_too_wide_range():
    today = pd.Timestamp.now(tz="Asia/Kolkata").date()
    with pytest.raises(ValueError, match="maximum 59-day"):
        Y.download_pair("ABC.NS", "^NSEI", today - timedelta(days=59), today,
                        downloader=lambda *_: _frame(pd.DatetimeIndex([])))
