"""MPR-X historical 5-minute OHLC backtester.

Research only. Signals are evaluated on completed candles; entries are simulated
on later candles with conservative gap/chase and ambiguity handling. No broker
orders or guaranteed fills are involved.
"""
from __future__ import annotations

from datetime import time
import math

import numpy as np
import pandas as pd

import balanced_intraday as BI
import mprx_execution as EX


TRADE_COLUMNS = [
    "Symbol", "Day", "Side", "Signal time", "Entry time", "Entry",
    "Stop", "Target 1", "Target 2", "Exit time", "Exit", "Outcome",
    "Gross PnL", "Costs", "Net PnL", "R", "Bars held",
]
DIAGNOSTIC_COLUMNS = ["Day", "Symbol", "Signal time", "Status", "Reason"]


def _ist_index(frame: pd.DataFrame) -> pd.DatetimeIndex:
    idx = pd.DatetimeIndex(frame.index)
    if idx.tz is not None:
        idx = idx.tz_convert("Asia/Kolkata").tz_localize(None)
    return idx


def _atr(frame: pd.DataFrame, period: int = 14) -> pd.Series:
    prev = frame["Close"].shift(1)
    tr = pd.concat([
        frame["High"] - frame["Low"],
        (frame["High"] - prev).abs(),
        (frame["Low"] - prev).abs(),
    ], axis=1).max(axis=1)
    return tr.rolling(period, min_periods=period).mean()


def _validate_bars(bars: pd.DataFrame) -> pd.DataFrame:
    if not isinstance(bars, pd.DataFrame) or bars.empty:
        raise ValueError("bars must be a non-empty OHLCV DataFrame.")
    required = {"Open", "High", "Low", "Close", "Volume"}
    missing = required.difference(bars.columns)
    if missing:
        raise ValueError(f"bars missing required columns: {', '.join(sorted(missing))}")
    d = bars.copy()
    d.index = _ist_index(d)
    d = d[~d.index.duplicated(keep="last")].sort_index()
    price_columns = ["Open", "High", "Low", "Close"]
    for col in (*price_columns, "Volume"):
        d[col] = pd.to_numeric(d[col], errors="coerce")
    values = d[price_columns].to_numpy(dtype=float)
    volume = d["Volume"].to_numpy(dtype=float)
    if not np.isfinite(values).all() or (values <= 0).any():
        raise ValueError("OHLC prices must be finite and positive.")
    if not np.isfinite(volume).all() or (volume < 0).any():
        raise ValueError("Volume must be finite and nonnegative.")
    invalid = ((d["High"] < d["Low"]) | (d["High"] < d["Open"]) |
               (d["High"] < d["Close"]) | (d["Low"] > d["Open"]) |
               (d["Low"] > d["Close"]))
    if invalid.any():
        raise ValueError("Invalid OHLC candle: require Low <= Open/Close <= High.")
    d["Day"] = d.index.normalize()
    return d


def run_backtest(
    bars: pd.DataFrame,
    strategy_params: BI.Params = BI.Params(),
    execution_params: EX.ExecutionParams = EX.ExecutionParams(),
    symbol: str = "",
    cost_pct: float = 0.15,
    atr_period: int = 14,
    activation_r: float = 1.0,
    trailing_atr_multiple: float = 1.0,
) -> dict:
    """Run MPR-X over prepared Balanced Intraday 5-minute candles.

    Cost is an estimated round-trip percentage of entry notional. Ambiguous
    OHLC bars are excluded from P&L and counted in diagnostics, not guessed.
    """
    if not math.isfinite(cost_pct) or cost_pct < 0:
        raise ValueError("cost_pct must be finite and nonnegative.")
    if atr_period < 2:
        raise ValueError("atr_period must be at least 2.")
    if (not math.isfinite(activation_r) or not math.isfinite(trailing_atr_multiple)
            or activation_r < 0 or trailing_atr_multiple <= 0):
        raise ValueError("Trailing parameters must be finite; activation_r nonnegative and ATR multiple positive.")

    d = _validate_bars(bars)
    if "Day" not in d:
        d["Day"] = d.index.normalize()
    if not {"VWAP", "EMA9", "EMA20", "RSI", "NiftySide", "RVOL"}.issubset(d.columns):
        d = BI.prepare(d)
    d["ATR_MPRX"] = _atr(d, atr_period)
    signals = BI.signal_frame(d, strategy_params)

    trades: list[dict] = []
    diagnostics: list[dict] = []
    for day, session in d.groupby("Day", sort=True):
        signal_hits = signals.loc[session.index]
        signal_hits = signal_hits[signal_hits.ne(0)]
        if signal_hits.empty:
            continue
        signal_time = signal_hits.index[0]
        signal_pos = session.index.get_loc(signal_time)
        signal_bar = session.iloc[signal_pos]
        atr = float(d.loc[signal_time, "ATR_MPRX"])
        side = "BUY" if int(signal_hits.iloc[0]) > 0 else "SELL"

        def record(status: str, reason: str):
            diagnostics.append({
                "Day": day, "Symbol": symbol, "Signal time": signal_time,
                "Status": status, "Reason": reason,
            })

        if not math.isfinite(atr) or atr <= 0:
            record("SKIPPED", "Insufficient valid ATR at signal candle.")
            continue
        plan = EX.build_plan(
            signal_bar, side, atr, params=execution_params, symbol=symbol
        )
        if plan["status"] != "WAITING":
            record("REJECTED", plan["reason"])
            continue

        filled = None
        entry_idx = None
        entry_pos = None
        for j in range(signal_pos + 1, len(session)):
            ts = session.index[j]
            bar = session.iloc[j]
            if ts.time() > execution_params.last_entry_time:
                record("EXPIRED", "Entry cutoff passed without an eligible trigger.")
                break
            direction = 1 if side == "BUY" else -1
            trigger, limit, stop = (float(plan[k]) for k in
                                    ("entry_trigger", "entry_limit", "stop_loss"))
            opened = float(bar.Open)
            if direction > 0:
                gap_stop, gap_chase = opened <= stop, opened > limit
                stop_touched, trigger_touched = float(bar.Low) <= stop, float(bar.High) >= trigger
                chase = float(bar.High) > limit
            else:
                gap_stop, gap_chase = opened >= stop, opened < limit
                stop_touched, trigger_touched = float(bar.High) >= stop, float(bar.Low) <= trigger
                chase = float(bar.Low) < limit

            if gap_stop:
                record("INVALIDATED", "Opening gap crossed the protective stop before entry.")
                break
            if gap_chase or chase:
                record("INVALIDATED", "Candle traded beyond the maximum permitted entry band.")
                break
            if stop_touched and trigger_touched:
                record("AMBIGUOUS", "Entry trigger and pre-entry stop were both touched in one OHLC candle.")
                break
            if stop_touched:
                record("INVALIDATED", "Protective stop was touched before the entry trigger.")
                break
            if not trigger_touched:
                continue

            # A stop-triggered order can fill worse than its trigger on a gap,
            # but never beyond the configured limit. This is an OHLC estimate.
            fill_price = max(opened, trigger) if direction > 0 else min(opened, trigger)
            confirmed = EX.confirm_fill(plan, fill_price, execution_params)
            if not confirmed.get("accepted"):
                record("REJECTED", confirmed.get("reason", "Fill failed risk validation."))
                break
            # Entry and a profit target in one candle have unknowable sequence.
            t1, t2 = float(confirmed["target1"]), float(confirmed["target2"])
            target_touched = (float(bar.High) >= t1 if direction > 0 else float(bar.Low) <= t1)
            if stop_touched or target_touched:
                record("AMBIGUOUS", "Entry candle also touched a stop/target; intrabar order cannot be established.")
                break
            filled, entry_idx, entry_pos = confirmed, ts, j
            break

        if filled is None:
            continue

        position = EX.create_position_state(filled, 1, execution_params)
        exit_row = None
        exit_price = None
        outcome = None
        exit_time = None
        ambiguous_exit = False
        for j in range(entry_pos + 1, len(session)):
            ts = session.index[j]
            bar = session.iloc[j]
            atr_now = float(d.loc[ts, "ATR_MPRX"])
            result = EX.monitor_position_bar(
                position, bar, ts, execution_params,
                atr=atr_now if math.isfinite(atr_now) and atr_now > 0 else None,
                activation_r=activation_r, atr_multiple=trailing_atr_multiple,
            )
            if result["status"] == "REVIEW REQUIRED":
                record("AMBIGUOUS", result["reason"])
                ambiguous_exit = True
                break
            position = result
            if result["status"] == "CLOSED":
                exit_row, exit_time = bar, ts
                outcome = str(result["event"])
                exit_price = float(result["exit_reference"])
                break

        if ambiguous_exit:
            continue
        if exit_row is None and outcome is None:
            # No level or time exit: close at the final available candle close.
            exit_row = session.iloc[-1]
            exit_time = session.index[-1]
            exit_price = float(exit_row.Close)
            outcome = "DATA END"
        if outcome is None:
            continue

        direction = 1 if side == "BUY" else -1
        entry_price = float(filled["entry"])
        qty = 1
        gross = direction * (exit_price - entry_price) * qty
        costs = entry_price * qty * cost_pct / 100.0
        net = gross - costs
        initial_risk = float(filled["risk_per_share"])
        trades.append({
            "Symbol": symbol, "Day": day, "Side": side,
            "Signal time": signal_time, "Entry time": entry_idx,
            "Entry": entry_price, "Stop": float(filled["stop_loss"]),
            "Target 1": float(filled["target1"]), "Target 2": float(filled["target2"]),
            "Exit time": exit_time, "Exit": exit_price, "Outcome": outcome,
            "Gross PnL": gross, "Costs": costs, "Net PnL": net,
            "R": net / initial_risk if initial_risk > 0 else np.nan,
            "Bars held": int(session.index.get_loc(exit_time) - entry_pos),
        })
        record("TRADED", outcome)

    trade_frame = pd.DataFrame(trades, columns=TRADE_COLUMNS)
    diagnostic_frame = pd.DataFrame(diagnostics, columns=DIAGNOSTIC_COLUMNS)
    summary = metrics(trade_frame)
    summary["ambiguous"] = int((diagnostic_frame["Status"] == "AMBIGUOUS").sum()) if not diagnostic_frame.empty else 0
    summary["skipped_or_rejected"] = int(diagnostic_frame["Status"].isin(["SKIPPED", "REJECTED", "INVALIDATED", "EXPIRED"]).sum()) if not diagnostic_frame.empty else 0
    return {
        "trades": trade_frame,
        "diagnostics": diagnostic_frame,
        "metrics": summary,
        "assumptions": {
            "signal": "Balanced Intraday signal on a completed 5-minute candle.",
            "entry": "Later candle only; gap-aware estimated fill at max(open, trigger) for BUY / min(open, trigger) for SELL, inside limit.",
            "ambiguity": "Entry plus stop/target in one candle, or stop plus target after entry, is excluded as AMBIGUOUS.",
            "target1": "Milestone only; no partial exit is assumed.",
            "trailing": "ATR trailing stop activates after Target 1 and applies from the next candle.",
            "costs": f"Estimated round-trip cost {cost_pct:.4f}% of entry notional; not broker-specific.",
            "sizing": "One unit per trade; P&L is per share/unit and excludes position sizing.",
            "end_of_data": "Open trades are marked to the final available candle close.",
        },
    }


def metrics(trades: pd.DataFrame) -> dict:
    """Summarise completed, non-ambiguous simulated trades."""
    if trades is None or trades.empty:
        return {
            "trades": 0, "wins": 0, "losses": 0, "win_rate_pct": 0.0,
            "gross_pnl": 0.0, "costs": 0.0, "net_pnl": 0.0,
            "expectancy_r": None, "profit_factor": None, "max_drawdown": 0.0,
            "ambiguous": 0,
            "skipped_or_rejected": 0,
        }
    pnl = pd.to_numeric(trades["Net PnL"], errors="coerce").dropna()
    wins, losses = pnl[pnl > 0], pnl[pnl < 0]
    equity = pnl.cumsum()
    peak = equity.cummax().clip(lower=0)
    drawdown = equity - peak
    gross_loss = abs(float(losses.sum()))
    return {
        "trades": int(len(pnl)), "wins": int((pnl > 0).sum()),
        "losses": int((pnl < 0).sum()),
        "win_rate_pct": float((pnl > 0).mean() * 100),
        "gross_pnl": float(pd.to_numeric(trades["Gross PnL"]).sum()),
        "costs": float(pd.to_numeric(trades["Costs"]).sum()),
        "net_pnl": float(pnl.sum()),
        "expectancy_r": float(pd.to_numeric(trades["R"]).mean()),
        "profit_factor": float(wins.sum() / gross_loss) if gross_loss else None,
        "max_drawdown": float(drawdown.min()),
        "ambiguous": 0,
    }
