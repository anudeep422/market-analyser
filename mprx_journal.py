"""MPR-X paper trade journal and performance analytics.

Only completed, manually recorded trades are journalled. This module is pure
pandas logic; persistence and UI are handled by the Streamlit application.
"""
from __future__ import annotations

from datetime import datetime
import math

import pandas as pd

COLUMNS = [
    "id", "Opened", "Closed", "Symbol", "Side", "Qty", "Entry", "Exit",
    "Stop", "Target1", "Target2", "Gross PnL", "Costs", "Net PnL",
    "Risk ₹", "R Multiple", "Mode", "Notes",
]


def empty_journal() -> pd.DataFrame:
    return pd.DataFrame(columns=COLUMNS)


def normalize(journal: pd.DataFrame | None) -> pd.DataFrame:
    frame = empty_journal() if journal is None else journal.copy()
    for col in COLUMNS:
        if col not in frame:
            frame[col] = None
    for col in ("Opened", "Closed"):
        frame[col] = pd.to_datetime(frame[col], errors="coerce")
    for col in ("Qty", "Entry", "Exit", "Stop", "Target1", "Target2",
                "Gross PnL", "Costs", "Net PnL", "Risk ₹", "R Multiple"):
        frame[col] = pd.to_numeric(frame[col], errors="coerce")
    frame["id"] = pd.to_numeric(frame["id"], errors="coerce").astype("Int64")
    return frame[COLUMNS].sort_values(["Closed", "id"], na_position="last").reset_index(drop=True)


def add_closed_trade(
    journal: pd.DataFrame | None,
    symbol: str,
    side: str,
    quantity: int,
    entry: float,
    exit_price: float,
    stop: float,
    target1: float | None = None,
    target2: float | None = None,
    cost_pct: float = 0.10,
    mode: str = "Paper",
    notes: str = "",
    opened: datetime | None = None,
    closed: datetime | None = None,
) -> pd.DataFrame:
    """Append one manually completed trade; costs are % of entry notional."""
    frame = normalize(journal)
    side = str(side).strip().upper()
    symbol = str(symbol).strip().upper()
    if not symbol:
        raise ValueError("symbol is required.")
    if side not in {"BUY", "SELL"}:
        raise ValueError("side must be BUY or SELL.")
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 1:
        raise ValueError("quantity must be a positive whole number.")
    values = [entry, exit_price, stop, cost_pct]
    if not all(math.isfinite(float(v)) for v in values):
        raise ValueError("Prices and costs must be finite.")
    if entry <= 0 or exit_price <= 0 or stop <= 0 or cost_pct < 0:
        raise ValueError("Prices must be positive and cost_pct nonnegative.")
    if side == "BUY" and stop >= entry:
        raise ValueError("BUY stop must be below entry.")
    if side == "SELL" and stop <= entry:
        raise ValueError("SELL stop must be above entry.")
    for target in (target1, target2):
        if target is not None and (not math.isfinite(float(target)) or target <= 0):
            raise ValueError("Targets must be finite and positive.")
    if side == "BUY":
        if target1 is not None and target1 <= entry:
            raise ValueError("BUY Target 1 must be above entry.")
        if target2 is not None and target2 <= entry:
            raise ValueError("BUY Target 2 must be above entry.")
        if target1 is not None and target2 is not None and target2 <= target1:
            raise ValueError("BUY Target 2 must be above Target 1.")
    else:
        if target1 is not None and target1 >= entry:
            raise ValueError("SELL Target 1 must be below entry.")
        if target2 is not None and target2 >= entry:
            raise ValueError("SELL Target 2 must be below entry.")
        if target1 is not None and target2 is not None and target2 >= target1:
            raise ValueError("SELL Target 2 must be below Target 1.")
    if mode not in {"Paper", "Real"}:
        raise ValueError("mode must be Paper or Real.")

    direction = 1 if side == "BUY" else -1
    gross = direction * (float(exit_price) - float(entry)) * quantity
    costs = float(entry) * quantity * float(cost_pct) / 100
    net = gross - costs
    risk = abs(float(entry) - float(stop)) * quantity
    next_id = int(frame["id"].max()) + 1 if frame["id"].notna().any() else 1
    row = {
        "id": next_id, "Opened": pd.Timestamp(opened or datetime.now()),
        "Closed": pd.Timestamp(closed or datetime.now()), "Symbol": symbol,
        "Side": side, "Qty": quantity, "Entry": float(entry),
        "Exit": float(exit_price), "Stop": float(stop),
        "Target1": float(target1) if target1 is not None else None,
        "Target2": float(target2) if target2 is not None else None,
        "Gross PnL": round(gross, 2), "Costs": round(costs, 2),
        "Net PnL": round(net, 2), "Risk ₹": round(risk, 2),
        "R Multiple": round(net / risk, 4) if risk > 0 else None,
        "Mode": mode, "Notes": str(notes),
    }
    return normalize(pd.concat([frame, pd.DataFrame([row])], ignore_index=True))


def analytics(journal: pd.DataFrame | None, mode: str = "All") -> dict:
    frame = normalize(journal)
    if mode not in {"All", "Paper", "Real"}:
        raise ValueError("mode must be All, Paper or Real.")
    if mode != "All":
        frame = frame[frame["Mode"] == mode]
    closed = frame.dropna(subset=["Net PnL"]).sort_values(["Closed", "id"])
    if closed.empty:
        return {
            "trades": 0, "wins": 0, "losses": 0, "win_rate_pct": 0.0,
            "net_pnl": 0.0, "gross_pnl": 0.0, "costs": 0.0,
            "avg_trade": 0.0, "avg_win": None, "avg_loss": None,
            "profit_factor": None, "expectancy_r": None, "max_drawdown": 0.0,
        }
    pnl = closed["Net PnL"].astype(float)
    wins, losses = pnl[pnl > 0], pnl[pnl < 0]
    gross_loss = abs(float(losses.sum()))
    equity = pnl.cumsum()
    peak = equity.cummax().clip(lower=0)
    drawdown = equity - peak
    valid_r = closed["R Multiple"].dropna()
    return {
        "trades": int(len(closed)), "wins": int((pnl > 0).sum()),
        "losses": int((pnl < 0).sum()),
        "win_rate_pct": float((pnl > 0).mean() * 100),
        "net_pnl": float(pnl.sum()),
        "gross_pnl": float(closed["Gross PnL"].sum()),
        "costs": float(closed["Costs"].sum()),
        "avg_trade": float(pnl.mean()),
        "avg_win": float(wins.mean()) if len(wins) else None,
        "avg_loss": float(losses.mean()) if len(losses) else None,
        "profit_factor": float(wins.sum() / gross_loss) if gross_loss else None,
        "expectancy_r": float(valid_r.mean()) if len(valid_r) else None,
        "max_drawdown": float(drawdown.min()),
    }


def period_summary(journal: pd.DataFrame | None, freq: str = "W") -> pd.DataFrame:
    if freq not in {"D", "W", "M"}:
        raise ValueError("freq must be D, W or M.")
    frame = normalize(journal).dropna(subset=["Net PnL", "Closed"]).copy()
    columns = ["Period", "Trades", "Wins", "Win %", "Net PnL", "Avg R"]
    if frame.empty:
        return pd.DataFrame(columns=columns)
    frame["Period"] = frame["Closed"].dt.to_period(freq).astype(str)
    rows = []
    for period, group in frame.groupby("Period", sort=True):
        pnl = group["Net PnL"]
        r = group["R Multiple"].dropna()
        rows.append({
            "Period": period, "Trades": len(group),
            "Wins": int((pnl > 0).sum()),
            "Win %": round(float((pnl > 0).mean() * 100), 1),
            "Net PnL": round(float(pnl.sum()), 2),
            "Avg R": round(float(r.mean()), 3) if len(r) else None,
        })
    return pd.DataFrame(rows).sort_values("Period", ascending=False).reset_index(drop=True)


def symbol_summary(journal: pd.DataFrame | None) -> pd.DataFrame:
    frame = normalize(journal).dropna(subset=["Net PnL"])
    columns = ["Symbol", "Trades", "Win %", "Net PnL", "Avg R"]
    if frame.empty:
        return pd.DataFrame(columns=columns)
    rows = []
    for symbol, group in frame.groupby("Symbol"):
        pnl = group["Net PnL"]
        r = group["R Multiple"].dropna()
        rows.append({
            "Symbol": symbol, "Trades": len(group),
            "Win %": round(float((pnl > 0).mean() * 100), 1),
            "Net PnL": round(float(pnl.sum()), 2),
            "Avg R": round(float(r.mean()), 3) if len(r) else None,
        })
    return pd.DataFrame(rows).sort_values("Net PnL", ascending=False).reset_index(drop=True)
