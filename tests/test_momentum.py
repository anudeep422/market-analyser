import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import momentum as M  # noqa: E402


def market(n=900, seed=0, drifts=None):
    """Synthetic closes: stock k has its own drift; NIFTY is their average."""
    rng = np.random.default_rng(seed)
    drifts = drifts if drifts is not None else np.linspace(-0.0004, 0.0012, 12)
    idx = pd.bdate_range("2015-01-01", periods=n)
    data = {}
    for k, mu in enumerate(drifts):
        data[f"S{k}.NS"] = 100 * np.exp(np.cumsum(rng.normal(mu, 0.012, n)))
    closes = pd.DataFrame(data, index=idx)
    nifty = closes.mean(axis=1)
    return closes, nifty


def test_month_ends():
    idx = pd.bdate_range("2024-01-01", "2024-03-31")
    me = M.month_ends(idx)
    assert [d.day for d in me] == [31, 29, 29]   # Jan 31, Feb 29, Mar 29 (Fri)


def test_scores_rank_strongest_first_and_no_lookahead():
    closes, nifty = market()
    day = closes.index[600]
    sc = M.scores(closes, day, M.MomParams(trend_filter=False))
    assert sc.index[0] in {"S11.NS", "S10.NS", "S9.NS"}
    # changing data after `day` must not change today's scores
    later = closes.copy()
    later.iloc[601:] *= 3
    assert M.scores(later, day, M.MomParams(trend_filter=False)).equals(sc)


def test_backtest_beats_equal_weight_when_momentum_persists():
    closes, nifty = market(n=1500)
    res = M.backtest(closes, nifty, M.MomParams(top_n=4, regime=False, trend_filter=False, cost_pct=0))
    e = res["equity"]
    assert len(e) > 1000 and e.iloc[0] == pytest.approx(1.0, abs=0.05)
    ew = (closes.pct_change().fillna(0).mean(axis=1) + 1).cumprod().reindex(e.index)
    assert e.iloc[-1] / e.iloc[0] > ew.iloc[-1] / ew.iloc[0]
    assert all(len(v) <= 4 for v in res["holdings"].values())


def test_costs_reduce_returns():
    closes, nifty = market(n=1200)
    a = M.backtest(closes, nifty, M.MomParams(top_n=4, regime=False, cost_pct=0))["equity"]
    b = M.backtest(closes, nifty, M.MomParams(top_n=4, regime=False, cost_pct=0.5))["equity"]
    assert b.iloc[-1] < a.iloc[-1]


def test_regime_goes_to_cash_in_bear_market():
    closes, nifty = market(n=900, drifts=np.full(12, -0.0015))
    res = M.backtest(closes, nifty, M.MomParams(regime=True, trend_filter=False))
    late = [d for d in res["holdings"] if d > closes.index[400]]
    assert late and all(res["holdings"][d] == [] for d in late)
    e = res["equity"]
    assert e.loc[closes.index[450]:].std() == pytest.approx(0, abs=1e-9)   # flat in cash


def test_cash_when_few_qualify():
    closes, nifty = market(n=900)
    w = M.target_weights(closes, nifty, closes.index[700], M.MomParams(top_n=50, regime=False))
    assert w.sum() < 1 and np.allclose(w, 1 / 50)


def test_stats_and_current_holdings():
    closes, nifty = market(n=1200)
    res = M.backtest(closes, nifty, M.MomParams(top_n=5, regime=False))
    s = M.stats(res["equity"], nifty)
    assert s["max_drawdown_pct"] <= 0 and "nifty" in s and s["yearly_pct"]
    ch = M.current_holdings(closes, nifty, M.MomParams(top_n=5, regime=False), capital=30000)
    t = ch["table"]
    assert len(t) <= 5 and (t["Amount ₹"] == 6000).all()
    assert (t["Shares"] * t["Price"] <= 6000).all()
    assert list(t["Rank"]) == list(range(1, len(t) + 1))


def test_params_roundtrip_and_grid():
    p = M.MomParams(lookback_m=6, top_n=10, regime=False, risk_adj=True)
    assert M.params_from(M.params_dict(p)) == p
    assert M.params_from(None) == M.MomParams()
    assert len(M.GRID) == 24


def test_single_stock_tracks_exactly_once_invested():
    idx = pd.bdate_range("2018-01-01", periods=800)
    a = 100 * np.exp(np.cumsum(np.full(800, 0.001) + np.sin(np.arange(800)) * 0.005))
    closes = pd.DataFrame({"A.NS": a}, index=idx)
    res = M.backtest(closes, closes["A.NS"], M.MomParams(top_n=1, regime=False, trend_filter=False,
                                                          cost_pct=0, lookback_m=6))
    first = min(d for d, v in res["holdings"].items() if v)
    buy = closes.index[closes.index.get_loc(first) + 1]
    e = res["equity"].loc[buy:]
    px = closes["A.NS"].loc[buy:]
    assert np.allclose(e / e.iloc[0], (px / px.iloc[0]).reindex(e.index), rtol=1e-9)
    assert e.index.is_unique
