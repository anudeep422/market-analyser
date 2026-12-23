import io
import zipfile
import pandas as pd
import pytest
import nse_reports as N

class Response:
    def __init__(self, payload=None, content=b"", error=None):
        self.payload, self.content, self.error = payload, content, error
    def raise_for_status(self):
        if self.error:
            raise self.error
    def json(self):
        return self.payload

class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.headers = {}
        self.calls = []
    def get(self, url, timeout=None):
        self.calls.append(url)
        item = self.responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

def metadata():
    return {"CurrentDay":[
        {"fileKey":"CM-BHAVDATA-FULL","tradingDate":"22-Dec-2026",
         "filePath":"https://nsearchives.nseindia.com/content/equities/","fileActlName":"sec_bhavdata_full_22122026.csv","fileSize":"100"},
        {"fileKey":"CM-BULK-DEAL","tradingDate":"22-Dec-2026",
         "filePath":"https://nsearchives.nseindia.com/content/equities/","fileActlName":"bulk.csv"},
        {"fileKey":"CM-BLOCK-DEAL","tradingDate":"22-Dec-2026",
         "filePath":"https://nsearchives.nseindia.com/content/equities/","fileActlName":"block.csv"}],
        "PreviousDay":[]}

def test_fetch_latest_reports_reads_csv_and_records_provenance():
    payloads = [
        Response(), Response(), Response(payload=metadata()),
        Response(content=b"SYMBOL,SERIES,DATE1,CLOSE_PRICE,TTL_TRD_QNTY,DELIV_QTY,DELIV_PER\nINFY,EQ,22-DEC-2026,100,1000,400,40\n"),
        Response(content=b"Date,Symbol,Client Name,Buy/Sell,Quantity Traded,Trade Price\n22-DEC-2026,INFY,Fund A,BUY,1000,100\n"),
        Response(content=b"Date,Symbol,Client Name,Buy/Sell,Quantity Traded,Trade Price\n22-DEC-2026,TCS,Fund B,SELL,500,200\n"),
    ]
    client = FakeSession(payloads)
    result = N.fetch_latest_reports(client, pause=0)
    assert len(result["delivery"]) == 1
    assert len(result["bulk"]) == 1 and len(result["block"]) == 1
    assert result["sources"]["delivery"]["trading_date"] == "22-Dec-2026"

def test_csv_from_bytes_reads_zip():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("data.csv", "SYMBOL,DELIV_QTY\nINFY,100\n")
    frame = N._csv_from_bytes(buffer.getvalue())
    assert frame.iloc[0]["SYMBOL"] == "INFY"

def test_missing_report_metadata_is_warning_not_fake_data():
    client = FakeSession([Response(), Response(), Response(payload={"CurrentDay":[],"PreviousDay":[]})])
    result = N.fetch_latest_reports(client, pause=0)
    assert result["delivery"].empty
    assert any("not published" in warning for warning in result["warnings"])

def test_retries_must_be_positive():
    with pytest.raises(ValueError):
        N.fetch_latest_reports(FakeSession([]), retries=0)


def test_fetch_latest_fii_dii_returns_separate_market_tables():
    payload = {
        "data": [
            {"category": "DII **", "date": "22-Dec-2026", "buyValue": "100", "sellValue": "80", "netValue": "20"},
            {"category": "FII/FPI *", "date": "22-Dec-2026", "buyValue": "70", "sellValue": "90", "netValue": "-20"},
        ],
        "data1": [
            {"category": "DII **", "date": "22-Dec-2026", "buyValue": "120", "sellValue": "90", "netValue": "30"},
            {"category": "FII/FPI *", "date": "22-Dec-2026", "buyValue": "80", "sellValue": "100", "netValue": "-20"},
        ],
    }
    client = FakeSession([Response(), Response(), Response(payload=payload)])
    result = N.fetch_latest_fii_dii(client, pause=0)
    assert len(result["nse"]) == 2
    assert len(result["combined"]) == 2
    assert "NSE-only" in result["sources"]["nse"]["source"]


def test_fetch_latest_fii_dii_warns_when_combined_table_missing():
    payload = {"data": [{"category": "DII", "date": "22-Dec-2026",
                         "buyValue": "100", "sellValue": "80", "netValue": "20"}]}
    client = FakeSession([Response(), Response(), Response(payload=payload)])
    result = N.fetch_latest_fii_dii(client, pause=0)
    assert len(result["nse"]) == 1
    assert result["combined"].empty
    assert any("Combined" in warning for warning in result["warnings"])
