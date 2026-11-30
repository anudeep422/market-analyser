"""Balanced intraday VWAP-pullback strategy and validation helpers.

Research/paper-trading only. Uses completed 5-minute candles; no order execution.
Entry is next bar open. A conservative same-bar stop-first fill assumption is used.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import time
import numpy as np
import pandas as pd

@dataclass(frozen=True)
class Params:
    rr: float = 1.5
    cost_pct: float = 0.15
    min_rvol: float = 1.2
    min_ema_spread_pct: float = 0.04
    max_extension_pct: float = 0.60
    last_entry: time = time(14, 0)
    exit_time: time = time(15, 10)

def _time_index(df):
    idx = pd.DatetimeIndex(df.index)
    if idx.tz is not None:
        idx = idx.tz_convert("Asia/Kolkata").tz_localize(None)
    return idx

def prepare(stock: pd.DataFrame, nifty: pd.DataFrame | None = None) -> pd.DataFrame:
    """Build causal indicators; RVOL compares the same 5m slot on prior sessions."""
    d = stock.copy()
    d.index = _time_index(d)
    d = d.sort_index()
    d = d.between_time("09:15", "15:25").copy()
    d["Day"] = d.index.normalize()
    tp = (d.High + d.Low + d.Close) / 3
    d["VWAP"] = (tp.mul(d.Volume).groupby(d.Day).cumsum() /
                 d.Volume.groupby(d.Day).cumsum().replace(0, np.nan))
    d["EMA9"] = d.Close.ewm(span=9, adjust=False, min_periods=9).mean()
    d["EMA20"] = d.Close.ewm(span=20, adjust=False, min_periods=20).mean()
    delta = d.Close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/14, adjust=False, min_periods=14).mean()
    loss = -delta.clip(upper=0).ewm(alpha=1/14, adjust=False, min_periods=14).mean()
    d["RSI"] = 100 - 100 / (1 + gain / loss.replace(0, np.nan))
    d["Slot"] = d.groupby("Day").cumcount()
    d["RVOL"] = d.groupby("Slot").Volume.transform(
        lambda s: s.shift(1).rolling(20, min_periods=5).mean())
    d["RVOL"] = d.Volume / d.RVOL.replace(0, np.nan)
    first = d[d.index.time < time(9,30)]
    d["ORH"] = d.Day.map(first.groupby("Day").High.max())
    d["ORL"] = d.Day.map(first.groupby("Day").Low.min())
    # Causal prior-session close, not today's final close.
    daily_close = d.groupby("Day").Close.last()
    d["PrevClose"] = d.Day.map(daily_close.shift(1))
    if nifty is not None and not nifty.empty:
        n = nifty.copy()
        n.index = _time_index(n)
        n = n.sort_index()
        ntp = (n.High+n.Low+n.Close)/3
        nv = ntp.mul(n.Volume).groupby(n.index.normalize()).cumsum() / n.Volume.groupby(n.index.normalize()).cumsum().replace(0,np.nan)
        nside = np.sign(n.Close - nv)
        d["NiftySide"] = nside.reindex(d.index).ffill().fillna(0)
    else:
        d["NiftySide"] = 0
    return d

def signal_frame(d: pd.DataFrame, p: Params = Params()) -> pd.Series:
    """First VWAP retest/reclaim in aligned trend; no signal in flat/choppy regime."""
    t = pd.Series(d.index.time, index=d.index)
    ema_spread = (d.EMA9-d.EMA20).abs()/d.Close*100
    vwap_slope = d.groupby("Day").VWAP.diff(3)
    up = ((d.Close>d.VWAP) & (d.EMA9>d.EMA20) & (d.NiftySide>0) &
          (d.RSI.between(52,68)) & (ema_spread>=p.min_ema_spread_pct) &
          (vwap_slope>0) & (d.RVOL>=p.min_rvol) &
          (d.Low<=d.VWAP*1.002) & (d.Close>d.Open) &
          ((d.Close-d.VWAP)/d.VWAP*100<=p.max_extension_pct))
    down = ((d.Close<d.VWAP) & (d.EMA9<d.EMA20) & (d.NiftySide<0) &
            (d.RSI.between(32,48)) & (ema_spread>=p.min_ema_spread_pct) &
            (vwap_slope<0) & (d.RVOL>=p.min_rvol) &
            (d.High>=d.VWAP*0.998) & (d.Close<d.Open) &
            ((d.VWAP-d.Close)/d.VWAP*100<=p.max_extension_pct))
    window = (t>=time(9,45)) & (t<=p.last_entry)
    raw = pd.Series(0,index=d.index,dtype=int)
    raw[up.fillna(False)&window]=1
    raw[down.fillna(False)&window]=-1
    # One signal per symbol per session.
    return raw.groupby(d.Day).transform(lambda s: s.where(s.eq(0), s.ne(0).cumsum().eq(1).astype(int)*s))

def backtest(d: pd.DataFrame, p: Params = Params(), symbol: str = "") -> pd.DataFrame:
    sig = signal_frame(d,p)
    rows=[]
    for day,g in d.groupby("Day"):
        hits=sig.loc[g.index]
        hits=hits[hits.ne(0)]
        if hits.empty: continue
        k=g.index.get_loc(hits.index[0])
        if k+1>=len(g): continue
        side=int(hits.iloc[0])
        entry=float(g.Open.iloc[k+1])
        # Stop beyond pullback candle with a small VWAP buffer.
        stop=float(min(g.Low.iloc[k],g.VWAP.iloc[k]*0.997)) if side>0 else float(max(g.High.iloc[k],g.VWAP.iloc[k]*1.003))
        risk=abs(entry-stop)
        if risk<=0 or risk/entry*100>1.0: continue
        target=entry+side*p.rr*risk
        exit_px=None; outcome="Day end"; jexit=len(g)-1
        for j in range(k+1,len(g)):
            bar=g.iloc[j]
            if g.index[j].time()>=p.exit_time:
                exit_px=float(bar.Open); outcome="Time"; jexit=j; break
            stop_hit=bar.Low<=stop if side>0 else bar.High>=stop
            target_hit=bar.High>=target if side>0 else bar.Low<=target
            if stop_hit: exit_px=stop; outcome="Stop"; jexit=j; break
            if target_hit: exit_px=target; outcome="Target"; jexit=j; break
        if exit_px is None: exit_px=float(g.Close.iloc[-1])
        gross=side*(exit_px/entry-1)*100
        net=gross-p.cost_pct
        rows.append({"Symbol":symbol,"Day":day,"Side":"BUY" if side>0 else "SELL",
                     "Signal":hits.index[0],"Entry":entry,"Stop":stop,"Target":target,
                     "Exit":exit_px,"Exit time":g.index[jexit],"Outcome":outcome,
                     "Gross %":gross,"Net %":net,"R":side*(exit_px-entry)/risk})
    return pd.DataFrame(rows)

def metrics(trades: pd.DataFrame) -> dict:
    if trades is None or trades.empty:
        return {"trades":0,"win_rate_pct":0.0,"profit_factor":None,"expectancy_pct":0.0,
                "max_drawdown_pct":0.0}
    pnl=trades["Net %"].astype(float)
    wins=pnl[pnl>0]; losses=pnl[pnl<=0]
    equity=(1+pnl/100).cumprod()
    dd=(equity/equity.cummax()-1)*100
    gross_loss=abs(losses.sum())
    return {"trades":int(len(trades)),"win_rate_pct":float((pnl>0).mean()*100),
            "profit_factor":float(wins.sum()/gross_loss) if gross_loss else None,
            "expectancy_pct":float(pnl.mean()),"avg_win_pct":float(wins.mean()) if len(wins) else 0.0,
            "avg_loss_pct":float(losses.mean()) if len(losses) else 0.0,
            "max_drawdown_pct":float(dd.min()),"trading_days":int(trades.Day.nunique())}

def walk_forward(trades: pd.DataFrame, train_days: int = 60, test_days: int = 20) -> pd.DataFrame:
    """Chronological rolling test windows; never shuffles observations."""
    if trades is None or trades.empty: return pd.DataFrame()
    t=trades.copy()
    t["Day"]=pd.to_datetime(t.Day)
    days=sorted(t.Day.unique())
    out=[]
    start=train_days
    while start<len(days):
        test=days[start:start+test_days]
        if not len(test): break
        part=t[t.Day.isin(test)]
        m=metrics(part)
        out.append({"Test start":pd.Timestamp(test[0]),"Test end":pd.Timestamp(test[-1]),**m})
        start+=test_days
    return pd.DataFrame(out)
