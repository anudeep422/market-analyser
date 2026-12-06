import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import indicator_lab as IL  # noqa: E402
from test_srt import make_days  # noqa: E402


def test_every_signal_runs_and_stays_flat_late_and_overnight():
    d = make_days(100, seed=41)
    for s in IL.SIGNALS:
        pos = IL.positions(d, s.key)
        assert len(pos) == len(d) and set(np.unique(pos)) <= {-1, 0, 1}, s.key
        t = IL.run(d, s.key)
        if len(t):
            assert (t.entry_time.dt.time <= IL.NO_NEW_FROM).all(), s.key   # last fill at 15:05
            assert (t.entry_time.dt.normalize() == t.exit_time.dt.normalize()).all(), s.key   # intraday only


def test_no_lookahead():
    d = make_days(80, seed=42)
    cut = d.index[len(d) - 50]
    for s in IL.SIGNALS:
        full = IL.positions(d, s.key)
        part = IL.positions(d[d.index <= cut], s.key)
        assert (full[:len(part)] == part).all(), s.key


def test_day_filter_only_trades_narrow_cpr_days():
    d = make_days(120, seed=43)
    import srt as SRT
    ctx = SRT.daily_context(d)
    t = IL.run(d, "ema_cross", ctx, day_filter=True)
    if len(t):
        r = ctx.cpr_rank.reindex(t.date.values).values
        assert (r <= 0.5).all()


def test_orb_one_trade_a_day_and_rsi_exits_at_mid():
    d = make_days(60, seed=44)
    t = IL.run(d, "orb")
    if len(t):
        assert t.groupby("date").size().max() == 1
    osc = np.array([50, 25, 35, 45, 55, 60, 75, 65, 55, 45], float)
    pos = IL._mean_revert(osc, 30, 70, 50, np.zeros(len(osc)))
    assert list(pos) == [0, 0, 1, 1, 0, 0, 0, -1, -1, 0]


def test_stats_and_verdict():
    t = pd.DataFrame({"date": pd.to_datetime(["2026-01-01", "2026-01-01", "2026-01-02"]),
                      "pct": [0.5, -0.2, -0.1], "open": [False] * 3})
    s = IL.stats(t, 2)
    assert s["trades"] == 3 and s["profit_factor"] == round(0.5 / 0.3, 3)
    assert IL.verdict({"trades": 3, "profit_factor": 0.9}) == "Lost money"
    assert IL.verdict({"trades": 3, "profit_factor": 1.0}) == "Break-even"
    assert IL.verdict({"trades": 3, "profit_factor": 1.2}) == "Made money"
