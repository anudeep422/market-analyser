import pandas as pd
from scripts import srt_journal as J


def _t(rows):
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
