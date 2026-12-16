"""Morning briefing: global cues, news headlines (tagged by likely effect on Indian stocks) and NIFTY levels.

build() collects everything into one dict; scripts/morning_brief.py saves it to reports/morning_brief.json
every weekday morning (GitHub Actions), and the app's "Morning briefing" page shows it.

The headline tags come from simple keyword rules, not real understanding. They are a quick guide only.
"""

from __future__ import annotations

import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

import pandas as pd

IST = ZoneInfo("Asia/Kolkata")

# (label, Yahoo symbol, what a rise means for Indian stocks: +1 good, -1 bad)
CUES = [
    ("S&P 500 (US)", "^GSPC", 1), ("Nasdaq (US tech)", "^IXIC", 1), ("Dow Jones (US)", "^DJI", 1),
    ("Nikkei (Japan)", "^N225", 1), ("Hang Seng (Hong Kong)", "^HSI", 1), ("Kospi (Korea)", "^KS11", 1),
    ("Brent crude oil", "BZ=F", -1), ("US dollar index", "DX-Y.NYB", -1), ("USD/INR (rupee)", "INR=X", -1),
    ("US 10-year yield", "^TNX", -1), ("Gold", "GC=F", 0), ("India VIX (fear)", "^INDIAVIX", -1),
]

FEEDS = {
    "India": "https://news.google.com/rss/search?q=Nifty+OR+Sensex+when:1d&hl=en-IN&gl=IN&ceid=IN:en",
    "Global": "https://news.google.com/rss/search?q=(Fed+OR+%22Wall+Street%22+OR+crude+OR+%22Asian+markets%22)+when:1d"
              "&hl=en-IN&gl=IN&ceid=IN:en",
}

# keyword -> score. Positive = usually good for Indian stocks, negative = usually bad.
GOOD = {"rally": 1, "surge": 1, "jump": 1, "gain": 1, "gains": 1, "record high": 1, "rate cut": 2, "cuts rate": 2,
        "fii buying": 2, "fpi buying": 2, "inflows": 1, "crude falls": 1, "oil falls": 1, "oil prices fall": 1,
        "rupee rises": 1, "rupee gains": 1, "upgrade": 1, "beats estimates": 1, "ceasefire": 1, "soars": 1,
        "rebound": 1, "recovers": 1, "higher": 1, "rises": 1, "up ": 0}
BAD = {"fall": 1, "falls": 1, "slump": 1, "crash": 2, "plunge": 2, "tumble": 1, "decline": 1, "drop": 1,
       "rate hike": 2, "hikes rate": 2, "hawkish": 2, "fii selling": 2, "fpi selling": 2, "outflow": 1,
       "crude rises": 1, "oil jumps": 1, "oil surges": 1, "rupee falls": 1, "rupee record low": 2,
       "record low": 1, "war": 2, "attack": 1, "tariff": 1, "sanction": 1, "recession": 2, "inflation": 1,
       "downgrade": 1, "selloff": 2, "sell-off": 2, "weak": 1, "lower": 1, "slips": 1, "sinks": 1}


def tag(title: str) -> tuple[str, int]:
    """Return ("positive"|"negative"|"neutral", score) for one headline."""
    t = " " + re.sub(r"\s+", " ", title.lower()) + " "
    good = sum(v for k, v in GOOD.items() if k in t)
    bad = sum(v for k, v in BAD.items() if k in t)
    s = good - bad
    return ("positive" if s > 0 else "negative" if s < 0 else "neutral"), s


def parse_feed(xml_text: str, limit: int = 8) -> list[dict]:
    """Headlines from an RSS document, newest first, duplicates removed."""
    out, seen = [], set()
    root = ET.fromstring(xml_text)
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        src = (it.findtext("source") or "").strip()
        if src and title.endswith(" - " + src):
            title = title[: -len(src) - 3].strip()
        key = title.lower()[:60]
        if not title or key in seen:
            continue
        seen.add(key)
        when = it.findtext("pubDate") or ""
        try:
            ts = parsedate_to_datetime(when).astimezone(IST)
        except (TypeError, ValueError):
            ts = None
        mood, score = tag(title)
        out.append({"title": title, "source": src, "link": (it.findtext("link") or "").strip(),
                    "time": ts.strftime("%d %b %H:%M") if ts else "", "_ts": ts.timestamp() if ts else 0,
                    "mood": mood, "score": score})
    out.sort(key=lambda r: -r["_ts"])
    for r in out:
        r.pop("_ts")
    return out[:limit]


def fetch_news(timeout: int = 15) -> dict[str, list[dict]]:
    news = {}
    for name, url in FEEDS.items():
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (market-brief)"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                news[name] = parse_feed(r.read().decode("utf-8", "replace"))
        except Exception as e:  # noqa: BLE001
            print("news fetch failed", name, repr(e))
            news[name] = []
    return news


def fetch_cues() -> list[dict]:
    import yfinance as yf
    rows = []
    for label, sym, sign in CUES:
        try:
            h = yf.Ticker(sym).history(period="7d", interval="1d", auto_adjust=False)["Close"].dropna()
            if len(h) < 2:
                continue
            chg = (h.iloc[-1] / h.iloc[-2] - 1) * 100
            effect = "neutral" if sign == 0 or abs(chg) < 0.25 else ("positive" if chg * sign > 0 else "negative")
            rows.append({"name": label, "symbol": sym, "last": round(float(h.iloc[-1]), 2),
                         "change_pct": round(float(chg), 2), "as_of": str(h.index[-1].date()), "effect": effect})
        except Exception as e:  # noqa: BLE001
            print("cue failed", sym, repr(e))
    return rows


def nifty_levels(daily: pd.DataFrame) -> dict:
    """Classic pivots and CPR for the next session from NIFTY daily bars (last row = latest finished day)."""
    import srt
    d = daily[["Open", "High", "Low", "Close"]].dropna()
    h, l, c = (float(d[k].iloc[-1]) for k in ("High", "Low", "Close"))
    p = (h + l + c) / 3
    bc = (h + l) / 2
    tc = 2 * p - bc
    # SRT's rank for the NEXT session: add a placeholder day after the last one (its own prices are not
    # used by the rank, which looks only at earlier days' CPR widths), same rule as the SRT page
    x = d.copy()
    x.index = pd.DatetimeIndex(x.index).normalize()
    x.loc[x.index[-1] + pd.Timedelta(days=1)] = [c, c, c, c]
    r = srt.daily_context_from_daily(x).cpr_rank.iloc[-1]
    rank = None if pd.isna(r) else round(float(r) * 100, 1)
    return {"based_on": str(d.index[-1].date()), "prev_high": round(h, 2), "prev_low": round(l, 2),
            "prev_close": round(c, 2), "pivot": round(p, 2), "cpr_low": round(min(bc, tc), 2),
            "cpr_high": round(max(bc, tc), 2), "r1": round(2 * p - l, 2), "s1": round(2 * p - h, 2),
            "r2": round(p + h - l, 2), "s2": round(p - (h - l), 2), "cpr_pct": rank,
            "trend_friendly": bool(rank is not None and rank <= 50)}


def mood_summary(cues: list[dict], news: dict[str, list[dict]]) -> dict:
    pos = sum(1 for c in cues if c["effect"] == "positive") + sum(
        1 for v in news.values() for n in v if n["mood"] == "positive")
    neg = sum(1 for c in cues if c["effect"] == "negative") + sum(
        1 for v in news.values() for n in v if n["mood"] == "negative")
    if pos >= neg + 3:
        label, text = "positive", "Mostly good cues. A higher start is more likely, but the open can still reverse."
    elif neg >= pos + 3:
        label, text = "negative", "Mostly weak cues. A lower or cautious start is more likely. Wait for the first 30 minutes."
    else:
        label, text = "mixed", "Mixed cues. No clear direction from the news; let the first 30 minutes show the way."
    return {"label": label, "positive": pos, "negative": neg, "text": text}


def fill_missing_days(daily: pd.DataFrame, intraday: pd.DataFrame, now: datetime | None = None) -> pd.DataFrame:
    """Yahoo sometimes leaves out a whole session from the NIFTY daily history. Rebuild such days from 5-minute
    candles (finished sessions only: a day before today, or today after 15:30 IST)."""
    if intraday is None or intraday.empty:
        return daily
    m = intraday.copy()
    if m.index.tz is not None:
        m.index = m.index.tz_convert("Asia/Kolkata").tz_localize(None)
    now = pd.Timestamp(now or datetime.now(IST)).tz_localize(None) if pd.Timestamp(now or datetime.now(IST)).tzinfo else pd.Timestamp(now)
    have = set(pd.DatetimeIndex(daily.index).normalize())
    rows = {}
    for day, g in m.groupby(m.index.normalize()):
        if day in have or (day >= now.normalize() and now.time() < pd.Timestamp("15:30").time()):
            continue
        rows[day] = {"Open": g.Open.iloc[0], "High": g.High.max(), "Low": g.Low.min(), "Close": g.Close.iloc[-1]}
    if not rows:
        return daily
    add = pd.DataFrame.from_dict(rows, orient="index")
    out = pd.concat([daily, add.reindex(columns=daily.columns)]).sort_index()
    return out[~out.index.duplicated(keep="first")]


def build(now: datetime | None = None) -> dict:
    import yfinance as yf
    now = now or datetime.now(IST)
    cues = fetch_cues()
    news = fetch_news()
    lv = {}
    try:
        dly = yf.Ticker("^NSEI").history(period="1y", interval="1d", auto_adjust=False)
        dly.index = dly.index.tz_localize(None)
        try:
            dly = fill_missing_days(dly, yf.Ticker("^NSEI").history(period="5d", interval="5m"), now)
        except Exception as e:  # noqa: BLE001
            print("intraday fill failed", repr(e))
        if now.hour < 16 and len(dly) and dly.index[-1].date() == now.date():
            dly = dly.iloc[:-1]          # before the close, today's bar is not finished: use yesterday's
        lv = nifty_levels(dly)
    except Exception as e:  # noqa: BLE001
        print("nifty levels failed", repr(e))
    return {"made_at": now.strftime("%Y-%m-%d %H:%M"), "date": now.strftime("%Y-%m-%d"),
            "cues": cues, "news": news, "nifty": lv, "mood": mood_summary(cues, news)}
