import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import srt as SRT  # noqa: E402
from scripts import srt_journal as J  # noqa: E402
from test_srt import make_days  # noqa: E402


def test_day_rows_record_trades_and_stand_aside_days():
    d = make_days(120, seed=31)
    p = SRT.Params()
    bars, trades, ctx = SRT.compute(d, p)
    days = sorted(d.date.unique())[-20:]
    trows, drows = J.day_rows("TEST", "index", bars, trades, ctx, p, days)
    assert len(drows) == 20
    dr = pd.DataFrame(drows)
    assert set(dr.day_type) <= {"trend", "range"}
    # every range day has zero trades; trade rows match the day rows' counts
    assert (dr[dr.day_type == "range"].trades == 0).all()
    assert len(trows) == dr.trades.sum()
    if trows:
        t = pd.DataFrame(trows)
        assert np.allclose(t.gross_pct - t.net_pct, p.cost * 100, atol=1e-3)


def test_completed_days_excludes_unfinished_today():
    d = make_days(5, seed=32)
    last = d.date.max()
    partial = d[(d.date < last) | (d.index < d.index[d.date == last][20])]
    now = partial.index.max() + pd.Timedelta(minutes=1)
    done = J.completed_days(partial, str(d.date.min().date()), now)
    assert last not in done and len(done) == 4
    assert last in J.completed_days(d, str(d.date.min().date()), d.index.max() + pd.Timedelta(minutes=1))


def test_append_new_never_rewrites_recorded_days(tmp_path):
    f = tmp_path / "days.csv"
    row = {"date": "2026-12-07", "symbol": "X", "kind": "stock", "cpr_pct": 10.0, "day_type": "trend",
           "expiry": False, "trades": 1, "net_pct": 0.5}
    J.append_new(f, [row], J.DAY_COLS)
    changed = dict(row, net_pct=-9.9, trades=3)
    out = J.append_new(f, [changed, dict(row, date="2026-12-08")], J.DAY_COLS)
    assert len(out) == 2
    first = out[out.date == "2026-12-07"].iloc[0]
    assert first.net_pct == "0.5" and first.trades == "1"


def test_stats_and_summary():
    t = pd.DataFrame({"date": ["2026-12-07", "2026-12-07", "2026-12-08"], "kind": ["index"] * 3,
                      "net_pct": ["0.4", "-0.2", "-0.1"]})
    t["net_pct"] = t.net_pct.astype(float)
    s = J.stats(t)
    assert s["trades"] == 3 and round(s["total_net_pct"], 2) == 0.1 and s["win_rate"] == 33.3
    days = pd.DataFrame({"date": ["2026-12-07", "2026-12-08"], "kind": ["index"] * 2,
                         "day_type": ["trend", "range"], "trades": [2, 0]})
    summ = J.summarize(t, days)
    assert summ["index"]["stood_aside_pct"] == 50.0 and summ["days_recorded"] == 2
