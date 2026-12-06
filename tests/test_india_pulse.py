import sys
from datetime import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import intraday as I  # noqa: E402
import india_pulse as P  # noqa: E402


def day(date, path, vol=None):
    idx = pd.date_range(f"{date} 09:15", periods=len(path), freq="5min")
    c = np.asarray(path, float)
    o = np.r_[c[0], c[:-1]]
    return pd.DataFrame({"Open": o, "High": np.maximum(o, c) + 0.1, "Low": np.minimum(o, c) - 0.1,
                         "Close": c, "Volume": vol if vol is not None else np.full(len(c), 1000.0)}, index=idx)


def days(n, make):
    dates = pd.bdate_range("2026-10-01", periods=n)
    return pd.concat([make(k, d.date()) for k, d in enumerate(dates)])


def test_nbp_weighted_and_bounded():
    up = I.features(days(3, lambda k, d: day(d, np.linspace(100, 103, 75))))
    dn = I.features(days(3, lambda k, d: day(d, np.linspace(100, 97, 75))))
    nb = P.nbp({"UP": up, "DN": dn}, {"UP": 0.8, "DN": 0.2})
    late = nb["NBP"].iloc[-1]
    assert late == pytest.approx(80, abs=1e-6)            # only the heavy stock is above VWAP
    assert nb["NBP"].between(0, 100).all()
    equal = P.nbp({"UP": up, "DN": dn})
    assert equal["NBP"].iloc[-1] == pytest.approx(50)
    assert "NBP_Pulse" in nb and nb["NBP_Pulse"].iloc[:3].isna().all()   # needs 3 candles each day


def test_weights_sum_to_one_and_follow_traded_value():
    a = days(2, lambda k, d: day(d, np.full(75, 100.0), np.full(75, 3000.0)))
    b = days(2, lambda k, d: day(d, np.full(75, 100.0), np.full(75, 1000.0)))
    w = P.weights_from({"A": a, "B": b})
    assert sum(w.values()) == pytest.approx(1) and w["A"] == pytest.approx(0.75)


def test_tod_rvol_uses_only_previous_days():
    base = days(8, lambda k, d: day(d, np.full(75, 100.0), np.full(75, 1000.0)))
    hot = day(pd.bdate_range("2026-10-01", periods=9)[-1].date(), np.full(75, 100.0), np.full(75, 3000.0))
    d = I.features(pd.concat([base, hot]))
    rv = P.tod_rvol(d)
    last_day = d["Day"].iloc[-1]
    assert rv[d["Day"] == last_day].iloc[-1] == pytest.approx(3.0)
    assert rv[d["Day"] == d["Day"].iloc[0]].isna().all()       # no history on the first day


def test_sps_strong_stock_scores_high():
    strong = I.features(days(8, lambda k, d: day(d, np.linspace(100 + 3 * k, 103 + 3 * k, 75),
                                                 np.linspace(800, 3000, 75))))
    nifty = I.features(days(8, lambda k, d: day(d, np.linspace(20000 + 40 * k, 20040 + 40 * k, 75))))
    nchg = (nifty["Close"] / nifty["PDC"] - 1) * 100
    nb = pd.Series(80.0, index=strong.index)
    s = P.sps(strong, nchg, nb)
    last = s.iloc[-1]
    assert last["SPS"] > 60 and last["RS"] > 0 and last["VWAPd"] > 0 and last["Breadth"] > 0
    assert s["SPS"].between(-100, 100).all()
    weak = I.features(days(8, lambda k, d: day(d, np.linspace(100 - 3 * k, 97 - 3 * k, 75))))
    assert P.sps(weak, nchg, pd.Series(20.0, index=weak.index))["SPS"].iloc[-1] < -40


def test_stock_and_nifty_entries_and_simulation():
    strong = I.features(days(8, lambda k, d: day(d, np.r_[np.full(10, 100.0 + 4 * k),
                                                         np.linspace(100 + 4 * k, 104 + 4 * k, 65)],
                                                 np.linspace(800, 3000, 75))))
    nifty = I.features(days(8, lambda k, d: day(d, np.linspace(20000 + 40 * k, 20040 + 40 * k, 75))))
    nchg = (nifty["Close"] / nifty["PDC"] - 1) * 100
    nb_series = pd.Series(np.r_[np.full(10, 50.0), np.full(65, 85.0)].tolist() * 8, index=strong.index)
    s = P.sps(strong, nchg, nb_series)
    last_day = strong["Day"].iloc[-1]
    g, sg = strong[strong["Day"] == last_day], s[strong["Day"] == last_day]
    ent = P.entries_stock(g, sg, P.PulseParams(entry=40))
    assert ent and ent[0][1] == 1 and time(9, 45) <= g.index[ent[0][0]].time() <= time(13, 30)
    tr = P.simulate(g, ent, 0.15, "X")
    assert tr and tr[0]["Net %"] == pytest.approx(tr[0]["Gross %"] - 0.15)
    # NIFTY entries from NBP crossing 70 with rising pulse
    nb = pd.DataFrame({"NBP": nb_series, "NBP_Pulse": nb_series.diff(3)})
    nifty["ATR5"] = P.atr5(nifty)                      # from full history
    gn = nifty[nifty["Day"] == last_day]
    nb_n = nb.reindex(gn.index, method="ffill") if False else pd.DataFrame(
        {"NBP": np.r_[np.full(10, 50.0), np.full(65, 85.0)], "NBP_Pulse": np.r_[np.full(10, 0.0), np.full(65, 5.0)]},
        index=gn.index)
    en = P.entries_nifty(gn, nb_n, P.PulseParams(kind="nifty", entry=70))
    assert en and en[0][1] == 1
    # without history-based ATR the first hour has no ATR -> the 10:05 crossing is missed
    assert P.entries_nifty(gn.drop(columns="ATR5"), nb_n, P.PulseParams(kind="nifty", entry=70)) == []


def test_labels():
    assert "buying" in P.nbp_label(80, 2).lower() and "selling" in P.nbp_label(20, -1).lower()
    assert "choppy" in P.nbp_label(50)
    assert P.PulseParams().label() and P.PulseParams(kind="nifty").label()
