import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import srt as SRT  # noqa: E402
from scripts import signal_journal as J  # noqa: E402
from test_srt import make_days  # noqa: E402


def test_rows_append_only_and_summary(tmp_path, monkeypatch):
    monkeypatch.setattr(J, "TRADES", tmp_path / "t.csv")
    monkeypatch.setattr(J, "DAYS", tmp_path / "d.csv")
    d = make_days(110, seed=51)
    ctx = SRT.daily_context(d)
    days = sorted(d.date.unique())[-5:]
    trows, drows = J.rows_for(d, ctx, days)
    assert len(drows) == 5 * len(J.VARIANTS) * len(J.IL.SIGNALS)
    trades, dd = J.append(trows, drows)
    # range days never trade in the day-filter variant
    rng = dd[(dd.variant == "day_filter") & (dd.day_type == "range")]
    assert (rng.trades.astype(int) == 0).all()
    # second append adds nothing, and an altered re-run cannot overwrite recorded rows
    altered = [dict(r, net_pct=99.0) for r in drows]
    t2, d2 = J.append(trows, altered)
    assert len(t2) == len(trades) and len(d2) == len(dd)
    assert "99.0" not in set(d2.net_pct)
    s = J.summarize(t2, d2)
    k = s["signals"]["ema_cross"]["plain"]
    assert k["days"] == 5 and "backtest" in k
