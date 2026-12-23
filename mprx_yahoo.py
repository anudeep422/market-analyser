"""Yahoo Finance 5-minute historical data helpers for MPR-X research.

Yahoo intraday retention is limited (typically about 60 calendar days).
This module validates the requested window, normalizes candles to naive IST,
and aligns stock/NIFTY bars on exact timestamps. It never fabricates candles.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Callable

import numpy as np
import pandas as pd
import yfinance as yf

MAX_LOOKBACK_DAYS = 59
INTERVAL = "5m"
REQUIRED_COLUMNS = ("Open", "High", "Low", "Close", "Volume")


def normalize_intraday(frame: pd.DataFrame, label: str = "Yahoo") -> pd.DataFrame:
    """Return validated, sorted OHLCV candles indexed by naive Asia/Kolkata time."""
    if frame is None or not isinstance(frame, pd.DataFrame) or frame.empty:
        return pd.DataFrame(columns=list(REQUIRED_COLUMNS),
                            index=pd.DatetimeIndex([], name="Datetime"))
    out = frame.copy()
    if isinstance(out.columns, pd.MultiIndex):
        out.columns = [next((str(x) for x in col if str(x) in REQUIRED_COLUMNS), str(col[-1]))
                       for col in out.columns]
    out.columns = [str(c).strip().title() for c in out.columns]
    missing = set(REQUIRED_COLUMNS).difference(out.columns)
    if missing:
        raise ValueError(f"{label} data missing columns: {', '.join(sorted(missing))}.")
    out = out.loc[:, list(REQUIRED_COLUMNS)].copy()
    idx = pd.DatetimeIndex(pd.to_datetime(out.index, errors="coerce"))
    if idx.isna().any():
        raise ValueError(f"{label} data contains invalid timestamps.")
    if idx.tz is not None:
        idx = idx.tz_convert("Asia/Kolkata").tz_localize(None)
    out.index = idx
    out.index.name = "Datetime"
    for col in REQUIRED_COLUMNS:
        out[col] = pd.to_numeric(out[col], errors="coerce")
    out = out.dropna(subset=["Open", "High", "Low", "Close", "Volume"])
    out = out[~out.index.duplicated(keep="last")].sort_index()
    if out.empty:
        return out
    prices = out[["Open", "High", "Low", "Close"]].to_numpy(dtype=float)
    volume = out["Volume"].to_numpy(dtype=float)
    if not np.isfinite(prices).all() or (prices <= 0).any():
        raise ValueError(f"{label} OHLC prices must be finite and positive.")
    if not np.isfinite(volume).all() or (volume < 0).any():
        raise ValueError(f"{label} volume must be finite and nonnegative.")
    invalid = ((out["High"] < out["Low"]) | (out["High"] < out["Open"]) |
               (out["High"] < out["Close"]) | (out["Low"] > out["Open"]) |
               (out["Low"] > out["Close"]))
    if invalid.any():
        raise ValueError(f"{label} contains invalid OHLC candles.")
    return out


def _as_date(value: date | datetime | str) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value))


def download_pair(
    stock_ticker: str,
    nifty_ticker: str,
    start_date: date | datetime | str,
    end_date: date | datetime | str,
    *,
    downloader: Callable | None = None,
) -> dict:
    """Download and align stock/NIFTY 5-minute data for an inclusive date range.

    downloader(ticker, start, end, interval) may be injected for deterministic
    tests. Yahoo's end timestamp is exclusive, so the selected end date is
    extended by one day for the request.
    """
    start, end = _as_date(start_date), _as_date(end_date)
    if start > end:
        raise ValueError("start_date must be on or before end_date.")
    today = pd.Timestamp.now(tz="Asia/Kolkata").date()
    if end > today:
        raise ValueError("end_date cannot be in the future.")
    if (end - start).days >= MAX_LOOKBACK_DAYS:
        raise ValueError(f"Yahoo 5-minute history is limited to a maximum {MAX_LOOKBACK_DAYS}-day date span.")
    if not str(stock_ticker).strip() or not str(nifty_ticker).strip():
        raise ValueError("Both stock and NIFTY Yahoo tickers are required.")

    def fetch(ticker: str) -> pd.DataFrame:
        if downloader is not None:
            raw = downloader(ticker, start.isoformat(), (end + timedelta(days=1)).isoformat(), INTERVAL)
        else:
            raw = yf.Ticker(ticker).history(
                start=start.isoformat(), end=(end + timedelta(days=1)).isoformat(),
                interval=INTERVAL, auto_adjust=False, actions=False, prepost=False,
            )
        return normalize_intraday(raw, ticker)

    stock = fetch(str(stock_ticker).strip().upper())
    nifty = fetch(str(nifty_ticker).strip().upper())
    shared = stock.index.intersection(nifty.index)
    stock = stock.loc[shared].copy()
    nifty = nifty.loc[shared].copy()
    return {
        "stock": stock, "nifty": nifty,
        "shared_candles": int(len(shared)),
        "stock_ticker": str(stock_ticker).strip().upper(),
        "nifty_ticker": str(nifty_ticker).strip().upper(),
        "interval": INTERVAL,
        "start_date": start.isoformat(), "end_date": end.isoformat(),
    }
