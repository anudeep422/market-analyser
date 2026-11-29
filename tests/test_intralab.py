import sys
from datetime import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import intraday as I  # noqa: E402
import intralab as L  # noqa: E402


def day(date, path, vol=None, spread=0.1):
    idx = pd.date_range(f"{date} 09:15", periods=len(path), freq="5min")
    c = np.asarray(path, float)
    o = np.r_[c[0], c[:-1]]
    return pd.DataFrame({"Open": o, "High": np.maximum(o, c) + spread, "Low": np.minimum(o, c) - spread,
                         "Close": c, "Volume": vol if vol is not None else np.full(len(c), 1000.0)}, index=idx)


def prev_day(level=100.0):
    return day("2026-11-23", np.full(75, level))


def feats(today, nifty_today, level=100.0, nlevel=20000.0):
    stock = pd.concat([prev_day(level), today])
    nifty = pd.concat([prev_day(nlevel), nifty_today])
    d = I.add_market(I.features(stock), nifty)
    nf = I.features(nifty)
    g = d[d["Day"] == pd.Timestamp("2026-11-24")]
    return d, g, L.nifty_change(nf)


def nifty_up():
    return day("2026-11-24", np.linspace(20000, 20150, 75))


def nifty_down():
    return day("2026-11-24", np.linspace(20000, 19850, 75))


def test_gap_go_buy_and_target():
    path = np.r_[np.linspace(102, 102.6, 4), np.linspace(102.6, 106, 71)]   # gap +2%, keeps rising
    d, g, nc = feats(day("2026-11-24", path), nifty_up())
    p = L.LabParams("gap_go", rr=2.0, gap_min=1.0)
    ent = L.gap_go(g, p)
    assert len(ent) == 1 and ent[0][1] == 1 and g.index[ent[0][0]].time() == time(9, 25)  # candle closing 9:30
    tr = L.simulate_day(g, ent, p, "X")
    assert tr[0]["Outcome"] == "Target" and tr[0]["Net %"] > 0
    assert L.gap_go(g, L.LabParams("gap_go", gap_min=3.0)) == []          # gap too small


def test_gap_fade_targets_previous_close():
    path = np.r_[[102.0, 101.6, 101.3, 101.0], np.linspace(101.0, 99.5, 71)]   # gap up, sells off
    d, g, nc = feats(day("2026-11-24", path), nifty_down())
    p = L.LabParams("gap_fade", gap_min=1.5)
    ent = L.gap_fade(g, p)
    assert len(ent) == 1 and ent[0][1] == -1 and ent[0][3] == pytest.approx(100.0)   # target = PDC
    tr = L.simulate_day(g, ent, p)
    assert tr[0]["Side"] == "SELL" and tr[0]["Outcome"] == "Target" and tr[0]["Net %"] > 0


def test_orb_wide_stop_is_other_side_of_range():
    path = np.r_[[100, 100.6, 99.8, 100.2], np.linspace(100.2, 103, 71)]
    vol = np.r_[np.full(4, 1000.0), np.linspace(1500, 4000, 71)]
    d, g, nc = feats(day("2026-11-24", path, vol), nifty_up())
    ent = L.orb_wide(g, L.LabParams("orb_wide"))
    assert len(ent) == 1 and ent[0][1] == 1
    assert ent[0][2] == pytest.approx(g["ORL"].iloc[0])
    # range too narrow -> skipped
    flat_open = np.r_[[100, 100.05, 99.98, 100.0], np.linspace(100, 103, 71)]
    d2, g2, _ = feats(day("2026-11-24", flat_open, vol, spread=0.01), nifty_up())
    assert L.orb_wide(g2, L.LabParams("orb_wide")) == []


def test_vwap_pullback_needs_trend_and_touch():
    up = np.linspace(100, 104, 75)
    path = up.copy()
    path[30:34] = [103.0, 102.4, 102.2, 102.6]            # dip toward VWAP around 11:45
    d, g, nc = feats(day("2026-11-24", path), nifty_up())
    v = g["VWAP"].to_numpy()
    # make one candle's low touch VWAP and close above it
    k = 32
    g = g.copy()
    g.iloc[k, g.columns.get_loc("Low")] = v[k] * 0.9995
    g.iloc[k, g.columns.get_loc("Close")] = max(g["Close"].iloc[k], v[k] * 1.002)
    ent = L.vwap_pullback(g, L.LabParams("vwap_pullback"))
    assert ent and ent[0][1] == 1 and time(10, 30) <= g.index[ent[0][0]].time() <= time(13, 30)
    # same day with NIFTY falling -> no long
    d2, g2, _ = feats(day("2026-11-24", path), nifty_down())
    assert not any(e[1] == 1 for e in L.vwap_pullback(g2, L.LabParams("vwap_pullback")))


def test_rs_leader():
    path = np.r_[np.linspace(100, 101.8, 12), np.linspace(101.8, 103, 63)]   # +1.8% by 10:10
    d, g, nc = feats(day("2026-11-24", path), nifty_up())
    ent = L.rs_leader(g, L.LabParams("rs_leader"), nc)
    assert ent and ent[0][1] == 1 and g.index[ent[0][0]].time() == time(10, 10)
    flat = np.full(75, 100.0) + np.sin(np.arange(75)) * 0.05
    d2, g2, nc2 = feats(day("2026-11-24", flat), nifty_up())
    assert L.rs_leader(g2, L.LabParams("rs_leader"), nc2) == []


def test_simulator_time_exit_costs_and_gap_shift():
    path = np.r_[np.full(10, 100.0), np.linspace(100, 100.4, 65)]
    g = I.add_market(I.features(pd.concat([prev_day(), day("2026-11-24", path)])), None)
    g = g[g["Day"] == pd.Timestamp("2026-11-24")]
    p = L.LabParams("orb_wide", cost_pct=0.15)
    tr = L.simulate_day(g, [(5, 1, 99.0, 110.0)], p)
    assert tr[0]["Outcome"] == "Time (15:10)" and tr[0]["Exit time"] == "15:10"
    assert tr[0]["Net %"] == pytest.approx(tr[0]["Gross %"] - 0.15)
    assert L.simulate_day(g, [(5, 1, 101.0, 110.0)], p) == []          # stop above entry -> skipped


def test_run_and_stats_and_grid():
    path = np.r_[np.linspace(102, 102.6, 4), np.linspace(102.6, 106, 71)]
    d, g, nc = feats(day("2026-11-24", path), nifty_up())
    t = L.run({"X": d}, L.LabParams("gap_go", gap_min=1.0), nc)
    s = L.stats(t)
    assert s["n"] == 1 and s["win_rate"] == 100 and s["green_days_pct"] == 100
    assert L.stats(pd.DataFrame())["n"] == 0
    assert {p.strategy for p in L.GRID} == set(L.STRATEGIES)
    assert all(p.label() for p in L.GRID)
