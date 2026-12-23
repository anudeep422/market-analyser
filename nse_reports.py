"""Fetch the latest public NSE capital-market daily reports.

Uses the NSE daily-reports metadata endpoint. Downloads only published report
files, validates response content, and never bypasses authentication controls.
"""
from __future__ import annotations

from datetime import datetime
from io import BytesIO, StringIO
from urllib.parse import urljoin
import time
import zipfile

import pandas as pd
import requests

API_URL = "https://www.nseindia.com/api/daily-reports?key=CM"
BASE_URL = "https://nsearchives.nseindia.com/"
REPORT_KEYS = {
    "delivery": "CM-BHAVDATA-FULL",
    "bulk": "CM-BULK-DEAL",
    "block": "CM-BLOCK-DEAL",
}
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/132.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Referer": "https://www.nseindia.com/all-reports",
    "Origin": "https://www.nseindia.com",
}


def _date_key(item: dict) -> datetime:
    value = item.get("tradingDate", "")
    for fmt in ("%d-%b-%Y", "%d-%B-%Y"):
        try:
            return datetime.strptime(value, fmt)
        except (TypeError, ValueError):
            pass
    return datetime.min


def _csv_from_bytes(content: bytes) -> pd.DataFrame:
    if not content:
        return pd.DataFrame()
    if content[:2] == b"PK":
        with zipfile.ZipFile(BytesIO(content)) as archive:
            names = [n for n in archive.namelist() if n.lower().endswith(".csv")]
            if not names:
                raise ValueError("NSE ZIP did not contain a CSV file.")
            with archive.open(names[0]) as stream:
                return pd.read_csv(stream)
    if content.lstrip().startswith((b"<html", b"<!DOCTYPE", b"{")):
        raise ValueError("NSE returned HTML/JSON instead of a report file.")
    try:
        return pd.read_csv(BytesIO(content))
    except pd.errors.EmptyDataError:
        return pd.DataFrame()


def fetch_latest_reports(session=None, timeout: int = 25,
                         retries: int = 3, pause: float = 1.0) -> dict:
    """Return normalized delivery/deal frames and report provenance metadata.

    NSE's daily API lists current and previous trading-day files. The newest
    published file per report key is selected; absent/empty deal reports are
    represented by empty DataFrames rather than fabricated records.
    """
    if retries < 1:
        raise ValueError("retries must be at least 1.")
    client = session or requests.Session()
    client.headers.update(HEADERS)
    # NSE may require a browser session before serving the report metadata.
    for landing in ("https://www.nseindia.com/", "https://www.nseindia.com/all-reports"):
        try:
            client.get(landing, timeout=timeout)
        except requests.RequestException:
            pass
        time.sleep(max(0.0, pause))
    last_error = None
    metadata = None
    for attempt in range(retries):
        try:
            response = client.get(API_URL, timeout=timeout)
            response.raise_for_status()
            metadata = response.json()
            break
        except (requests.RequestException, ValueError) as exc:
            last_error = exc
            if attempt + 1 < retries:
                time.sleep(max(0.0, pause) * (attempt + 1))
    if metadata is None:
        raise RuntimeError(f"Could not retrieve NSE daily report metadata: {last_error}")
    available = list(metadata.get("CurrentDay", [])) + list(metadata.get("PreviousDay", []))
    result = {
        "delivery": pd.DataFrame(),
        "bulk": pd.DataFrame(),
        "block": pd.DataFrame(),
        "sources": {},
        "warnings": [],
    }
    for name, key in REPORT_KEYS.items():
        candidates = [x for x in available if x.get("fileKey") == key]
        if not candidates:
            result["warnings"].append(f"{name}: report not published in current/previous day metadata.")
            continue
        item = max(candidates, key=_date_key)
        path = str(item.get("filePath", ""))
        filename = str(item.get("fileActlName", ""))
        if not path or not filename:
            result["warnings"].append(f"{name}: report metadata did not include a download path.")
            continue
        url = urljoin(path if path.endswith("/") else path + "/", filename)
        content = None
        for attempt in range(retries):
            try:
                response = client.get(url, timeout=timeout)
                response.raise_for_status()
                content = response.content
                break
            except requests.RequestException as exc:
                last_error = exc
                if attempt + 1 < retries:
                    time.sleep(max(0.0, pause) * (attempt + 1))
        if content is None:
            result["warnings"].append(f"{name}: download failed after {retries} attempts ({last_error}).")
            continue
        try:
            frame = _csv_from_bytes(content)
        except (ValueError, zipfile.BadZipFile, pd.errors.ParserError) as exc:
            result["warnings"].append(f"{name}: report could not be parsed ({exc}).")
            continue
        result[name] = frame
        result["sources"][name] = {
            "file_key": key,
            "file_name": filename,
            "trading_date": item.get("tradingDate"),
            "file_size": item.get("fileSize"),
            "url": url,
            "rows": int(len(frame)),
        }
    if result["delivery"].empty:
        result["warnings"].append("No delivery/bhavdata rows were downloaded; do not update historical delivery data.")
    return result
