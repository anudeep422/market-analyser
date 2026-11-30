"""Run LTR on stock and NIFTY 5-minute OHLCV CSV exports."""
from pathlib import Path
import argparse
import sys
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from liquidity_trap import Params,backtest,cost_sensitivity,metrics,prepare

def load_csv(path):
    f=pd.read_csv(path)
    col=next((c for c in f.columns if c.lower() in {"timestamp","datetime","date"}),None)
    if col is None: raise ValueError(f"{path}: timestamp/datetime/date column required")
    f[col]=pd.to_datetime(f[col],errors="raise")
    return f.set_index(col).sort_index()

def main():
    ap=argparse.ArgumentParser(description="Paper-only Liquidity Trap Reversal backtest")
    ap.add_argument("--stock",required=True); ap.add_argument("--nifty",required=True)
    ap.add_argument("--symbol",default="STOCK"); ap.add_argument("--cost",type=float,default=0.15)
    ap.add_argument("--output",default="ltr_trades.csv")
    a=ap.parse_args()
    d=prepare(load_csv(a.stock),load_csv(a.nifty))
    t=backtest(d,Params(cost_pct=a.cost),a.symbol)
    print("LTR research metrics — not a live-performance claim")
    for k,v in metrics(t).items(): print(f"{k}: {v}")
    print("\nCost sensitivity:\n",cost_sensitivity(t).to_string(index=False))
    t.to_csv(a.output,index=False); print(f"Saved: {Path(a.output).resolve()}")
    if d.empty: return 2
    if d.Day.nunique()<20: print(f"WARNING: only {d.Day.nunique()} sessions; sample is preliminary.")
    return 0
if __name__=="__main__": raise SystemExit(main())
