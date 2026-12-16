import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import market_breadth as MBR  # noqa: E402
import srt as SRT  # noqa: E402
import srt_simple as SS  # noqa: E402
import stock_check as SC  # noqa: E402
import daily_review as DR  # noqa: E402
import weekly_report as W  # noqa: E402

P = SRT.Params()
SHORT = {"time": pd.Timestamp("2026-12-14 11:40"), "narrow": True, "cpr_pct": 15.0, "position": "SHORT",
         "stop": 2490.0, "or_h": 2517.8, "or_l": 2484.0, "twap": 2486.0, "close": 2478.0, "signals_today": 1,
         "expiry": False, "atr": 4.7}


def _open(entry=2478.5, at="2026-12-14 11:40"):
    return pd.DataFrame({"open": [True], "pct": [0.0], "entry": [entry], "entry_time": [pd.Timestamp(at)]})


def test_late_note_levels():
    assert SS.late_note(SHORT, _open(), P) is None                       # entry candle is the latest: on time
    ok = SS.late_note({**SHORT, "time": pd.Timestamp("2026-12-14 11:50"), "close": 2476.0}, _open(), P)
    assert ok["level"] == "ok" and "11:40" in ok["text"]
    lunch = SS.late_note({**SHORT, "time": pd.Timestamp("2026-12-14 12:00"), "close": 2475.5}, _open(), P)
    assert lunch["level"] == "block"
    chase = SS.late_note({**SHORT, "time": pd.Timestamp("2026-12-14 11:55"), "close": 2460.0}, _open(), P)
    assert chase["level"] == "chase" and chase["move"] > 0
    against = SS.late_note({**SHORT, "time": pd.Timestamp("2026-12-14 11:55"), "close": 2485.0}, _open(), P)
    assert against["level"] == "ok" and against["move"] < 0
    assert SS.late_note({**SHORT, "position": "FLAT"}, _open(), P) is None


def test_stock_check_late_and_signal_breadth():
    late = {**SHORT, "time": pd.Timestamp("2026-12-14 12:00"), "close": 2475.5}
    r = SC.intraday(late, 33, _open(), 0.34, P)
    assert r["verdict"] == "LATE" and "why_public" in r
    # market agreement is judged on the signal candle: 42% then (mixed) -> SKIP even if 34% now
    assert SC.intraday(late, 33, _open(), 0.34, P, share_signal=0.42)["verdict"] == "SKIP"
    on_time = SC.intraday({**SHORT, "time": pd.Timestamp("2026-12-14 11:45"), "close": 2477.0}, 31, _open(), 0.5,
                          P, share_signal=0.30)
    assert on_time["verdict"] == "TRADE SELL"
    assert SC.PUBLIC_VERDICT["LATE"]


def test_simple_view_public_hides_late_line():
    late = {**SHORT, "time": pd.Timestamp("2026-12-14 12:00"), "close": 2475.5}
    v = SS.simple_view(late, 33, _open(), P)
    assert any("Late?" in x for x in v["lines"])
    assert not any("Late?" in x for x in SS.simple_view(late, 33, _open(), P, public=True)["lines"])


def test_at_signal():
    s = pd.Series([0.5, 0.42, 0.3], index=pd.to_datetime(["2026-12-14 11:30", "2026-12-14 11:35", "2026-12-14 11:40"]))
    assert MBR.at_signal(s, pd.Timestamp("2026-12-14 11:40")) == 0.42
    assert MBR.at_signal(s, pd.Timestamp("2026-12-14 09:00")) is None
    assert MBR.at_signal(None, pd.Timestamp("2026-12-14 11:40")) is None


def _basket(rows):
    return pd.DataFrame(rows, columns=["date", "symbol", "net_pct", "net_rupees", "note"]).astype(str)


def test_tracker_verdicts():
    assert W.tracker(pd.DataFrame())["icon"] == "⏳"
    one = W.tracker(_basket([["2026-12-11", "X", -1.0, -800, "paper trade"],
                             ["2026-12-10", "Y", 1.0, 800, "before rule was fixed (not counted)"]]))
    assert one["trades"] == 1 and round(one["dd"], 2) == -1.0 and "34 more" in one["verdict"]
    win = W.tracker(_basket([["d", "X", 1.0 if i % 2 else -0.5, 800 if i % 2 else -400, "paper trade"]
                             for i in range(40)]))
    assert win["icon"] == "✅"
    lose = W.tracker(_basket([["d", "X", 0.5 if i % 2 else -1.0, 400 if i % 2 else -800, "paper trade"]
                              for i in range(40)]))
    assert lose["icon"] == "❌"
    crash = W.tracker(_basket([["d", "X", -1.0, -800, "paper trade"]] * 7))
    assert crash["icon"] == "❌" and "drawdown" in crash["verdict"]


def test_first_break():
    idx = pd.date_range("2026-12-14 09:15", "2026-12-14 15:25", freq="5min")
    c = pd.Series(100.0, index=idx)
    c[idx >= pd.Timestamp("2026-12-14 10:30")] = 98.0          # breaks below the range at 10:30
    c[idx >= pd.Timestamp("2026-12-14 13:30")] = 101.0         # then recovers
    day = pd.DataFrame({"Open": c, "High": c + 0.5, "Low": c - 0.5, "Close": c})
    fb = DR.first_break(day, P)
    assert fb["side"] == "SELL" and fb["time"] == "10:35" and fb["points"] < 0
    assert DR.first_break(day.iloc[:5], P) is None


def test_days_to_review_catches_up():
    now = pd.Timestamp("2026-12-16 11:00")          # Wednesday morning: today not finished yet
    d = DR.days_to_review(now, {"2026-12-14"})
    assert [x.strftime("%Y-%m-%d") for x in d] == ["2026-12-15"]          # looks back 4 days, skips the weekend
    d2 = DR.days_to_review(pd.Timestamp("2026-12-16 16:00"), {"2026-12-14"})
    assert [x.strftime("%Y-%m-%d") for x in d2] == ["2026-12-15", "2026-12-16"]
    assert DR.days_to_review(pd.Timestamp("2026-12-16 16:00"), {"2026-12-14", "2026-12-15", "2026-12-16"}) == []


def test_fill_missing_days():
    import morning_brief as MB
    daily = pd.DataFrame({"Open": [1.0, 2.0], "High": [1.0, 2.0], "Low": [1.0, 2.0], "Close": [1.0, 2.0]},
                         index=pd.to_datetime(["2026-12-11", "2026-12-14"]))
    idx = pd.date_range("2026-12-15 09:15", "2026-12-15 15:25", freq="5min")
    m = pd.DataFrame({"Open": 10.0, "High": 12.0, "Low": 9.0, "Close": 11.0}, index=idx)
    out = MB.fill_missing_days(daily, m, pd.Timestamp("2026-12-16 08:00"))
    assert list(out.index.strftime("%Y-%m-%d")) == ["2026-12-11", "2026-12-14", "2026-12-15"]
    assert out.loc["2026-12-15", "High"] == 12.0 and out.loc["2026-12-15", "Close"] == 11.0
    same_day = MB.fill_missing_days(daily, m, pd.Timestamp("2026-12-15 11:00"))   # unfinished session is not added
    assert len(same_day) == 2


def test_flip_rule_skips_opposite_signal():
    on = {**SHORT, "time": pd.Timestamp("2026-12-14 11:45"), "close": 2477.0}
    same = SC.intraday(on, 31, _open(), 0.3, P, share_signal=0.30, day_dir=-1)
    assert same["verdict"] == "TRADE SELL" and any(c["name"].startswith("Same direction") and c["ok"] for c in same["checks"])
    flip = SC.intraday(on, 31, _open(), 0.3, P, share_signal=0.30, day_dir=1)
    assert flip["verdict"] == "SKIP" and "first clean signal was a BUY" in flip["why"]
    assert SC.intraday(on, 31, _open(), 0.3, P, share_signal=0.30)["verdict"] == "TRADE SELL"   # no direction yet


def test_day_direction_picks_earliest_agreeing():
    import live_scan as LV
    day = pd.Timestamp("2026-12-16")
    idx = pd.date_range("2026-12-16 09:15", periods=20, freq="5min")
    br = pd.Series(0.3, index=idx)
    br[idx >= pd.Timestamp("2026-12-16 10:20")] = 0.7
    ctx = pd.DataFrame({"cpr_rank": [0.2]}, index=[day])
    def res(side, t, cpr=0.2):
        tr = pd.DataFrame({"date": [day], "side": [side], "entry_time": [pd.Timestamp(t)], "entry": [100.0],
                           "open": [True], "pct": [0.0]})
        return (None, tr, pd.DataFrame({"cpr_rank": [cpr]}, index=[day]))
    r = {"A": res(1, "2026-12-16 09:50"),          # BUY while market weak -> not agreeing
         "B": res(-1, "2026-12-16 10:00"),         # SELL, market 30% -> agrees, earliest agreeing
         "C": res(1, "2026-12-16 10:30")}          # BUY, market 70% -> agrees but later
    d = LV.day_direction(r, br, day)
    assert d["symbol"] == "B" and d["side"] == -1 and d["time"] == "10:00"
    assert LV.day_direction({"A": r["A"]}, br, day) is None
