import pandas as pd
from scripts import srt_journal as J


def _t(rows):
    rows = [r + [""] * (len(J.TRADE_COLS) - len(r)) for r in rows]
    return pd.DataFrame(rows, columns=J.TRADE_COLS).astype(str)


def test_basket_takes_first_signal_and_breaks_ties_by_narrow_cpr():
    trades = _t([
        ["2026-12-14", "AAA", "stock", "LONG", "10:05", "100", "15:15", "101", "1", "1", "0.1", "0.9"],
        ["2026-12-14", "BBB", "stock", "SHORT", "09:50", "200", "15:15", "198", "2", "1", "0.1", "0.9"],
        ["2026-12-14", "CCC", "stock", "LONG", "09:50", "400", "10:30", "396", "-4", "-1", "0.1", "-1.1"],
    ])
    days = pd.DataFrame([
        ["2026-12-14", s, "stock", c, "trend", "False", "1", "0"] for s, c in (("AAA", 5), ("BBB", 40), ("CCC", 10))
    ] + [["2026-12-15", "AAA", "stock", "80", "range", "False", "0", "0"]], columns=J.DAY_COLS).astype(str)
    b = J.basket(trades, days)
    assert list(b.symbol) == ["CCC", ""]          # 09:50 tie -> CCC has the narrower CPR
    assert b.iloc[0].shares == 200 and b.iloc[0].note == "paper trade"
    assert b.iloc[1].note.startswith("NO TRADE")
    s = J.summarize(trades, days)["basket"]
    assert s["trades"] == 1 and s["no_trade_days"] == 1 and s["total_rupees"] == -880.0


def test_agree_basket_skips_signals_against_the_market():
    import market_breadth as MBR
    assert MBR.verdict(1, 0.70) == "agree" and MBR.verdict(-1, 0.30) == "agree"
    assert MBR.verdict(1, 0.50) == "mixed" and MBR.verdict(-1, 0.80) == "against" and MBR.verdict(1, None) == "unknown"
    trades = _t([
        ["2026-12-14", "AAA", "stock", "LONG", "09:50", "100", "15:15", "101", "1", "1", "0.1", "0.9", "0.50"],
        ["2026-12-14", "BBB", "stock", "SHORT", "10:05", "200", "15:15", "198", "2", "1", "0.1", "0.9", "0.30"],
    ])
    days = pd.DataFrame([["2026-12-14", s, "stock", "10", "trend", "False", "1", "0"] for s in ("AAA", "BBB")],
                        columns=J.DAY_COLS).astype(str)
    assert list(J.basket(trades, days).symbol) == ["AAA"]
    assert list(J.basket(trades, days, agree_only=True).symbol) == ["BBB"]
    assert J.summarize(trades, days)["basket_agree"]["trades"] == 1


def test_breadth_needs_enough_stocks():
    import market_breadth as MBR
    idx = pd.date_range("2026-12-14 09:15", periods=3, freq="5min")
    few = {f"S{i}": pd.Series([1.0, 0.0, 1.0], index=idx) for i in range(10)}
    assert MBR.breadth(few).isna().all()
    many = {f"S{i}": pd.Series([1.0 if i < 20 else 0.0] * 3, index=idx) for i in range(30)}
    assert abs(MBR.breadth(many).iloc[0] - 20 / 30) < 1e-9
