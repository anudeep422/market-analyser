"""Market-wide NSE FII/FPI and DII cash-market flow normalization.

These aggregate figures provide market context only; they are not stock-level
ownership or buying data. NSE figures may be provisional.
"""
from __future__ import annotations
import re
import pandas as pd

COLUMNS = ["date", "category", "buy_value_cr", "sell_value_cr", "net_value_cr"]

def _key(value: object) -> str:
    return re.sub(r"[^A-Z0-9]", "", str(value).strip().upper())

def _number(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series.astype(str).str.replace(",", "", regex=False)
                          .str.replace("₹", "", regex=False)
                          .str.replace("(", "-", regex=False)
                          .str.replace(")", "", regex=False)
                          .str.replace("—", "", regex=False).str.strip(), errors="coerce")

def normalize_flows(frame: pd.DataFrame, source: str = "NSE") -> pd.DataFrame:
    """Normalize NSE FII/FPI & DII activity CSV to one row per date/category."""
    if frame is None or frame.empty:
        return pd.DataFrame(columns=COLUMNS + ["source", "provisional"])
    cols = {_key(c): c for c in frame.columns}
    aliases = {
        "date": ("DATE", "TRADEDATE", "REPORTINGDATE"),
        "category": ("CATEGORY", "INVESTORCATEGORY", "CLIENTCATEGORY"),
        "buy_value_cr": ("BUYVALUECRORES", "BUYVALUE", "GROSSPURCHASESRSCR", "GROSSPURCHASES"),
        "sell_value_cr": ("SELLVALUECRORES", "SELLVALUE", "GROSSSALESRSCR", "GROSSSALES"),
        "net_value_cr": ("NETVALUECRORES", "NETVALUE", "NETINVESTMENTRSCR", "NETINVESTMENT"),
    }
    chosen = {}
    for name, options in aliases.items():
        chosen[name] = next((cols[_key(x)] for x in options if _key(x) in cols), None)
    if not chosen["date"] or not chosen["category"]:
        raise ValueError("FII/DII CSV must contain Date and Category columns.")
    out = pd.DataFrame()
    out["date"] = pd.to_datetime(frame[chosen["date"]], dayfirst=True, errors="coerce").dt.normalize()
    def _category(value: object) -> str:
        raw = str(value).strip().upper().replace("*", "").strip()
        if raw in ("FII", "FPI") or raw.startswith("FII/FPI"):
            return "FII/FPI"
        if raw == "DII" or raw.startswith("DII "):
            return "DII"
        if raw == "FOREIGN INSTITUTIONAL INVESTOR":
            return "FII/FPI"
        if raw == "DOMESTIC INSTITUTIONAL INVESTOR":
            return "DII"
        return raw
    out["category"] = frame[chosen["category"]].map(_category)
    for name in ("buy_value_cr", "sell_value_cr", "net_value_cr"):
        out[name] = _number(frame[chosen[name]]) if chosen[name] else float("nan")
    if out["net_value_cr"].isna().all() and {"buy_value_cr", "sell_value_cr"}.issubset(out.columns):
        out["net_value_cr"] = out["buy_value_cr"] - out["sell_value_cr"]
    out = out[out["date"].notna() & out["category"].isin(["FII/FPI", "DII"])].copy()
    out["source"] = str(source)
    out["provisional"] = True
    return out[COLUMNS + ["source", "provisional"]].sort_values(["date", "category"]).drop_duplicates(
        ["date", "category", "source"], keep="last").reset_index(drop=True)

def merge_flow_history(existing: pd.DataFrame | None, incoming: pd.DataFrame | None) -> pd.DataFrame:
    frames = [x for x in (existing, incoming) if x is not None and not x.empty]
    if not frames:
        return pd.DataFrame(columns=COLUMNS + ["source", "provisional"])
    merged = pd.concat(frames, ignore_index=True)
    merged["date"] = pd.to_datetime(merged["date"], errors="coerce").dt.normalize()
    for c in ("buy_value_cr", "sell_value_cr", "net_value_cr"):
        merged[c] = pd.to_numeric(merged[c], errors="coerce")
    if "source" not in merged: merged["source"] = "Uploaded"
    if "provisional" not in merged: merged["provisional"] = True
    return merged.dropna(subset=["date"]).drop_duplicates(["date", "category", "source"], keep="last").sort_values(
        ["date", "category"]).reset_index(drop=True)

def summarize_flows(history: pd.DataFrame) -> pd.DataFrame:
    """Return per-category latest, 5-session and 20-session net flows in ₹ crore."""
    columns = ["source", "category", "latest_date", "latest_net_cr", "net_5d_cr", "net_20d_cr", "sessions"]
    if history is None or history.empty:
        return pd.DataFrame(columns=columns)
    data = history.copy()
    data["date"] = pd.to_datetime(data["date"], errors="coerce")
    if "source" not in data:
        data["source"] = "Uploaded"
    data = data.dropna(subset=["date"]).sort_values("date")
    rows = []
    for (source, category), group in data.groupby(["source", "category"]):
        group = group.drop_duplicates("date", keep="last").tail(20)
        vals = pd.to_numeric(group["net_value_cr"], errors="coerce").dropna()
        if vals.empty: continue
        rows.append({"source": source, "category": category, "latest_date": group["date"].max().date().isoformat(),
                     "latest_net_cr": float(vals.iloc[-1]), "net_5d_cr": float(vals.tail(5).sum()),
                     "net_20d_cr": float(vals.sum()), "sessions": int(len(vals))})
    return pd.DataFrame(rows).sort_values(["source", "category"]).reset_index(drop=True) if rows else pd.DataFrame(columns=columns)
