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
