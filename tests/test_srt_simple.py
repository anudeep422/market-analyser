import pandas as pd

import day_range as DR
import srt_simple as SS


def stt(**kw):
    base = {"narrow": True, "trending": True, "position": "FLAT", "stop": None, "expiry": False, "close": 100.0,
            "time": pd.Timestamp("2026-12-08 10:30"), "or_h": 102.0, "or_l": 98.0, "twap": 100.5, "signals_today": 0}
    base.update(kw)
    return base


NONE = pd.DataFrame(columns=["side", "entry", "entry_time", "exit", "exit_time", "pct", "open"])


def trade(side, entry, et, exit_, xt, pct, open_=False):
    return pd.DataFrame([{"side": side, "entry": entry, "entry_time": pd.Timestamp(et), "exit": exit_,
                          "exit_time": pd.Timestamp(xt), "pct": pct, "open": open_}])


def test_sit_out_day():
    v = SS.simple_view(stt(narrow=False), 20, NONE)
    assert "NO TRADE TODAY" in v["title"]


def test_wait_with_trigger_prices():
    v = SS.simple_view(stt(), 20, NONE)
    assert v["title"].startswith("WAIT")
    assert any("above ₹102.00" in x for x in v["lines"]) and any("below ₹98.00" in x for x in v["lines"])


def test_opening_range_forming():
    assert "09:45" in SS.simple_view(stt(), 3, NONE)["title"]


def test_lunch_and_late_and_expiry():
    assert "lunch" in SS.simple_view(stt(time=pd.Timestamp("2026-12-08 12:30")), 40, NONE)["title"]
    assert "14:45" in SS.simple_view(stt(time=pd.Timestamp("2026-12-08 14:50")), 66, NONE)["title"]
    assert "expiry" in SS.simple_view(stt(expiry=True, time=pd.Timestamp("2026-12-08 13:40")), 54, NONE)["title"]


def test_in_short_trade_shows_entry_and_stop():
    dt = trade(-1, 2588.2, "2026-12-08 10:15", float("nan"), "2026-12-08 11:00", 0.0, open_=True)
    v = SS.simple_view(stt(position="SHORT", stop=2601.5, close=2570.0), 30, dt)
    assert v["title"] == "SELL trade is ON" and v["kind"] == "error"
    assert any("2,588.20" in x for x in v["lines"]) and any("2,601.50" in x for x in v["lines"])


def test_signal_just_fired_without_fill_yet():
    v = SS.simple_view(stt(position="LONG", stop=95.0), 20, NONE)
    assert v["title"] == "BUY trade is ON" and "next candle" in v["lines"][0]


def test_done_for_day_lists_trades():
    dt = pd.concat([trade(1, 100, "2026-12-08 10:00", 101, "2026-12-08 11:00", 0.9),
                    trade(-1, 101, "2026-12-08 11:30", 100, "2026-12-08 13:30", 0.9)])
    v = SS.simple_view(stt(signals_today=2, time=pd.Timestamp("2026-12-08 13:35")), 52, dt)
    assert "DONE FOR TODAY" in v["title"] and len([x for x in v["lines"] if x.startswith("•")]) == 2


def test_past_day_summary():
    dt = trade(-1, 2588.2, "2026-12-08 10:15", 2574.2, "2026-12-08 13:05", 0.44)
    v = SS.simple_view(stt(), 75, dt, is_latest=False)
    assert v["title"] == "That day: 1 trade(s)" and "2,574.20" in v["lines"][0]


def test_public_wording_is_neutral():
    dt = trade(-1, 2588.2, "2026-12-08 10:15", float("nan"), "2026-12-08 11:00", 0.0, open_=True)
    for v in (SS.simple_view(stt(position="SHORT", stop=2601.5), 30, dt, public=True),
              SS.simple_view(stt(), 20, NONE, public=True), SS.simple_view(stt(narrow=False), 20, NONE, public=True)):
        text = v["title"] + " " + " ".join(v["lines"])
        for word in ("BUY ", "SELL ", "Stop-loss", "Move your", "Don't trade", "WAIT"):
            assert word not in text, (word, text)


def test_expected_range():
    idx = pd.date_range("2026-11-01", periods=25, freq="B")
    daily = pd.DataFrame({"High": 102.0, "Low": 98.0, "Close": 100.0}, index=idx)
    r = DR.expected_range(daily, idx[-1], 200.0, 203.0, 199.0)
    assert abs(r["avg_pct"] - 4.0) < 1e-9 and abs(r["points"] - 8.0) < 1e-9
    assert r["low"] == 192.0 and r["high"] == 208.0 and abs(r["used_pct"] - 50.0) < 1e-9
    assert DR.expected_range(daily.head(5), idx[-1], 200, 201, 199) is None
