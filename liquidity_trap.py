"""Liquidity Trap Reversal (LTR) intraday research engine.
Completed 5-minute candles only; close-confirmed signal, next-bar-open entry.
Paper research only; no broker or order execution.
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import time
import numpy as np
import pandas as pd

REQUIRED = ["Open", "High", "Low", "Close", "Volume"]

@dataclass(frozen=True)
class Params:
    opening_range_end: time = time(9, 45)
    first_entry: time = time(9, 45)
    last_entry: time = time(14, 45)
    exit_time: time = time(15, 10)
    rr: float = 1.5
    cost_pct: float = 0.15
    max_stop_pct: float = 1.0
    max_trades_per_day: int = 3
    relative_strength_min_pct: float = 0.0
    sweep_buffer_pct: float = 0.0

def _local_index(index):
    idx = pd.DatetimeIndex(index)
    if idx.tz is not None:
        idx = idx.tz_convert("Asia/Kolkata").tz_localize(None)
    return idx

def _clean(frame):
    if frame is None or frame.empty or not set(REQUIRED).issubset(frame.columns):
        return pd.DataFrame(columns=REQUIRED)
    d = frame[REQUIRED].copy()
    d.index = _local_index(d.index)
    for c in REQUIRED:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d = d.replace([np.inf, -np.inf], np.nan).dropna().sort_index()
    d = d[~d.index.duplicated(keep="last")]
    valid = (d.Close > 0) & (d.Open > 0) & (d.High >= d[["Open","Close","Low"]].max(axis=1))
    valid &= (d.Low <= d[["Open","Close","High"]].min(axis=1)) & (d.Volume >= 0)
    return d[valid].between_time("09:15", "15:25")

def prepare(stock, nifty=None):
    """Create causal opening-range, VWAP and NIFTY alignment features."""
    d = _clean(stock)
    if d.empty:
        return d
    d["Day"] = d.index.normalize()
    tp = (d.High + d.Low + d.Close) / 3
    d["VWAP"] = tp.mul(d.Volume).groupby(d.Day).cumsum() / d.Volume.groupby(d.Day).cumsum().replace(0, np.nan)
    d["ORH"] = np.nan
    d["ORL"] = np.nan
    opening = d[d.index.time < time(9,45)]
    ranges = opening.groupby("Day").agg(ORH=("High","max"), ORL=("Low","min"))
    d["ORH"] = d.Day.map(ranges.ORH)
    d["ORL"] = d.Day.map(ranges.ORL)
    d["SessionOpen"] = d.groupby("Day").Open.transform("first")
    d["StockReturnPct"] = (d.Close / d.SessionOpen - 1) * 100
    d["NiftySide"] = 0
    d["RelativeStrengthPct"] = np.nan
    if nifty is not None and not nifty.empty:
        n = _clean(nifty)
        if not n.empty:
            n["Day"] = n.index.normalize()
            ntp = (n.High+n.Low+n.Close)/3
            n["NiftyVWAP"] = ntp.mul(n.Volume).groupby(n.Day).cumsum() / n.Volume.groupby(n.Day).cumsum().replace(0,np.nan)
            n["NiftySide"] = np.sign(n.Close - n.NiftyVWAP)
            n["NiftyOpen"] = n.groupby("Day").Open.transform("first")
            n["NiftyReturnPct"] = (n.Close/n.NiftyOpen-1)*100
            aligned = n[["NiftySide","NiftyReturnPct"]].reindex(d.index).ffill()
            d["NiftySide"] = aligned.NiftySide.fillna(0)
            d["RelativeStrengthPct"] = d.StockReturnPct - aligned.NiftyReturnPct
    return d

def signal_frame(d, p=Params()):
    """Signal after completed sweep/re-entry candle; never reads future bars."""
    sig = pd.Series(0, index=d.index, dtype=int)
    if d.empty or not {"Day","ORH","ORL","VWAP","NiftySide"}.issubset(d.columns):
        return sig
    t = pd.Series(d.index.time, index=d.index)
    window = (t >= p.first_entry) & (t <= p.last_entry)
    long_ok = window & (d.Low < d.ORL*(1-p.sweep_buffer_pct/100)) & (d.Close > d.ORL) & (d.Close > d.VWAP) & (d.NiftySide > 0) & (d.RelativeStrengthPct >= p.relative_strength_min_pct)
    short_ok = window & (d.High > d.ORH*(1+p.sweep_buffer_pct/100)) & (d.Close < d.ORH) & (d.Close < d.VWAP) & (d.NiftySide < 0) & (d.RelativeStrengthPct <= -p.relative_strength_min_pct)
    sig[long_ok.fillna(False)] = 1
    sig[short_ok.fillna(False)] = -1
    return sig

def backtest(d, p=Params(), symbol=""):
    """Next-bar-open fills; conservative stop-first same-bar assumption."""
    cols = ["Symbol","Day","Side","Signal","Entry time","Entry","Stop","Target","Exit time","Exit","Outcome","Gross %","Net %","R"]
    if d.empty:
        return pd.DataFrame(columns=cols)
    sig = signal_frame(d,p)
    rows = []
    for day,g in d.groupby("Day",sort=True):
        taken = 0
        for k, side_value in enumerate(sig.reindex(g.index).to_numpy()):
            if side_value == 0 or taken >= p.max_trades_per_day or k+1 >= len(g):
                continue
            side = int(side_value)
            entry_time = g.index[k+1]
            if entry_time.time() >= p.exit_time:
                continue
            entry = float(g.Open.iloc[k+1])
            pad = entry*0.0005
            stop = float(g.Low.iloc[k]-pad if side>0 else g.High.iloc[k]+pad)
            risk = abs(entry-stop)
            if risk <= 0 or risk/entry*100 > p.max_stop_pct:
                continue
            target = entry + side*p.rr*risk
            exit_px, outcome, exit_time = None, "Day end", g.index[-1]
            for j in range(k+1,len(g)):
                bar = g.iloc[j]
                if g.index[j].time() >= p.exit_time:
                    exit_px, outcome, exit_time = float(bar.Open), "Time", g.index[j]
                    break
                stop_hit = bar.Low <= stop if side>0 else bar.High >= stop
                target_hit = bar.High >= target if side>0 else bar.Low <= target
                if stop_hit:
                    exit_px, outcome, exit_time = stop, "Stop", g.index[j]
                    break
                if target_hit:
                    exit_px, outcome, exit_time = target, "Target", g.index[j]
                    break
            if exit_px is None:
                exit_px = float(g.Close.iloc[-1])
            gross = side*(exit_px/entry-1)*100
            rows.append({"Symbol":symbol,"Day":day,"Side":"BUY" if side>0 else "SELL","Signal":g.index[k],"Entry time":entry_time,"Entry":entry,"Stop":stop,"Target":target,"Exit time":exit_time,"Exit":exit_px,"Outcome":outcome,"Gross %":gross,"Net %":gross-p.cost_pct,"R":side*(exit_px-entry)/risk})
            taken += 1
            break  # no overlapping positions for this symbol
    return pd.DataFrame(rows,columns=cols)

def metrics(trades):
    if trades is None or trades.empty:
        return {"trades":0,"win_rate_pct":0.0,"profit_factor":None,"expectancy_pct":0.0,"max_drawdown_pct":0.0}
    pnl = pd.to_numeric(trades["Net %"],errors="coerce").dropna()
    wins, losses = pnl[pnl>0], pnl[pnl<=0]
    equity = (1+pnl/100).cumprod()
    dd = (equity/equity.cummax()-1)*100
    loss_total = abs(float(losses.sum()))
    return {"trades":int(len(pnl)),"win_rate_pct":float((pnl>0).mean()*100),"profit_factor":float(wins.sum()/loss_total) if loss_total else None,"expectancy_pct":float(pnl.mean()),"avg_win_pct":float(wins.mean()) if len(wins) else 0.0,"avg_loss_pct":float(losses.mean()) if len(losses) else 0.0,"max_drawdown_pct":float(dd.min()),"trading_days":int(trades.loc[pnl.index,"Day"].nunique())}

def cost_sensitivity(trades,costs=(0.10,0.15,0.20,0.25)):
    if trades is None or trades.empty or "Gross %" not in trades:
        return pd.DataFrame(columns=["Cost %","Win rate %","Expectancy %","Profit factor"])
    gross = pd.to_numeric(trades["Gross %"],errors="coerce").dropna()
    rows=[]
    for cost in costs:
        net=gross-float(cost); wins,losses=net[net>0],net[net<=0]; loss_total=abs(float(losses.sum()))
        rows.append({"Cost %":float(cost),"Win rate %":float((net>0).mean()*100),"Expectancy %":float(net.mean()),"Profit factor":float(wins.sum()/loss_total) if loss_total else None})
    return pd.DataFrame(rows)
