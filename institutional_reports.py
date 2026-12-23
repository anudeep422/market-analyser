"""NSE cash-market disclosed activity normalizers and delivery analysis.

Inputs are user-supplied NSE report CSVs. The module does not scrape NSE,
identify undisclosed institutions, or treat delivery as proof of accumulation.
"""
from __future__ import annotations
import re
import pandas as pd

def _key(value: object) -> str:
    return re.sub(r"[^A-Z0-9]", "", str(value).strip().upper())

def _column_map(frame: pd.DataFrame) -> dict[str, str]:
    return {_key(c): c for c in frame.columns}

def _find(columns: dict[str, str], *aliases: str) -> str | None:
    for alias in aliases:
        if _key(alias) in columns:
            return columns[_key(alias)]
    return None

def _number(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series.astype(str).str.replace(",", "", regex=False)
                          .str.replace("%", "", regex=False).str.strip(), errors="coerce")

def normalize_delivery_report(frame: pd.DataFrame) -> pd.DataFrame:
    """Normalize NSE security-wise delivery/bhavdata CSV to stable columns."""
    if frame is None or frame.empty:
        return pd.DataFrame(columns=["date","symbol","series","close","traded_qty","delivery_qty","delivery_pct"])
    cols = _column_map(frame)
    aliases = {
        "date": ("DATE", "DATE1", "TIMESTAMP", "TRADE_DATE"),
        "symbol": ("SYMBOL", "TCKRSYMB", "SECURITY"),
        "series": ("SERIES", "SCTYSRS"),
        "close": ("CLOSE_PRICE", "CLOSE", "CLSPRC"),
        "traded_qty": ("TTL_TRD_QNTY", "TOTTRDQTY", "TOTAL_TRADED_QUANTITY", "TOTTRDQTY"),
        "delivery_qty": ("DELIV_QTY", "DELIVERY_QTY", "DELIVERABLE_QTY", "DELIVQTY", "DELIVERABLEQUANTITY"),
        "delivery_pct": ("DELIV_PER", "DELIVERY_PERCENT", "DELIVERY_PCT", "DELIVPER"),
    }
    chosen = {name: _find(cols, *names) for name, names in aliases.items()}
    if not chosen["symbol"] or not chosen["delivery_qty"]:
        raise ValueError("Delivery CSV needs SYMBOL and DELIV_QTY (or recognized equivalents) columns.")
    out = pd.DataFrame(index=frame.index)
    for name, source in chosen.items():
        if source is not None:
            out[name] = frame[source]
    out["symbol"] = out["symbol"].astype(str).str.strip().str.upper()
    if "date" in out:
        out["date"] = pd.to_datetime(out["date"], errors="coerce", dayfirst=True)
    else:
        out["date"] = pd.NaT
    if "series" in out:
        out["series"] = out["series"].astype(str).str.strip().str.upper()
    else:
        out["series"] = ""
    for name in ("close", "traded_qty", "delivery_qty", "delivery_pct"):
        if name not in out:
            out[name] = float("nan")
        else:
            out[name] = _number(out[name])
    computed = out["delivery_qty"].div(out["traded_qty"].where(out["traded_qty"] > 0)).mul(100)
    out["delivery_pct"] = out["delivery_pct"].fillna(computed)
    out = out.dropna(subset=["symbol", "delivery_qty"])
    out = out[out["symbol"].ne("")]
    return out[["date","symbol","series","close","traded_qty","delivery_qty","delivery_pct"]].reset_index(drop=True)

def normalize_deals_report(frame: pd.DataFrame, deal_type: str = "bulk") -> pd.DataFrame:
    """Normalize NSE bulk/block CSV; retain disclosed client and direction."""
    kind = str(deal_type).strip().lower()
    if kind not in {"bulk", "block"}:
        raise ValueError("deal_type must be 'bulk' or 'block'.")
    if frame is None or frame.empty:
        return pd.DataFrame(columns=["date","symbol","client_name","side","quantity","price","deal_type"])
    cols = _column_map(frame)
    aliases = {
        "date": ("DATE", "TRADE_DATE", "TIMESTAMP"),
        "symbol": ("SYMBOL", "TCKRSYMB", "SECURITY"),
        "client_name": ("CLIENT_NAME", "CLIENT", "CLIENTNAME", "INVESTOR_NAME"),
        "side": ("BUY_SELL", "BUY/SELL", "TRANSACTION_TYPE", "SIDE"),
        "quantity": ("QUANTITY_TRADED", "QTY_TRD", "QUANTITY", "QTY"),
        "price": ("TRADE_PRICE", "WGHT_AVG_PRICE", "WEIGHTED_AVERAGE_PRICE", "TRADE PRICE/ WGHT. AVG. PRICE", "PRICE"),
    }
    chosen = {name: _find(cols, *names) for name, names in aliases.items()}
    required = ("symbol", "client_name", "side", "quantity")
    missing = [name for name in required if chosen[name] is None]
    if missing:
        raise ValueError(f"{kind.title()} deals CSV is missing required fields: {', '.join(missing)}.")
    out = pd.DataFrame(index=frame.index)
    for name, source in chosen.items():
        if source is not None:
            out[name] = frame[source]
    out["date"] = pd.to_datetime(out["date"], errors="coerce", dayfirst=True) if "date" in out else pd.NaT
    out["symbol"] = out["symbol"].astype(str).str.strip().str.upper()
    out["client_name"] = out["client_name"].astype(str).str.strip()
    out["side"] = out["side"].astype(str).str.strip().str.upper()
    out["side"] = out["side"].replace({"B":"BUY", "S":"SELL"})
    out["quantity"] = _number(out["quantity"])
    out["price"] = _number(out["price"]) if "price" in out else float("nan")
    out["deal_type"] = kind.upper()
    out = out[out["side"].isin(["BUY","SELL"]) & out["quantity"].gt(0)]
    return out[["date","symbol","client_name","side","quantity","price","deal_type"]].reset_index(drop=True)

def analyse_delivery_history(frame: pd.DataFrame, symbol: str,
                             lookback: int = 20, min_rows: int = 5) -> dict:
    """Summarize delivery participation; label only a possible footprint."""
    if lookback < 2 or min_rows < 2:
        raise ValueError("lookback and min_rows must be >= 2.")
    d = normalize_delivery_report(frame)
    s = str(symbol).strip().upper()
    d = d[d["symbol"].eq(s)].copy()
    if "series" in d and d["series"].ne("").any():
        d = d[d["series"].isin(["EQ", ""])].copy()
    d = d.dropna(subset=["delivery_qty"]).sort_values("date")
    if len(d) < min_rows:
        return {"symbol": s, "status":"INSUFFICIENT DATA", "observations":int(len(d)),
                "classification":"NO CLEAR EVIDENCE", "reasons":[f"Need at least {min_rows} daily observations."]}
    recent = d.tail(lookback)
    baseline = d.iloc[:-1].tail(lookback)
    latest = d.iloc[-1]
    prior_pct = baseline["delivery_pct"].dropna()
    prior_qty = baseline["delivery_qty"].dropna()
    pct_avg = float(prior_pct.mean()) if not prior_pct.empty else None
    qty_avg = float(prior_qty.mean()) if not prior_qty.empty else None
    delivery_pct = float(latest["delivery_pct"]) if pd.notna(latest["delivery_pct"]) else None
    qty_multiple = float(latest["delivery_qty"] / qty_avg) if qty_avg and qty_avg > 0 else None
    close_change = None
    if len(recent) >= 2 and recent["close"].notna().sum() >= 2:
        c = recent["close"].dropna()
        close_change = float((c.iloc[-1] / c.iloc[0] - 1) * 100) if c.iloc[0] else None
    reasons = []
    if delivery_pct is not None and pct_avg is not None:
        reasons.append(f"Latest delivery share {delivery_pct:.1f}% versus prior average {pct_avg:.1f}%.")
    if qty_multiple is not None:
        reasons.append(f"Latest delivery quantity is {qty_multiple:.2f}x the prior-period average.")
    if close_change is not None:
        reasons.append(f"Price change across available recent observations: {close_change:+.2f}%.")
    elevated_pct = delivery_pct is not None and pct_avg is not None and delivery_pct >= pct_avg * 1.2
    elevated_qty = qty_multiple is not None and qty_multiple >= 1.5
    if elevated_pct and elevated_qty and close_change is not None and close_change > 0:
        label = "POSSIBLE DELIVERY-BASED ACCUMULATION"
    elif elevated_pct and elevated_qty and close_change is not None and close_change < 0:
        label = "HIGH DELIVERY WITH PRICE WEAKNESS"
    else:
        label = "NO CLEAR DELIVERY FOOTPRINT"
    return {"symbol":s, "status":"DISCLOSED DAILY DATA", "observations":int(len(d)),
            "latest_date":str(latest["date"].date()) if pd.notna(latest["date"]) else None,
            "latest_delivery_qty":float(latest["delivery_qty"]),
            "latest_delivery_pct":delivery_pct, "prior_avg_delivery_pct":pct_avg,
            "delivery_qty_multiple":qty_multiple, "price_change_pct":close_change,
            "classification":label, "reasons":reasons,
            "limitations":["Delivery quantity is not a buyer identity or proof of institutional accumulation.",
                           "Delivery percentage is total deliverable quantity divided by traded quantity.",
                           "Use bulk/block disclosures and shareholding changes for additional confirmation."]}

def filter_disclosed_deals(frame: pd.DataFrame, symbol: str | None = None) -> pd.DataFrame:
    """Filter already-normalized disclosed deals without guessing client category."""
    d = frame.copy()
    if symbol:
        d = d[d["symbol"].astype(str).str.upper().eq(str(symbol).strip().upper())]
    return d.sort_values(["date","quantity"], ascending=[False,False], na_position="last").reset_index(drop=True)


def scan_institutional_universe(delivery_frame: pd.DataFrame,
                                deals_frame: pd.DataFrame | None = None,
                                symbols: list[str] | None = None,
                                lookback: int = 20,
                                min_rows: int = 5) -> pd.DataFrame:
    """Rank symbols by disclosed delivery/deal evidence; score is not probability."""
    d = normalize_delivery_report(delivery_frame)
    if symbols:
        wanted = {str(x).strip().upper() for x in symbols if str(x).strip()}
        d = d[d["symbol"].isin(wanted)]
    if "series" in d and d["series"].ne("").any():
        d = d[d["series"].isin(["EQ", ""])].copy()
    normalized_deals = deals_frame.copy() if deals_frame is not None else pd.DataFrame(
        columns=["date", "symbol", "client_name", "side", "quantity", "price", "deal_type"])
    if not normalized_deals.empty:
        required = {"symbol", "client_name", "side", "quantity"}
        if not required.issubset(normalized_deals.columns):
            raise ValueError("deals_frame must be normalized with normalize_deals_report().")
        normalized_deals["symbol"] = normalized_deals["symbol"].astype(str).str.upper().str.strip()
        normalized_deals["side"] = normalized_deals["side"].astype(str).str.upper().str.strip()
        normalized_deals["quantity"] = _number(normalized_deals["quantity"])
        if symbols:
            normalized_deals = normalized_deals[normalized_deals["symbol"].isin(wanted)]
    rows = []
    for symbol, group in d.groupby("symbol"):
        group = group.dropna(subset=["delivery_qty"]).sort_values("date")
        if len(group) < min_rows:
            continue
        recent = group.tail(lookback)
        latest = recent.iloc[-1]
        baseline = group.iloc[:-1].tail(lookback)
        avg_pct = baseline["delivery_pct"].dropna().mean()
        avg_qty = baseline["delivery_qty"].dropna().mean()
        pct = float(latest["delivery_pct"]) if pd.notna(latest["delivery_pct"]) else None
        qty = float(latest["delivery_qty"])
        pct_ratio = (pct / float(avg_pct)) if pct is not None and pd.notna(avg_pct) and avg_pct > 0 else None
        qty_ratio = qty / float(avg_qty) if pd.notna(avg_qty) and avg_qty > 0 else None
        price_change = None
        closes = recent["close"].dropna()
        if len(closes) >= 2 and closes.iloc[0] != 0:
            price_change = float((closes.iloc[-1] / closes.iloc[0] - 1) * 100)
        deal = normalized_deals[normalized_deals["symbol"].eq(symbol)] if not normalized_deals.empty else normalized_deals
        buy_qty = float(deal.loc[deal["side"].eq("BUY"), "quantity"].sum()) if not deal.empty else 0.0
        sell_qty = float(deal.loc[deal["side"].eq("SELL"), "quantity"].sum()) if not deal.empty else 0.0
        net_deal_qty = buy_qty - sell_qty
        buy_clients = int(deal.loc[deal["side"].eq("BUY"), "client_name"].nunique()) if not deal.empty else 0
        score, reasons = 0, []
        if pct_ratio is not None and pct_ratio >= 1.2:
            score += 25
            reasons.append(f"Delivery share is {pct_ratio:.2f}x its prior-period average.")
        if qty_ratio is not None and qty_ratio >= 1.5:
            score += 25
            reasons.append(f"Delivery quantity is {qty_ratio:.2f}x its prior-period average.")
        if price_change is not None and price_change > 0:
            score += 10
            reasons.append(f"Price rose {price_change:.2f}% across the comparison window.")
        if net_deal_qty > 0:
            score += 25
            reasons.append(f"Disclosed bulk/block BUY quantity exceeded SELL quantity by {net_deal_qty:,.0f}.")
        elif net_deal_qty < 0:
            score -= 15
            reasons.append(f"Disclosed bulk/block SELL quantity exceeded BUY quantity by {abs(net_deal_qty):,.0f}.")
        if buy_clients >= 2:
            score += 10
            reasons.append(f"{buy_clients} distinct disclosed clients had BUY entries.")
        score = max(0, min(100, score))
        if score >= 60 and net_deal_qty > 0 and (pct_ratio or 0) >= 1.2:
            label = "MULTI-SOURCE BUYING FOOTPRINT"
        elif score >= 50 and (pct_ratio or 0) >= 1.2 and (qty_ratio or 0) >= 1.5:
            label = "ELEVATED DELIVERY FOOTPRINT"
        elif net_deal_qty < 0:
            label = "DISCLOSED SELLING ACTIVITY"
        else:
            label = "MIXED / LIMITED EVIDENCE"
        rows.append({"symbol":symbol, "score":score, "classification":label,
                     "latest_date":str(latest["date"].date()) if pd.notna(latest["date"]) else None,
                     "delivery_pct":pct, "delivery_pct_vs_avg":pct_ratio,
                     "delivery_qty_vs_avg":qty_ratio, "price_change_pct":price_change,
                     "disclosed_buy_qty":buy_qty, "disclosed_sell_qty":sell_qty,
                     "net_disclosed_qty":net_deal_qty, "buy_client_count":buy_clients,
                     "evidence":"; ".join(reasons) if reasons else "No strong disclosed activity signal."})
    if not rows:
        return pd.DataFrame(columns=["symbol","score","classification","latest_date","delivery_pct",
            "delivery_pct_vs_avg","delivery_qty_vs_avg","price_change_pct","disclosed_buy_qty",
            "disclosed_sell_qty","net_disclosed_qty","buy_client_count","evidence"])
    return pd.DataFrame(rows).sort_values(["score","net_disclosed_qty"], ascending=False).reset_index(drop=True)


def merge_delivery_history(existing: pd.DataFrame | None,
                           incoming: pd.DataFrame) -> pd.DataFrame:
    """Idempotently merge normalized delivery rows by date/symbol/series."""
    cols = ["date","symbol","series","close","traded_qty","delivery_qty","delivery_pct"]
    frames = []
    for frame in (existing, incoming):
        if frame is None or frame.empty:
            continue
        d = frame.copy()
        if not set(cols).issubset(d.columns):
            d = normalize_delivery_report(d)
        d = d[cols].copy()
        d["symbol"] = d["symbol"].astype(str).str.upper().str.strip()
        d["series"] = d["series"].fillna("").astype(str).str.upper().str.strip()
        d["date"] = pd.to_datetime(d["date"], errors="coerce", dayfirst=True)
        for col in ("close","traded_qty","delivery_qty","delivery_pct"):
            d[col] = _number(d[col])
        frames.append(d)
    if not frames:
        return pd.DataFrame(columns=cols)
    merged = pd.concat(frames, ignore_index=True)
    merged = merged.dropna(subset=["date","symbol","delivery_qty"])
    merged = merged[merged["symbol"].ne("")]
    merged = merged.drop_duplicates(["date","symbol","series"], keep="last")
    return merged.sort_values(["date","symbol"]).reset_index(drop=True)

def merge_deal_history(existing: pd.DataFrame | None,
                       incoming: pd.DataFrame) -> pd.DataFrame:
    """Idempotently merge normalized disclosed deals."""
    cols = ["date","symbol","client_name","side","quantity","price","deal_type"]
    frames = []
    for frame in (existing, incoming):
        if frame is None or frame.empty:
            continue
        d = frame.copy()
        if not set(cols).issubset(d.columns):
            raise ValueError("Deal history must use normalized deal columns.")
        d = d[cols].copy()
        d["date"] = pd.to_datetime(d["date"], errors="coerce", dayfirst=True)
        d["symbol"] = d["symbol"].astype(str).str.upper().str.strip()
        d["client_name"] = d["client_name"].astype(str).str.strip()
        d["side"] = d["side"].astype(str).str.upper().str.strip()
        d["deal_type"] = d["deal_type"].astype(str).str.upper().str.strip()
        d["quantity"] = _number(d["quantity"])
        d["price"] = _number(d["price"])
        frames.append(d)
    if not frames:
        return pd.DataFrame(columns=cols)
    merged = pd.concat(frames, ignore_index=True)
    merged = merged.dropna(subset=["date","symbol","quantity"])
    merged = merged[merged["side"].isin(["BUY","SELL"]) & merged["quantity"].gt(0)]
    merged = merged.drop_duplicates(["date","symbol","client_name","side","quantity","price","deal_type"], keep="last")
    return merged.sort_values(["date","symbol","client_name"]).reset_index(drop=True)

def track_accumulation_persistence(delivery_frame: pd.DataFrame,
                                   symbols: list[str] | None = None,
                                   lookback: int = 20,
                                   min_rows: int = 8) -> pd.DataFrame:
    """Measure repeated elevated-delivery sessions; not a claim of institutional ownership."""
    if lookback < 5 or min_rows < 5:
        raise ValueError("lookback and min_rows must be >= 5.")
    d = normalize_delivery_report(delivery_frame)
    if symbols:
        wanted = {str(x).strip().upper() for x in symbols if str(x).strip()}
        d = d[d["symbol"].isin(wanted)]
    if d["series"].ne("").any():
        d = d[d["series"].isin(["EQ",""])].copy()
    rows = []
    for symbol, group in d.groupby("symbol"):
        group = group.dropna(subset=["date","delivery_qty"]).sort_values("date")
        group = group.drop_duplicates(["date"], keep="last")
        if len(group) < min_rows:
            continue
        recent = group.tail(lookback).copy()
        prior = group.iloc[:-len(recent)]
        # Compare each session to the preceding rolling median, excluding itself.
        baseline_pct = group["delivery_pct"].shift(1).rolling(lookback, min_periods=5).median()
        baseline_qty = group["delivery_qty"].shift(1).rolling(lookback, min_periods=5).median()
        recent_idx = recent.index
        pct_ref = baseline_pct.loc[recent_idx]
        qty_ref = baseline_qty.loc[recent_idx]
        pct_ratio = recent["delivery_pct"].div(pct_ref.where(pct_ref > 0))
        qty_ratio = recent["delivery_qty"].div(qty_ref.where(qty_ref > 0))
        elevated = (pct_ratio >= 1.2) & (qty_ratio >= 1.25)
        up_days = elevated & (recent["close"].diff() > 0)
        elevated_n = int(elevated.fillna(False).sum())
        positive_n = int(up_days.fillna(False).sum())
        valid_n = int((pct_ratio.notna() & qty_ratio.notna()).sum())
        pct_recent = recent["delivery_pct"].tail(5).mean()
        pct_prior = group.iloc[:-5]["delivery_pct"].tail(5).mean() if len(group) >= 10 else float("nan")
        trend = float(pct_recent - pct_prior) if pd.notna(pct_recent) and pd.notna(pct_prior) else None
        persistence = round(100 * elevated_n / valid_n) if valid_n else 0
        if elevated_n >= 4 and positive_n >= 2 and trend is not None and trend > 0:
            label = "REPEATED ELEVATED DELIVERY"
        elif elevated_n >= 4:
            label = "PERSISTENT HIGH DELIVERY"
        elif elevated_n >= 2:
            label = "OCCASIONAL HIGH DELIVERY"
        else:
            label = "NO PERSISTENT DELIVERY PATTERN"
        rows.append({"symbol":symbol, "observations":int(len(recent)),
                     "valid_baseline_days":valid_n, "elevated_delivery_days":elevated_n,
                     "positive_price_elevated_days":positive_n,
                     "elevated_delivery_frequency_pct":persistence,
                     "delivery_pct_5d_change_vs_prior5d":trend,
                     "latest_delivery_pct":float(recent["delivery_pct"].iloc[-1]) if pd.notna(recent["delivery_pct"].iloc[-1]) else None,
                     "latest_date":str(recent["date"].iloc[-1].date()),
                     "persistence_label":label})
    if not rows:
        return pd.DataFrame(columns=["symbol","observations","valid_baseline_days","elevated_delivery_days",
            "positive_price_elevated_days","elevated_delivery_frequency_pct",
            "delivery_pct_5d_change_vs_prior5d","latest_delivery_pct","latest_date","persistence_label"])
    return pd.DataFrame(rows).sort_values(["elevated_delivery_days","positive_price_elevated_days"],
                                           ascending=False).reset_index(drop=True)


def scan_smart_accumulation(delivery_frame: pd.DataFrame,
                            deals_frame: pd.DataFrame | None = None,
                            symbols: list[str] | None = None,
                            lookback: int = 20,
                            min_rows: int = 8) -> pd.DataFrame:
    """Rank repeat delivery and disclosed-deal evidence; never infer hidden ownership."""
    base = scan_institutional_universe(delivery_frame, deals_frame, symbols=symbols,
                                       lookback=lookback, min_rows=max(5, min_rows))
    if base.empty:
        return base
    persistence = track_accumulation_persistence(delivery_frame, symbols=symbols,
                                                  lookback=lookback, min_rows=min_rows)
    if persistence.empty:
        base["elevated_delivery_days"] = 0
        base["elevated_delivery_frequency_pct"] = 0.0
        base["persistence_label"] = "INSUFFICIENT HISTORY"
    else:
        keep = [c for c in ("symbol", "elevated_delivery_days", "elevated_delivery_frequency_pct",
                             "positive_price_elevated_days", "persistence_label") if c in persistence]
        base = base.merge(persistence[keep], on="symbol", how="left")
        base["elevated_delivery_days"] = base["elevated_delivery_days"].fillna(0).astype(int)
        base["elevated_delivery_frequency_pct"] = base["elevated_delivery_frequency_pct"].fillna(0.0)
        base["persistence_label"] = base["persistence_label"].fillna("INSUFFICIENT HISTORY")
    # Persistence is an additional capped evidence component, not a probability.
    base["persistence_points"] = (base["elevated_delivery_frequency_pct"] / 100 * 20).clip(0, 20)
    base["smart_evidence_score"] = (base["score"] + base["persistence_points"]).clip(0, 100).round(1)
    base["research_tier"] = "LIMITED / MIXED EVIDENCE"
    strong = (base["smart_evidence_score"] >= 65) & base["persistence_label"].isin(
        ["REPEATED ELEVATED DELIVERY", "PERSISTENT HIGH DELIVERY"])
    developing = (base["smart_evidence_score"] >= 40) | base["persistence_label"].eq("OCCASIONAL HIGH DELIVERY")
    base.loc[developing, "research_tier"] = "DEVELOPING FOOTPRINT"
    base.loc[strong, "research_tier"] = "REPEATED FOOTPRINT — REVIEW"
    base["interpretation"] = "Proxy evidence only; verify price, liquidity, disclosures and source dates."
    return base.sort_values(["smart_evidence_score", "net_disclosed_qty"],
                            ascending=[False, False]).reset_index(drop=True)
