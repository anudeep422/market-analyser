import pandas as pd
import pytest
import fii_dii_flows as F

def test_normalize_nse_fii_dii_rows_and_negative_values():
    raw = pd.DataFrame({
        "Category": ["FII/FPI", "DII"], "Date": ["22-Dec-2026", "22-Dec-2026"],
        "Buy Value (₹ Crores)": ["10,000.00", "12,000.00"],
        "Sell Value (₹ Crores)": ["11,500.00", "9,000.00"],
        "Net Value (₹ Crores)": ["(1,500.00)", "3,000.00"],
    })
    out = F.normalize_flows(raw, source="NSE combined")
    assert len(out) == 2
    assert out.loc[out.category.eq("FII/FPI"), "net_value_cr"].iloc[0] == -1500
    assert out.loc[out.category.eq("DII"), "net_value_cr"].iloc[0] == 3000

def test_missing_required_columns_rejected():
    with pytest.raises(ValueError):
        F.normalize_flows(pd.DataFrame({"Symbol": ["INFY"]}))

def test_merge_is_idempotent_and_summary_uses_latest_20_sessions():
    rows = []
    for day in pd.date_range("2026-11-01", periods=25, freq="B"):
        for category, value in (("FII/FPI", 10), ("DII", -5)):
            rows.append({"date": day, "category": category, "buy_value_cr": 100,
                         "sell_value_cr": 90, "net_value_cr": value,
                         "source": "NSE", "provisional": True})
    raw = pd.DataFrame(rows)
    merged = F.merge_flow_history(raw, raw)
    assert len(merged) == len(raw)
    summary = F.summarize_flows(merged)
    fii = summary[summary.category.eq("FII/FPI")].iloc[0]
    assert fii.sessions == 20
    assert fii.net_5d_cr == 50
    assert fii.net_20d_cr == 200

def test_nse_category_suffix_markers_are_normalized():
    raw = pd.DataFrame({
        "Category": ["FII/FPI *", "DII **"], "Date": ["22-Dec-2026", "22-Dec-2026"],
        "buyValue": ["100", "120"], "sellValue": ["110", "100"], "netValue": ["-10", "20"],
    })
    out = F.normalize_flows(raw)
    assert set(out["category"]) == {"FII/FPI", "DII"}

def test_summary_keeps_exchange_scopes_separate():
    raw = pd.DataFrame([
        {"date":"2026-12-22","category":"DII","buy_value_cr":120,"sell_value_cr":90,
         "net_value_cr":30,"source":"NSE-only","provisional":True},
        {"date":"2026-12-22","category":"DII","buy_value_cr":150,"sell_value_cr":100,
         "net_value_cr":50,"source":"Combined NSE+BSE+MSEI","provisional":True},
    ])
    summary = F.summarize_flows(raw)
    assert len(summary) == 2
    assert set(summary["source"]) == {"NSE-only", "Combined NSE+BSE+MSEI"}
    assert set(summary["latest_net_cr"]) == {30, 50}
