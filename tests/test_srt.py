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


def daily_of(b):
    g = b.groupby("date")
    return pd.DataFrame({"Open": g.Open.first(), "High": g.High.max(), "Low": g.Low.min(), "Close": g.Close.last()})


def test_daily_history_context_matches_intraday_context():
    d = make_days(120, seed=11)
    a, _, _ = SRT.compute(d)
    ctx = SRT.daily_context_from_daily(daily_of(d))
    b, _, _ = SRT.compute(d, ctx=ctx)
    valid = d.date.isin(ctx.index[ctx.cpr_valid])
    assert (a.pos[valid].values == b.pos[valid].values).all()


def test_extend_context_fills_days_missing_from_daily_history():
    d = make_days(100, seed=12)
    full = SRT.daily_context_from_daily(daily_of(d))
    short = SRT.daily_context_from_daily(daily_of(d).iloc[:-2])   # today's daily bar not published yet
    ext = SRT.extend_context(short, d)
    assert np.allclose(ext.cpr_rank.tail(2), full.cpr_rank.tail(2))
    assert np.allclose(ext.cpr_p.tail(2), full.cpr_p.tail(2))


def test_daily_history_with_tz_index_and_no_rank_means_no_trades():
    d = make_days(30, seed=13)
    daily = daily_of(d)
    daily.index = daily.index.tz_localize("Asia/Kolkata")
    ctx = SRT.daily_context_from_daily(daily)      # only 30 days: rank needs 60 -> never valid
    bars, trades, _ = SRT.compute(d, ctx=ctx)
    assert not ctx.cpr_valid.any()
    assert trades.empty


def test_monthly_expiry():
    days = pd.bdate_range("2025-07-01", "2025-10-31")
    e = SRT.monthly_expiry_dates(days.drop(pd.Timestamp("2025-10-28")))   # pretend last Tue of Oct is a holiday
    assert pd.Timestamp("2025-07-31") in e    # last Thursday (old rule)
    assert pd.Timestamp("2025-09-30") in e    # last Tuesday (new rule)
    assert pd.Timestamp("2025-10-27") in e    # holiday -> previous trading day


def test_stock_params_use_monthly_expiry_and_stock_cost():
    d = make_days(120, seed=14)
    p = SRT.Params(cost=SRT.STOCK_COST, expiry="monthly")
    bars, trades, _ = SRT.compute(d, p)
    assert set(bars.date[bars.expiry]) == SRT.monthly_expiry_dates(d.date)
    if len(trades):
        assert np.allclose(trades.gross_pct - trades.pct, SRT.STOCK_COST * 100)


def test_stock_research_run_on_synthetic_data():
    from scripts import srt_stock_research as R
    d = make_days(140, seed=15)
    intra = d[d.date >= d.date.unique()[-60]][["Open", "High", "Low", "Close"]]
    o = R.run({"AAA.NS": intra}, {"AAA.NS": daily_of(d)})
    assert o["stocks"] == 1
    r = o["results"]["AAA"]
    assert r["days"] == 60 and r["verdict"] in {"held up", "only at low cost", "lost money", "too few trades"}
    assert r["ha_flip"]["trades"] > r["srt"]["trades"]


def test_stock_halves_persistence_on_synthetic_data():
    from scripts import srt_stock_research as R
    intra, daily = {}, {}
    for k in range(24):
        d = make_days(140, seed=100 + k)
        intra[f"S{k}.NS"] = d[d.date >= d.date.unique()[-60]][["Open", "High", "Low", "Close"]]
        daily[f"S{k}.NS"] = daily_of(d)
    h = R.run_halves(intra, daily)
    s = h["summary"]
    assert s["stocks"] == 24 and -1 <= s["rank_correlation"] <= 1
    assert len(s["top_first_half"]) == 10 and 0 <= s["random_pick_beats_top_pct"] <= 100
    r = h["rows"][0]
    assert r["first_trades"] + r["second_trades"] >= 0 and r["split"] > r["first_from"]


def test_daily_feed_missing_yesterday_is_filled_from_intraday():
    """Yahoo daily sometimes skips a day (seen: ADANIENT 1 Dec 2026) while 5-min data has it."""
    from scripts import srt_today as T
    d = make_days(120, seed=21)
    days = d.date.unique()
    today, yday = days[-1], days[-2]
    partial = d[(d.date < today) | (d.index < d.index[d.date == today][8])]
    daily = daily_of(partial).drop(yday)              # daily feed skipped yesterday, has today's partial bar
    bars, _, ctx = SRT.compute(partial, ctx=SRT.daily_context_from_daily(daily))
    assert yday in ctx.index and today in ctx.index
    r = T.setup("X", partial[["Open", "High", "Low", "Close"]], daily, today)
    y = partial[partial.date == yday]
    assert r["prev_date"] == str(pd.Timestamp(yday).date())
    assert np.isclose(r["prev_h"], round(y.High.max(), 2)) and np.isclose(r["prev_c"], round(y.Close.iloc[-1], 2))
    assert "live" in r
