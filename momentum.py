"""Monthly momentum portfolio.

At each month end: rank stocks by their past return (optionally divided by
volatility), keep only stocks above their 200-day average, hold the top N in
equal amounts until the next month end. When NIFTY is below its 200-day
average the portfolio can step aside into cash.

No look-ahead: ranks use closes up to the month-end day; trades happen at the
NEXT day's close; returns start the day after that. Costs charged on turnover.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

TD_PER_MONTH = 21


@dataclass
class MomParams:
    lookback_m: int = 12       # ranking window in months
    skip_m: int = 1            # skip the most recent month (reduces reversals)
    top_n: int = 15
    regime: bool = True        # go to cash when NIFTY < 200-DMA
    trend_filter: bool = True  # stock must be above its 200-DMA
    risk_adj: bool = False     # rank by return / volatility
    cost_pct: float = 0.15     # per side: brokerage + STT + charges + slippage


def month_ends(index: pd.DatetimeIndex) -> pd.DatetimeIndex:
    s = pd.Series(index, index=index)
    return pd.DatetimeIndex(s.groupby([index.year, index.month]).max().values)


def scores(closes: pd.DataFrame, day: pd.Timestamp, p: MomParams) -> pd.Series:
    """Momentum score per stock using data up to `day` (inclusive)."""
    hist = closes.loc[:day]
    end = len(hist) - 1 - p.skip_m * TD_PER_MONTH
    start = end - p.lookback_m * TD_PER_MONTH
    if start < 0:
        return pd.Series(dtype=float)
    ret = hist.iloc[end] / hist.iloc[start] - 1
    if p.risk_adj:
        vol = hist.iloc[start:end + 1].pct_change().std() * np.sqrt(252)
        ret = ret / vol.replace(0, np.nan)
    ok = hist.iloc[-1].notna() & hist.iloc[start].notna()
    if p.trend_filter:
        sma200 = hist.iloc[-200:].mean() if len(hist) >= 200 else pd.Series(np.nan, index=hist.columns)
        ok &= hist.iloc[-1] > sma200
    return ret[ok].dropna().sort_values(ascending=False)


def nifty_ok(nifty: pd.Series, day: pd.Timestamp) -> bool:
    h = nifty.loc[:day]
    if len(h) < 200:
        return True
    return bool(h.iloc[-1] > h.iloc[-200:].mean())


def target_weights(closes: pd.DataFrame, nifty: pd.Series, day: pd.Timestamp,
                   p: MomParams) -> pd.Series:
    if p.regime and not nifty_ok(nifty, day):
        return pd.Series(dtype=float)
    sc = scores(closes, day, p)
    pick = sc[sc > 0].index[:p.top_n]          # only positive momentum
    return pd.Series(1.0 / p.top_n, index=pick) if len(pick) else pd.Series(dtype=float)


def backtest(closes: pd.DataFrame, nifty: pd.Series, p: MomParams = MomParams(),
             start: str | None = None, end: str | None = None) -> dict:
    """Daily equity curve (starting at 1.0) and the monthly holdings.
    Unfilled slots (fewer than top_n qualify) stay in cash."""
    closes = closes.sort_index()
    rets = closes.pct_change().fillna(0.0)
    idx = closes.index
    rebal = month_ends(idx)
    if start:
        rebal = rebal[rebal >= pd.Timestamp(start)]
    if end:
        rebal = rebal[rebal <= pd.Timestamp(end)]
    if len(rebal) < 2:
        return {"equity": pd.Series(dtype=float), "holdings": {}}
    pos = {d: idx.get_loc(d) for d in rebal}
    eq, equity, w = 1.0, {}, pd.Series(dtype=float)
    holdings, turnover = {}, 0.0
    last_i = idx.get_loc(rebal[-1]) if end else len(idx) - 1
    for k, d in enumerate(rebal):
        i0 = pos[d]
        if i0 + 1 > last_i:
            break
        new_w = target_weights(closes, nifty, d, p)
        holdings[d] = list(new_w.index)
        # trade at next day's close: the day-(i0+1) return still uses old weights
        nxt = rebal[k + 1] if k + 1 < len(rebal) else None
        # hold through the next month-end; the day after it is handled (with
        # these weights) at the start of the next loop, so no day is counted twice
        i_end = pos[nxt] if nxt is not None else last_i
        i_end = min(i_end, last_i)
        r1 = float((w * rets.iloc[i0 + 1].reindex(w.index).fillna(0)).sum()) if len(w) else 0.0
        eq *= 1 + r1
        # drift old weights through that day, then rebalance
        if len(w):
            grown = w * (1 + rets.iloc[i0 + 1].reindex(w.index).fillna(0))
            w = grown / (1 + r1)
        all_names = w.index.union(new_w.index)
        trade = (new_w.reindex(all_names).fillna(0) - w.reindex(all_names).fillna(0)).abs().sum()
        turnover += trade
        eq *= 1 - trade * p.cost_pct / 100
        equity[idx[i0 + 1]] = eq
        w = new_w.copy()
        for i in range(i0 + 2, i_end + 1):
            if len(w):
                r = rets.iloc[i].reindex(w.index).fillna(0)
                day_ret = float((w * r).sum())
                # weights are fractions of the whole account; the rest is cash (0%)
                w = w * (1 + r) / (1 + day_ret)
                eq *= 1 + day_ret
            equity[idx[i]] = eq
    e = pd.Series(equity).sort_index()
    return {"equity": e, "holdings": holdings, "turnover": turnover, "params": p}


def stats(equity: pd.Series, nifty: pd.Series | None = None) -> dict:
    if equity is None or len(equity) < 20:
        return {}
    yrs = (equity.index[-1] - equity.index[0]).days / 365.25
    dr = equity.pct_change().dropna()
    out = {
        "start": str(equity.index[0].date()), "end": str(equity.index[-1].date()),
        "total_return_pct": float((equity.iloc[-1] / equity.iloc[0] - 1) * 100),
        "cagr_pct": float(((equity.iloc[-1] / equity.iloc[0]) ** (1 / yrs) - 1) * 100) if yrs > 0 else None,
        "max_drawdown_pct": float((equity / equity.cummax() - 1).min() * 100),
        "sharpe": float(dr.mean() / dr.std() * np.sqrt(252)) if dr.std() > 0 else None,
        "yearly_pct": {int(y): float((g.iloc[-1] / g.iloc[0] - 1) * 100)
                       for y, g in pd.concat([equity.iloc[:1], equity]).groupby(
                           pd.concat([equity.iloc[:1], equity]).index.year)},
    }
    if nifty is not None:
        n = nifty.reindex(equity.index).ffill().dropna()
        if len(n) > 20:
            out["nifty"] = stats(n / n.iloc[0])
    return out


def current_holdings(closes: pd.DataFrame, nifty: pd.Series, p: MomParams = MomParams(),
                     capital: float | None = None) -> dict:
    """What to hold now, ranked, using the latest data."""
    day = closes.index[-1]
    market_ok = nifty_ok(nifty, day)
    sc = scores(closes, day, p)
    top = sc[sc > 0].iloc[:p.top_n]
    hold = market_ok or not p.regime
    rows = []
    for rank, (t, s) in enumerate(top.items(), 1):
        px = float(closes[t].iloc[-1])
        row = {"Rank": rank, "Stock": t.replace(".NS", ""), "Price": px,
               "Momentum": float(s) * (100 if not p.risk_adj else 1)}
        if capital and hold:
            amt = capital / p.top_n
            row.update({"Amount ₹": amt, "Shares": int(amt // px)})
        rows.append(row)
    return {"date": day, "market_ok": market_ok, "hold": hold,
            "table": pd.DataFrame(rows), "candidates": int(len(sc))}


def params_dict(p: MomParams) -> dict:
    return asdict(p)


def params_from(d: dict | None) -> MomParams:
    if not d:
        return MomParams()
    known = set(MomParams.__dataclass_fields__)
    return MomParams(**{k: v for k, v in d.items() if k in known})


GRID = [MomParams(lookback_m=lb, top_n=n, regime=rg, risk_adj=ra)
        for lb in (6, 12) for n in (10, 15, 20) for rg in (True, False) for ra in (False, True)]
