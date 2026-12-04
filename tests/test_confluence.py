import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import confluence as C  # noqa: E402
from test_srt import make_days  # noqa: E402

OPEN = C.Params(cpr_q=1.0, er_th=0.0, threshold=40, skip_lunch=False)   # loose: lets trades happen on noise


def test_score_bounds_and_votes():
    b, _ = C.indicators(make_days(90, seed=4))
    assert b.SCORE.between(-100, 100).all()
    for k in C.WEIGHTS:
        assert set(b[f"v_{k}"].unique()) <= {-1, 0, 1}


def test_trades_respect_hours_limits_and_flat():
    bars, t, _ = C.compute(make_days(120, seed=3), OPEN)
    assert len(t) > 0
    assert not t.open.any()
    assert (t.entry_time.dt.time > OPEN.first_entry).all()
    assert (t.entry_time.dt.time <= pd.Timestamp("14:50").time()).all()
    assert (t.exit_time.dt.time <= pd.Timestamp("15:15").time()).all()
    assert t.groupby("date").size().max() <= OPEN.max_trades
    assert (bars.pos[bars.index.time > OPEN.flat] == 0).all()


def test_stop_and_target_sides():
    b, _ = C.indicators(make_days(90, seed=6))
    row = b.iloc[-20]
    for side in (1, -1):
        pl = C.plan(row, side, C.Params(min_rr=0))
        assert pl is not None
        assert side * (pl["entry"] - pl["stop"]) > 0
        assert side * (pl["t1"] - pl["entry"]) > 0
        assert side * (pl["t2"] - pl["t1"]) >= 0
        a = row["ATR"]
        assert 0.5 * a - 1e-9 <= pl["risk"] <= 2.5 * a + 1e-9


def test_no_lookahead():
    d = make_days(100, seed=9)
    full, _, _ = C.compute(d, OPEN)
    cut = d.index[len(d) - 40]
    part, _, _ = C.compute(d[d.index <= cut], OPEN)
    common = part.index[part.index < cut - pd.Timedelta(minutes=10)]
    assert np.allclose(full.loc[common, "SCORE"], part.loc[common, "SCORE"])
    assert (full.loc[common, "signal"].values == part.loc[common, "signal"].values).all()


def test_trend_day_scores_buy():
    d = make_days(80, seed=2, trend_last=True)
    b, _ = C.indicators(d)
    last = b[b.date == b.date.max()]
    assert last.SCORE.iloc[-1] >= 70


def test_status_actions():
    d = make_days(80, seed=2, trend_last=True)
    bars, t, _ = C.compute(d, OPEN)
    st = C.status(bars, t, OPEN)
    assert st["action"] in {"BUY", "SELL", "NO TRADE", "HOLD LONG", "HOLD SHORT"}
    assert st["why"]
    assert len(st["levels"]) > 5


def test_long_only_never_sells():
    _, t, _ = C.compute(make_days(120, seed=11), C.Params(cpr_q=1.0, er_th=0.0, threshold=40, sides="long"))
    assert (t.side == 1).all()


def test_to_5min_keeps_volume():
    idx = pd.date_range("2026-03-02 09:15", "2026-03-02 15:29", freq="1min")
    df = pd.DataFrame({"Open": 1.0, "High": 2.0, "Low": 0.5, "Close": 1.5, "Volume": 10}, index=idx)
    b = C.to_5min(df)
    assert len(b) == 75 and (b.Volume == 50).all()
