import pandas as pd
import pytest
import institutional_reports as R

def test_normalize_delivery_report_computes_delivery_percent():
    raw = pd.DataFrame({"DATE":["22-12-2026"],"SYMBOL":["INFY"],"SERIES":["EQ"],
                        "CLOSE_PRICE":["1500"],"TTL_TRD_QNTY":["10000"],
                        "DELIV_QTY":["4000"]})
    out = R.normalize_delivery_report(raw)
    assert out.iloc[0]["symbol"] == "INFY"
    assert out.iloc[0]["delivery_pct"] == 40

def test_delivery_requires_symbol_and_delivery_quantity():
    with pytest.raises(ValueError):
        R.normalize_delivery_report(pd.DataFrame({"CLOSE":["100"]}))

def test_analyse_delivery_history_labels_possible_not_confirmed():
    raw = pd.DataFrame({
        "DATE":["01-12-2026","02-12-2026","03-12-2026","04-12-2026","07-12-2026","08-12-2026"],
        "SYMBOL":["INFY"]*6,"SERIES":["EQ"]*6,"CLOSE_PRICE":[100,101,102,103,104,106],
        "TTL_TRD_QNTY":[10000]*6,"DELIV_QTY":[3000,3000,3000,3000,3000,5000]})
    result = R.analyse_delivery_history(raw,"INFY",lookback=5,min_rows=5)
    assert result["classification"] == "POSSIBLE DELIVERY-BASED ACCUMULATION"
    assert result["latest_delivery_pct"] == 50
    assert result["delivery_qty_multiple"] > 1.5

def test_normalize_bulk_deals_keeps_client_and_side():
    raw = pd.DataFrame({"DATE":["22-12-2026"],"SYMBOL":["INFY"],
                        "CLIENT_NAME":["Example Fund"],"BUY/SELL":["BUY"],
                        "QUANTITY_TRADED":["1,00,000"],"TRADE_PRICE":["1500"]})
    out = R.normalize_deals_report(raw,"bulk")
    assert out.iloc[0]["client_name"] == "Example Fund"
    assert out.iloc[0]["quantity"] == 100000
    assert out.iloc[0]["side"] == "BUY"
    assert out.iloc[0]["deal_type"] == "BULK"

def test_deals_normalizer_rejects_unknown_side():
    raw = pd.DataFrame({"SYMBOL":["INFY"],"CLIENT_NAME":["X"],
                        "BUY/SELL":["HOLD"],"QUANTITY":["100"]})
    assert R.normalize_deals_report(raw).empty

def test_filter_disclosed_deals_by_symbol():
    raw = pd.DataFrame({"SYMBOL":["INFY","TCS"],"CLIENT_NAME":["A","B"],
                        "BUY/SELL":["BUY","SELL"],"QUANTITY":["100","200"]})
    out = R.filter_disclosed_deals(R.normalize_deals_report(raw),"INFY")
    assert len(out) == 1 and out.iloc[0]["symbol"] == "INFY"


def test_universe_scanner_ranks_delivery_and_disclosed_buy_evidence():
    dates = pd.date_range("2026-12-01", periods=6, freq="B")
    delivery = pd.DataFrame({
        "DATE":dates.strftime("%d-%m-%Y"), "SYMBOL":["INFY"]*6, "SERIES":["EQ"]*6,
        "CLOSE_PRICE":[100,101,102,103,104,106],
        "TTL_TRD_QNTY":[10000]*6, "DELIV_QTY":[3000,3000,3000,3000,3000,5000]})
    deals = R.normalize_deals_report(pd.DataFrame({
        "DATE":["08-12-2026","08-12-2026"], "SYMBOL":["INFY","INFY"],
        "CLIENT_NAME":["Fund A","Fund B"], "BUY/SELL":["BUY","BUY"],
        "QUANTITY_TRADED":["1000","2000"]}), "bulk")
    result = R.scan_institutional_universe(delivery, deals, symbols=["INFY","TCS"])
    assert len(result) == 1
    assert result.iloc[0]["symbol"] == "INFY"
    assert result.iloc[0]["score"] >= 60
    assert result.iloc[0]["classification"] == "MULTI-SOURCE BUYING FOOTPRINT"

def test_universe_scanner_does_not_label_single_delivery_day():
    delivery = pd.DataFrame({"DATE":["08-12-2026"], "SYMBOL":["INFY"],
                             "SERIES":["EQ"], "DELIV_QTY":[5000]})
    result = R.scan_institutional_universe(delivery)
    assert result.empty


def test_merge_delivery_history_is_idempotent():
    a = pd.DataFrame({"DATE":["01-12-2026"],"SYMBOL":["INFY"],"SERIES":["EQ"],
                      "CLOSE_PRICE":[100],"TTL_TRD_QNTY":[1000],"DELIV_QTY":[400]})
    normalized = R.normalize_delivery_report(a)
    merged = R.merge_delivery_history(normalized, normalized)
    assert len(merged) == 1
    assert merged.iloc[0]["delivery_pct"] == 40

def test_merge_deal_history_removes_duplicate_disclosures():
    raw = pd.DataFrame({"DATE":["01-12-2026"],"SYMBOL":["INFY"],
                        "CLIENT_NAME":["Fund A"],"BUY/SELL":["BUY"],
                        "QUANTITY_TRADED":[1000],"TRADE_PRICE":[100]})
    deals = R.normalize_deals_report(raw)
    assert len(R.merge_deal_history(deals, deals)) == 1

def test_persistence_tracker_detects_repeated_elevated_delivery():
    dates = pd.date_range("2026-11-02", periods=12, freq="B")
    qty = [1000]*8 + [1800,1900,2000,2100]
    delivery = pd.DataFrame({
        "DATE":dates.strftime("%d-%m-%Y"), "SYMBOL":["INFY"]*12, "SERIES":["EQ"]*12,
        "CLOSE_PRICE":[100,100,100,100,100,100,100,100,101,102,103,104],
        "TTL_TRD_QNTY":[5000]*12, "DELIV_QTY":qty})
    result = R.track_accumulation_persistence(delivery, lookback=10, min_rows=8)
    assert len(result) == 1
    assert result.iloc[0]["elevated_delivery_days"] >= 2
    assert result.iloc[0]["persistence_label"] in {
        "REPEATED ELEVATED DELIVERY","PERSISTENT HIGH DELIVERY","OCCASIONAL HIGH DELIVERY"}

def test_persistence_tracker_requires_minimum_history():
    delivery = pd.DataFrame({"DATE":["01-12-2026"]*2,"SYMBOL":["INFY"]*2,
                             "DELIV_QTY":[100,200]})
    assert R.track_accumulation_persistence(delivery).empty


def test_smart_scanner_adds_persistence_without_claiming_institutional_identity():
    dates = pd.date_range("2026-11-02", periods=12, freq="B")
    delivery = pd.DataFrame({
        "DATE": dates.strftime("%d-%m-%Y"), "SYMBOL": ["INFY"] * 12,
        "SERIES": ["EQ"] * 12, "CLOSE_PRICE": [100,100,100,100,100,100,100,100,101,102,103,104],
        "TTL_TRD_QNTY": [5000] * 12, "DELIV_QTY": [1000] * 8 + [1800,1900,2000,2100]})
    result = R.scan_smart_accumulation(delivery, symbols=["INFY"], lookback=10, min_rows=8)
    assert len(result) == 1
    assert "smart_evidence_score" in result.columns
    assert result.iloc[0]["elevated_delivery_days"] >= 2
    assert "REVIEW" in result.iloc[0]["research_tier"] or result.iloc[0]["research_tier"] in {
        "DEVELOPING FOOTPRINT", "LIMITED / MIXED EVIDENCE"}
    assert "Proxy evidence only" in result.iloc[0]["interpretation"]
