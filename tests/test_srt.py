import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import srt as SRT  # noqa: E402


def make_days(n=80, seed=1, trend_last=False, wide_last=False):
    """n days of 75 five-minute bars. Optionally make the last day a strong trend day."""
    rng = np.random.default_rng(seed)
    parts, p = [], 20000.0
    days = pd.bdate_range("2026-01-05", periods=n)
    for k, day in enumerate(days):
        idx = pd.date_range(f"{day.date()} 09:15", periods=75, freq="5min")
        last = k == n - 1
        if last and trend_last:
            r = np.r_[rng.normal(0, 0.0003, 6), np.full(69, 0.0009)]
        else:
            r = rng.normal(0, 0.0012, 75)
        c = p * np.exp(np.cumsum(r))
        o = np.r_[p, c[:-1]]
        spread = 1.02 if (k == n - 2 and wide_last) else 1.0003
        parts.append(pd.DataFrame({"Open": o, "High": np.maximum(o, c) * spread,
                                   "Low": np.minimum(o, c) / spread, "Close": c}, index=idx))
        p = c[-1]
    return SRT.to_5min(pd.concat(parts))


def test_to_5min_from_1min():
    idx = pd.date_range("2026-03-02 09:15", "2026-03-02 15:29", freq="1min")
    df = pd.DataFrame({"Open": 1.0, "High": 2.0, "Low": 0.5, "Close": 1.5}, index=idx)
    b = SRT.to_5min(df)
    assert len(b) == 75
    assert b.index[0].strftime("%H:%M") == "09:15" and b.index[-1].strftime("%H:%M") == "15:25"


def test_flat_by_day_end_and_no_entry_before_opening_range():
    bars, trades, _ = SRT.compute(make_days(120, seed=3))
    assert (bars.pos[bars.index.time >= SRT.Params().flat] == 0).all()
    entries = bars[bars.signal.isin(["buy", "sell"])]
    assert (entries.bar >= SRT.Params().or_bars).all()
    assert not trades.open.any()
    assert trades.groupby("date").size().max() <= SRT.Params().max_trades


def test_no_trades_on_wide_cpr_days():
    bars, _, ctx = SRT.compute(make_days(120, seed=5))
    wide = ctx.index[ctx.cpr_rank > 0.5]
    assert not bars[bars.date.isin(wide)].signal.isin(["buy", "sell"]).any()


def test_trend_day_with_narrow_cpr_goes_long():
    d = make_days(80, seed=2, trend_last=True)
    bars, trades, ctx = SRT.compute(d)
    last = bars.date.max()
    if ctx.loc[last, "cpr_rank"] <= 0.5:
        assert (bars[bars.date == last].signal == "buy").any()
        assert trades[trades.date == last].side.iloc[0] == 1


def test_no_lookahead():
    d = make_days(100, seed=9)
    full, _, _ = SRT.compute(d)
    cut = d.index[len(d) - 40]
    part, _, _ = SRT.compute(d[d.index <= cut])
    assert (full.loc[part.index, "pos"].values == part.pos.values).all()


def test_expiry_rule():
    dates = pd.to_datetime(["2025-08-25", "2025-08-26", "2025-08-27", "2025-08-28", "2025-08-29",
                            "2025-09-01", "2025-09-02", "2025-09-03",
                            "2025-09-08", "2025-09-10"])   # 9 Sep (Tue) missing -> Mon 8 Sep
    e = SRT.expiry_dates(dates)
    assert pd.Timestamp("2025-08-28") in e      # Thursday era
    assert pd.Timestamp("2025-09-02") in e      # Tuesday era
    assert pd.Timestamp("2025-09-08") not in e  # latest week: only the weekday itself


def test_month_urls():
    u = SRT.month_urls(pd.Timestamp("2026-02-10"), 3)
    assert u[0].endswith("2025/NIFTY50_1min_2025.csv")
    assert u[-1].endswith("2026/NIFTY50_1min_2026-02.csv")


def test_merge_live_appends_only_new_days():
    base = make_days(5)
    idx = pd.date_range(f"{(base.date.max() + pd.offsets.BDay()).date()} 09:15", periods=10,
                        freq="5min", tz="Asia/Kolkata")
    live = pd.DataFrame({"Open": 1.0, "High": 1.0, "Low": 1.0, "Close": 1.0, "Volume": 1}, index=idx)
    m = SRT.merge_live(base, live)
    assert len(m) == len(base) + 10
    assert SRT.merge_live(base, live.iloc[0:0]).equals(base)
