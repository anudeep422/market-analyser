"""Susthira Market Analyser — Indian stock market analysis dashboard.

Run locally:  streamlit run app.py
"""

from __future__ import annotations

import hashlib
import json
import io
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import importlib

import analysis as A
import data as D
import paytm as PM
import signals as S
import pro as PRO
import intraday as I
import riskmgr as RM
import store as STORE
import momentum as MOM
import scanner as SC
import balanced_intraday as BI
import intraday_risk as IR
import liquidity_trap as LTR
import public_mode as PUB
import srt as SRT
import srt_simple as SS
import day_range as DR
import learn as LEARN
import india_pulse as IP
import decision as DC
import mprx_execution as MPRX
import mprx_signal_export as MPRXEXP
import mprx_journal as MPRXJ
import mprx_backtest as MPRXBT
import mprx_yahoo as MPRXY
import mprx_data_quality as MPRXQ
import institutional_reports as MPRXR
import nse_reports as NSER
import fii_dii_flows as FII

# Streamlit Cloud keeps imported modules in memory between code updates.
# Reload each of our own modules the first time this process sees it and
# whenever its file changes, so a new app.py never runs against old code.
_MODS = (A, D, PM, S, PRO, I, RM, STORE, MOM, SC, BI, IR, LTR, SRT, LEARN, IP, DC, MPRX, MPRXEXP, MPRXJ, MPRXBT, MPRXY, MPRXQ, MPRXR, NSER, FII)
_fresh = []
for _m in _MODS:
    try:
        _mt = Path(_m.__file__).stat().st_mtime
        if getattr(_m, "_loaded_mtime", None) != _mt:
            _m = importlib.reload(_m)
            _m._loaded_mtime = _mt
    except Exception:
        pass
    _fresh.append(importlib.import_module(_m.__name__))
A, D, PM, S, PRO, I, RM, STORE, MOM, SC, BI, IR, LTR, SRT, LEARN, IP, DC, MPRX, MPRXEXP, MPRXJ, MPRXBT, MPRXY, MPRXQ, MPRXR, NSER, FII = _fresh
if PUB.PUBLIC and not getattr(A.technical_signal, "_public", False):
    _ts = A.technical_signal

    def _public_signal(df):
        out = dict(_ts(df))
        out["label"] = PUB.say(out.get("label", ""))
        return out
    _public_signal._public = True
    A.technical_signal = _public_signal

st.set_page_config(page_title="Indian Market Analyser", page_icon="📈", layout="wide")

UP, DOWN, NEUTRAL = "#16a34a", "#dc2626", "#64748b"


# Global dashboard styling
st.markdown("""
<style>
    .stApp { background: #f5f7fb; }
    [data-testid="stHeader"] { background: rgba(245,247,251,.88); }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #101b33 0%, #172746 100%);
    }
    [data-testid="stSidebar"] * { color: #e8eefb; }
    [data-testid="stSidebar"] [data-testid="stRadio"] label {
        padding: .42rem .55rem; border-radius: .55rem;
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
        background: rgba(255,255,255,.09);
    }
    [data-testid="stMainBlockContainer"] {
        padding-top: 1.35rem; padding-bottom: 3rem; max-width: 1500px;
    }
    [data-testid="stMetric"] {
        background: #ffffff; border: 1px solid #e5eaf2;
        padding: .85rem 1rem; border-radius: 14px;
        box-shadow: 0 2px 8px rgba(20,35,65,.04);
    }
    [data-testid="stMetricLabel"] p { color: #64748b; font-weight: 600; }
    [data-testid="stPlotlyChart"], [data-testid="stDataFrame"],
    [data-testid="stTabs"] {
        border-radius: 12px;
    }
    div[data-testid="stAlert"] { border-radius: 12px; }
    .dashboard-hero {
        background: linear-gradient(115deg, #14213d 0%, #1d3b68 58%, #2563a6 100%);
        color: white; padding: 1.15rem 1.4rem; border-radius: 18px;
        margin: 0 0 1.15rem 0; box-shadow: 0 8px 24px rgba(20,40,80,.12);
    }
    .dashboard-hero h2 { color: white; margin: 0; font-size: 1.45rem; }
    .dashboard-hero p { color: #d8e5f7; margin: .3rem 0 0 0; font-size: .9rem; }
    .status-chip {
        display: inline-block; padding: .28rem .65rem; border-radius: 99px;
        background: rgba(255,255,255,.14); color: #f8fbff;
        font-size: .76rem; font-weight: 600; margin-top: .7rem;
    }
    h1, h2, h3 { letter-spacing: -.025em; }
    .stButton > button, .stDownloadButton > button {
        border-radius: 10px; font-weight: 600;
    }
    @media (max-width: 700px) {
        [data-testid="stMainBlockContainer"] { padding: .8rem .75rem 2rem; }
        .dashboard-hero { padding: 1rem; }
    }
</style>
""", unsafe_allow_html=True)



# ----------------------------------------------------------------- helpers

def demo_frame(ticker: str, days: int = 500) -> pd.DataFrame:
    seed = int(hashlib.md5(ticker.encode()).hexdigest()[:6], 16)
    start = 200 + seed % 3000
    return A.sample_data(days=days, start=float(start), seed=seed)


def get_history(ticker: str, period: str = "2y") -> pd.DataFrame:
    if st.session_state.get("demo"):
        return demo_frame(ticker)
    df = D.history(ticker, period)
    if PM.connected():
        df = PM.apply_quote(df, PM.quotes([ticker]).get(ticker))
    return df


def get_many(tickers: list[str], period: str = "1y") -> dict[str, pd.DataFrame]:
    if st.session_state.get("demo"):
        return {t: demo_frame(t) for t in tickers}
    frames = D.history_many(tuple(tickers), period)
    if PM.connected():
        live = PM.quotes(list(tickers))
        frames = {t: PM.apply_quote(df, live.get(t)) for t, df in frames.items()}
    return frames


def fmt(v, nd=2, prefix="", suffix=""):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return "—"
    if isinstance(v, (int, float)):
        return f"{prefix}{v:,.{nd}f}{suffix}"
    return str(v)


def signal_color(label: str) -> str:
    return UP if ("Buy" in label or "ullish" in label) else DOWN if ("Sell" in label or "earish" in label) else NEUTRAL


def gauge(score: int, label: str) -> go.Figure:
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=score,
        number={"suffix": "", "font": {"size": 36}},
        title={"text": label, "font": {"size": 18, "color": signal_color(label)}},
        gauge={
            "axis": {"range": [-100, 100], "tickvals": [-100, -50, 0, 50, 100]},
            "bar": {"color": signal_color(label), "thickness": 0.3},
            "steps": [
                {"range": [-100, -50], "color": "#fecaca"},
                {"range": [-50, -15], "color": "#fee2e2"},
                {"range": [-15, 15], "color": "#f1f5f9"},
                {"range": [15, 50], "color": "#dcfce7"},
                {"range": [50, 100], "color": "#bbf7d0"},
            ],
        },
    ))
    fig.update_layout(height=230, margin=dict(l=20, r=20, t=50, b=10))
    return fig


def price_chart(d: pd.DataFrame, levels: dict | None, show: set[str], bars: int) -> go.Figure:
    d = d.tail(bars)
    fig = make_subplots(rows=4, cols=1, shared_xaxes=True, vertical_spacing=0.03,
                        row_heights=[0.55, 0.13, 0.16, 0.16])
    fig.add_trace(go.Candlestick(x=d.index, open=d["Open"], high=d["High"],
                                 low=d["Low"], close=d["Close"], name="Price",
                                 increasing_line_color=UP, decreasing_line_color=DOWN),
                  row=1, col=1)
    ma_colors = {"SMA20": "#f59e0b", "SMA50": "#2563eb", "SMA200": "#7c3aed"}
    for col, color in ma_colors.items():
        if col in show:
            fig.add_trace(go.Scatter(x=d.index, y=d[col], name=col,
                                     line=dict(color=color, width=1.4)), row=1, col=1)
    if "Bollinger" in show:
        for col in ("BB_Upper", "BB_Lower"):
            fig.add_trace(go.Scatter(x=d.index, y=d[col], name=col, showlegend=False,
                                     line=dict(color="#94a3b8", width=1, dash="dot")),
                          row=1, col=1)
    if levels and "Pivot levels" in show:
        for k, v in levels.items():
            color = DOWN if k.startswith("R") else UP if k.startswith("S") else "#0f172a"
            fig.add_hline(y=v, line=dict(color=color, width=1, dash="dash"),
                          annotation_text=f"{k} {v:,.1f}", annotation_position="right",
                          row=1, col=1)

    vol_colors = [UP if c >= o else DOWN for o, c in zip(d["Open"], d["Close"])]
    fig.add_trace(go.Bar(x=d.index, y=d["Volume"], marker_color=vol_colors,
                         name="Volume", showlegend=False), row=2, col=1)

    fig.add_trace(go.Scatter(x=d.index, y=d["RSI"], name="RSI",
                             line=dict(color="#0ea5e9", width=1.4)), row=3, col=1)
    for y, c in ((70, DOWN), (30, UP)):
        fig.add_hline(y=y, line=dict(color=c, width=1, dash="dot"), row=3, col=1)

    hist_colors = [UP if h >= 0 else DOWN for h in d["Hist"].fillna(0)]
    fig.add_trace(go.Bar(x=d.index, y=d["Hist"], marker_color=hist_colors,
                         name="MACD hist", showlegend=False), row=4, col=1)
    fig.add_trace(go.Scatter(x=d.index, y=d["MACD"], name="MACD",
                             line=dict(color="#2563eb", width=1.2)), row=4, col=1)
    fig.add_trace(go.Scatter(x=d.index, y=d["Signal"], name="Signal",
                             line=dict(color="#f97316", width=1.2)), row=4, col=1)

    fig.update_layout(height=820, xaxis_rangeslider_visible=False,
                      margin=dict(l=10, r=90, t=10, b=10),
                      legend=dict(orientation="h", y=1.02, x=0))
    fig.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"])])
    for i, t in enumerate(["Price (₹)", "Volume", "RSI", "MACD"], start=1):
        fig.update_yaxes(title_text=t, row=i, col=1)
    fig.update_yaxes(range=[0, 100], row=3, col=1)
    return fig


# ----------------------------------------------------------------- sidebar

st.sidebar.title("📈 Market Analyser")
st.sidebar.caption("NSE · BSE · INTRADAY & DELIVERY RESEARCH")

# --- Paytm Money live prices
_login = PM.handle_redirect() if PM.configured() else None
if _login:
    (st.sidebar.success if _login[0] else st.sidebar.error)(_login[1])
if PM.configured():
    if PM.connected():
        st.sidebar.markdown("🟢 **Paytm live prices: on**")
        if st.sidebar.button("Log out of Paytm"):
            PM.logout()
            st.rerun()
    else:
        st.sidebar.link_button("🔑 Login to Paytm Money (live prices)", PM.login_url(),
                               help="Needed once a day. Without it, prices come from "
                                    "Yahoo and can be ~15 min delayed.")

quick = st.sidebar.text_input("🔍 Analyse a stock", placeholder="e.g. INFY, RELIANCE")
if quick.strip() and quick != st.session_state.get("_last_quick"):
    st.session_state["_last_quick"] = quick
    st.session_state["symbol"] = quick.strip().upper()
    st.session_state["page"] = "Stock analysis"
page = st.sidebar.radio("Go to", format_func=PUB.page_label, options=["☀️ Morning briefing", *([] if PUB.PUBLIC else ["🔎 Check now"]), "🌇 Day review", "📅 Weekly report", "Market overview", "🚦 One-stock check", "📚 Learn", "Stock analysis", "📈 Momentum portfolio", "🛡️ Risk Manager", "⭐ Pro signals", "⏱️ Intraday levels", "🧭 SRT regime", "⚖️ Balanced intraday", "🧪 Strategy lab", "Buy / Sell signals", "Screener", "🏦 Institutional footprint"], key="page")
if PUB.PUBLIC:
    st.sidebar.info(PUB.NOTICE)
st.sidebar.toggle("Demo data (offline)", key="demo",
                  help="Use generated sample prices when live data is unavailable.")
st.sidebar.caption(("Data: Yahoo Finance history + Paytm Money live price. "
                    if PM.connected() else "Data: Yahoo Finance (may be delayed ~15 min). ") +
                   "For education only — not investment advice.")


# ------------------------------------------------------------ market overview

def page_overview():
    from datetime import datetime
    from zoneinfo import ZoneInfo

    now = datetime.now(ZoneInfo("Asia/Kolkata"))
    st.title("🇮🇳 Indian Market Overview")
    st.caption(
        f"Market snapshot · {now:%A, %d %b %Y} · Updated on page load at {now:%H:%M} IST. "
        "Daily market data may be delayed; this is not an exchange live ticker."
    )

    # Index cards
    st.markdown("### Major indices")
    index_cols = st.columns(len(D.INDICES))
    index_frames = {}
    for col, (name, ticker) in zip(index_cols, D.INDICES.items()):
        try:
            frame = get_history(ticker, "1y")
            index_frames[name] = frame
            if frame.empty or len(frame) < 2:
                col.metric(name, "Unavailable")
                continue
            last_close = float(frame["Close"].iloc[-1])
            prev_close = float(frame["Close"].iloc[-2])
            change = (last_close / prev_close - 1) * 100 if prev_close else 0.0
            col.metric(name, f"{last_close:,.2f}", f"{change:+.2f}%",
                       delta_color="normal")
            if name != "INDIA VIX" and len(frame) >= 30:
                sig = A.technical_signal(frame)
                col.caption(sig["label"])
        except Exception:
            col.metric(name, "Unavailable")

    nifty = index_frames.get("NIFTY 50", pd.DataFrame())
    if not nifty.empty and len(nifty) > 2:
        chart_col, breadth_col = st.columns([1.65, 1])
        with chart_col:
            st.markdown("### NIFTY 50 trend")
            chart_data = nifty.tail(90)
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=chart_data.index, y=chart_data["Close"], name="NIFTY 50",
                mode="lines", line=dict(color="#2563eb", width=2),
                fill="tozeroy", fillcolor="rgba(37,99,235,.08)"
            ))
            fig.update_layout(
                height=300, margin=dict(l=10, r=10, t=15, b=10),
                yaxis_title="Index value", xaxis_title="",
                hovermode="x unified"
            )
            fig.update_xaxes(showgrid=False)
            fig.update_yaxes(gridcolor="rgba(148,163,184,.18)")
            st.plotly_chart(fig, width="stretch")
        with breadth_col:
            st.markdown("### Market breadth")
            st.caption("NIFTY 50 constituents with available daily data")
            with st.spinner("Calculating constituent breadth…"):
                market_table = build_table(D.UNIVERSES["NIFTY 50"])
            if market_table.empty:
                st.info("Constituent data is unavailable.")
            else:
                advances = int((market_table["Change %"] > 0).sum())
                declines = int((market_table["Change %"] < 0).sum())
                unchanged = int((market_table["Change %"] == 0).sum())
                above_200 = int((market_table["vs 200DMA %"] > 0).sum())
                total = int(len(market_table))
                b1, b2, b3 = st.columns(3)
                b1.metric("Advancing", advances)
                b2.metric("Declining", declines)
                b3.metric("Unchanged", unchanged)
                breadth_fig = go.Figure(go.Pie(
                    labels=["Advancing", "Declining", "Unchanged"],
                    values=[advances, declines, unchanged],
                    hole=.68,
                    marker=dict(colors=[UP, DOWN, "#94a3b8"]),
                    textinfo="label+value",
                    sort=False
                ))
                breadth_fig.update_layout(
                    height=245, margin=dict(l=5, r=5, t=5, b=5),
                    showlegend=False, annotations=[dict(
                        text=f"{total}<br><span style='font-size:11px'>stocks</span>",
                        x=.5, y=.5, showarrow=False, font=dict(size=21)
                    )]
                )
                st.plotly_chart(breadth_fig, width="stretch")
                st.metric("Above 200-day average", f"{above_200} / {total}",
                          f"{above_200 / total * 100:.1f}% of covered stocks" if total else None,
                          delta_color="off")
                st.progress(above_200 / total if total else 0.0)
    else:
        market_table = pd.DataFrame()
        st.info("NIFTY history is not available for the trend and breadth panels.")

    if "market_table" not in locals() or market_table.empty:
        with st.spinner("Loading NIFTY 50 constituents…"):
            market_table = build_table(D.UNIVERSES["NIFTY 50"])

    if market_table.empty:
        st.warning("No constituent data returned. Check your connection or switch on Demo data.")
        return

    st.markdown("### Top movers")
    gain_col, loss_col = st.columns(2)
    mover_cols = [c for c in ["Close", "Change %", "RSI", "Signal"] if c in market_table.columns]
    with gain_col:
        st.markdown("**🟢 Top gainers**")
        st.dataframe(style(market_table.nlargest(8, "Change %")[mover_cols]),
                     width="stretch")
    with loss_col:
        st.markdown("**🔴 Top losers**")
        st.dataframe(style(market_table.nsmallest(8, "Change %")[mover_cols]),
                     width="stretch")

    st.markdown("### Sector watchlist strength")
    st.caption("Median daily change across representative stocks in this app's sector lists; these are watchlist proxies, not official sector-index returns.")
    sector_rows = []
    for sector in ("IT", "Banks", "Pharma", "Auto", "FMCG"):
        members = [s for s in D.UNIVERSES.get(sector, []) if s in market_table.index]
        if not members:
            continue
        sector_data = market_table.loc[members]
        changes = pd.to_numeric(sector_data["Change %"], errors="coerce").dropna()
        if changes.empty:
            continue
        sector_rows.append({
            "Sector watchlist": sector,
            "Median change %": float(changes.median()),
            "Advancing %": float((changes > 0).mean() * 100),
            "Stocks covered": int(len(changes))
        })
    if sector_rows:
        sectors = pd.DataFrame(sector_rows).sort_values("Median change %", ascending=True)
        sector_fig = go.Figure(go.Bar(
            x=sectors["Median change %"], y=sectors["Sector watchlist"],
            orientation="h",
            marker_color=[UP if value >= 0 else DOWN for value in sectors["Median change %"]],
            text=sectors["Median change %"].map(lambda value: f"{value:+.2f}%"),
            textposition="outside"
        ))
        sector_fig.update_layout(
            height=300, margin=dict(l=10, r=55, t=10, b=10),
            xaxis_title="Median daily change (%)"
        )
        st.plotly_chart(sector_fig, width="stretch")
    else:
        st.info("No overlapping sector constituents are available in the current data.")

    st.markdown("### Custom watchlist")
    watch_universe = st.selectbox(
        "Choose a watchlist",
        ["NIFTY 50", "IT", "Banks", "Pharma", "Auto", "FMCG", "Custom"],
        key="overview_watchlist"
    )
    if watch_universe == "Custom":
        watch_text = st.text_input(
            "NSE symbols separated by commas",
            "INFY, TCS, RELIANCE, HDFCBANK, ADANIENT",
            key="overview_custom_symbols"
        )
        watch_symbols = list(dict.fromkeys(
            symbol.strip().upper() for symbol in watch_text.split(",") if symbol.strip()
        ))
    else:
        watch_symbols = D.UNIVERSES.get(watch_universe, D.UNIVERSES["NIFTY 50"])

    if watch_universe == "NIFTY 50":
        watch_table = market_table
    elif watch_symbols:
        with st.spinner(f"Loading {len(watch_symbols)} watchlist stocks…"):
            watch_table = build_table(watch_symbols)
    else:
        watch_table = pd.DataFrame()

    if watch_table.empty:
        st.info("No watchlist data available. Check the symbols and try again.")
    else:
        watch_display = [c for c in [
            "Close", "Change %", "RSI", "vs 50DMA %", "vs 200DMA %",
            "Score", "Signal", "setup"
        ] if c in watch_table.columns]
        sort_col = "Score" if "Score" in watch_table.columns else "Change %"
        st.dataframe(
            style(watch_table.sort_values(sort_col, ascending=False)[watch_display]),
            width="stretch"
        )
        st.download_button(
            "Download watchlist CSV",
            watch_table.reset_index().to_csv(index=False).encode("utf-8"),
            file_name=f"{watch_universe.lower().replace(' ', '_')}_market_watchlist.csv",
            mime="text/csv"
        )

    st.caption(
        "Data note: index and constituent values are based on the configured history provider. "
        "Paytm Money live quote overlay applies where configured; Yahoo history can be delayed. "
        "Verify quotes, liquidity and exchange status with your broker before trading."
    )


# ------------------------------------------------------------- stock analysis

def page_stock():
    c1, c2, c3 = st.columns([2, 1, 1])
    symbol = c1.text_input("NSE/BSE symbol", value=st.session_state.get("symbol", "INFY"),
                           help="e.g. INFY, RELIANCE, HDFCBANK, M&M, BAJAJ-AUTO").strip().upper()
    exchange = c2.selectbox("Exchange", ["NSE", "BSE"])
    period = c3.selectbox("History", ["6mo", "1y", "2y", "5y"], index=2)
    if not symbol:
        return
    st.session_state["symbol"] = symbol
    ticker = D.to_yahoo(symbol, exchange)

    with st.spinner(f"Loading {ticker}…"):
        raw = get_history(ticker, period)
    if raw.empty or len(raw) < 30:
        st.error(f"No data for **{ticker}**. Check the symbol (use the NSE code, "
                 "e.g. INFY not Infosys), or switch on demo data.")
        return

    d = A.add_indicators(raw)
    last, prev = d.iloc[-1], d.iloc[-2]
    fund = {} if st.session_state.get("demo") else D.fundamentals(ticker)
    name = fund.get("Name") or symbol

    st.title(name)
    st.caption(f"{ticker} · last bar {d.index[-1]:%d %b %Y}"
               + (f" · {fund['Sector']} / {fund['Industry']}" if fund.get("Sector") else ""))

    m = st.columns([1, 1.2, 1.2, 0.8, 0.9])
    m[0].metric("Close", fmt(last["Close"], prefix="₹"),
                f"{(last['Close'] / prev['Close'] - 1) * 100:+.2f}%")
    m[1].metric("Day range", f"{last['Low']:,.0f}–{last['High']:,.0f}")
    year = d.tail(252)
    hi, lo = year["High"].max(), year["Low"].min()
    m[2].metric("52W range", f"{lo:,.0f}–{hi:,.0f}",
                f"{(last['Close'] / hi - 1) * 100:.1f}% from high", delta_color="off")
    m[3].metric("RSI (14)", fmt(last["RSI"], 1))
    m[4].metric("ATR (14)", fmt(last["ATR"], 1, prefix="₹"),
                f"{last['ATR'] / last['Close'] * 100:.1f}% daily move", delta_color="off")

    tab_report, tab_levels, tab_chart, tab_tech, tab_fund = st.tabs(
        ["📝 Full analysis", "🎯 Support & resistance", "📊 Chart",
         "🧭 Technical signal", "🏢 Fundamentals"])

    # --- written report
    with tab_report:
        rep = A.stock_report(d, fund, name=symbol)
        color = signal_color("Buy" if rep["tech_view"] == "bullish"
                             else "Sell" if rep["tech_view"] == "bearish" else "Neutral")
        st.markdown(f"<div style='border-left:6px solid {color};padding:10px 16px;"
                    f"background:rgba(100,116,139,.08);border-radius:6px'>"
                    f"<div style='font-size:13px;opacity:.7'>VERDICT</div>"
                    f"<div style='font-size:26px;font-weight:700;color:{color}'>{rep['verdict']}</div>"
                    f"<div>{rep['headline']}</div></div>", unsafe_allow_html=True)
        st.write("")
        perf = A.returns(d)
        pc = st.columns(len(perf))
        for col, (k, v) in zip(pc, perf.items()):
            col.metric(k, fmt(v, 1, suffix="%"))
        for title, lines in rep["sections"]:
            st.markdown(f"#### {title}")
            for line in lines:
                st.markdown(f"- {line}")
        st.markdown("#### What to watch")
        for line in rep["watch"]:
            st.markdown(f"- {line}")
        report_md = (f"# {name} ({ticker}) — analysis {d.index[-1]:%d %b %Y}\n\n"
                     f"**Verdict: {rep['verdict']}** — {rep['headline']}\n\n"
                     + "\n".join(f"## {t}\n" + "\n".join(f"- {x}" for x in ls) + "\n"
                                  for t, ls in rep["sections"])
                     + "\n## What to watch\n" + "\n".join(f"- {x}" for x in rep["watch"])
                     + "\n\n_For learning only. Not investment advice._\n")
        st.download_button("Download report", report_md.encode(),
                           f"{symbol}_analysis.md", "text/markdown")

    # --- levels
    with tab_levels:
        method = st.radio("Pivot method", ["classic", "fibonacci", "camarilla"],
                          horizontal=True)
        lv = A.pivot_levels(float(last["High"]), float(last["Low"]), float(last["Close"]), method)
        st.markdown(f"Levels for the **next session**, from the {d.index[-1]:%d %b} "
                    f"high/low/close.")
        close = float(last["Close"])
        rows = [{"Level": k, "Price (₹)": round(v, 2),
                 "Distance": f"{(v / close - 1) * 100:+.2f}%"} for k, v in lv.items()]
        lc, rc = st.columns([1, 1])
        lc.dataframe(pd.DataFrame(rows).set_index("Level"), width="stretch")

        p = lv["Pivot"]
        bias = ("above the pivot — slight bullish bias; first target R1"
                if close > p else "below the pivot — slight bearish bias; watch S1")
        rc.info(f"Last close ₹{close:,.2f} is {bias}.\n\n"
                f"• Break above **R1 ₹{lv['R1']:,.1f}** → next R2 ₹{lv['R2']:,.1f}\n\n"
                f"• Break below **S1 ₹{lv['S1']:,.1f}** → next S2 ₹{lv['S2']:,.1f}")

        st.markdown("**Swing-based zones** (from recent highs/lows — useful for swing trades)")
        sw = A.swing_levels(raw)
        z1, z2 = st.columns(2)
        z1.markdown("Resistance zones")
        z1.dataframe(pd.DataFrame(
            [{"Price (₹)": round(x, 1), "Touches": n,
              "Distance": f"{(x / close - 1) * 100:+.1f}%"} for x, n in sw["resistance"]]),
            hide_index=True, width="stretch")
        z2.markdown("Support zones")
        z2.dataframe(pd.DataFrame(
            [{"Price (₹)": round(x, 1), "Touches": n,
              "Distance": f"{(x / close - 1) * 100:+.1f}%"} for x, n in sw["support"]]),
            hide_index=True, width="stretch")
        st.caption("Pivots suit intraday trading; use a stop-loss. "
                   "Levels are guides, not guarantees.")

    # --- chart
    with tab_chart:
        opts = st.multiselect("Overlays",
                              ["SMA20", "SMA50", "SMA200", "Bollinger", "Pivot levels"],
                              default=["SMA50", "SMA200", "Pivot levels"])
        bars = st.slider("Bars shown", 60, len(d), min(250, len(d)))
        lv_classic = A.pivot_levels(float(last["High"]), float(last["Low"]), float(last["Close"]))
        st.plotly_chart(price_chart(d, lv_classic, set(opts), bars), width="stretch")

    # --- technical signal
    with tab_tech:
        sig = A.technical_signal(d)
        g, r = st.columns([1, 1.4])
        g.plotly_chart(gauge(sig["score"], sig["label"]), width="stretch")
        r.markdown("**Why**")
        for v, reason in sig["reasons"]:
            icon = "🟢" if v > 0 else "🔴" if v < 0 else "⚪"
            r.markdown(f"{icon} {reason}")
        st.markdown("**Indicator values**")
        vals = {
            "SMA 20": last["SMA20"], "SMA 50": last["SMA50"], "SMA 200": last["SMA200"],
            "EMA 20": last["EMA20"], "RSI 14": last["RSI"], "MACD": last["MACD"],
            "MACD signal": last["Signal"], "Bollinger upper": last["BB_Upper"],
            "Bollinger lower": last["BB_Lower"], "ATR 14": last["ATR"],
            "Volume vs 20-day avg": (last["Volume"] / last["VolAvg20"])
            if last["VolAvg20"] else None,
        }
        st.dataframe(pd.DataFrame({"Value": {k: fmt(v) for k, v in vals.items()}}),
                     width="stretch")
        st.caption("The score averages simple rule votes (moving averages, RSI, MACD, "
                   "Bollinger). It describes the trend; it does not predict it.")

    # --- fundamentals
    with tab_fund:
        if st.session_state.get("demo"):
            st.info("Fundamentals need live data — switch off demo mode.")
        elif not fund:
            st.warning("Yahoo returned no fundamentals for this symbol.")
        else:
            keys = ["Market cap (₹ Cr)", "P/E (TTM)", "Forward P/E", "P/B", "EPS (TTM, ₹)",
                    "Book value (₹)", "ROE %", "Debt / Equity", "Dividend yield %",
                    "Profit margin %", "Revenue growth %", "Beta"]
            fc = st.columns(4)
            for i, k in enumerate(keys):
                fc[i % 4].metric(k, fmt(fund.get(k), 0 if "cap" in k else 2))
            notes = []
            pe, roe, de = fund.get("P/E (TTM)"), fund.get("ROE %"), fund.get("Debt / Equity")
            if pe:
                notes.append(f"P/E {pe:.1f}: " + ("low — value zone, check why"
                             if pe < 15 else "moderate" if pe < 30 else "high — priced for growth"))
            if roe:
                notes.append(f"ROE {roe:.1f}%: " + ("strong" if roe > 18
                             else "average" if roe > 10 else "weak"))
            if de is not None:
                notes.append(f"Debt/Equity {de:.0f}%: " + ("low debt" if de < 50
                             else "moderate debt" if de < 150 else "high debt"))
            if notes:
                st.markdown("**Quick read:** " + " · ".join(notes))
            if fund.get("About"):
                with st.expander("About the company"):
                    st.write(fund["About"])
            st.caption("Yahoo's fundamentals for Indian stocks can be incomplete or "
                       "out of date — confirm on NSE, Screener.in or the annual report.")


# -------------------------------------------------------------------- screener

def build_table(symbols: list[str]) -> pd.DataFrame:
    tickers = [D.to_yahoo(s) for s in symbols]
    frames = get_many(tickers)
    benchmark = get_history("^NSEI", "1y")
    rows = []
    for sym, t in zip(symbols, tickers):
        df = frames.get(t, pd.DataFrame())
        if df.empty or len(df) < 30:
            continue
        try:
            rows.append({"Symbol": sym, **A.snapshot(df), **SC.scan_metrics(df, benchmark)})
        except Exception:
            continue
    return pd.DataFrame(rows).set_index("Symbol") if rows else pd.DataFrame()


def style(df: pd.DataFrame):
    def color(v):
        if isinstance(v, (int, float)) and not pd.isna(v):
            return f"color: {UP if v > 0 else DOWN if v < 0 else NEUTRAL}"
        if isinstance(v, str):
            return f"color: {signal_color(v)}; font-weight: 600"
        return ""
    cols = [c for c in ["Change %", "vs 50DMA %", "vs 200DMA %", "Score", "Signal"]
            if c in df.columns]
    return df.style.format(precision=2, na_rep="—").map(color, subset=cols)



def page_institutional_footprint():
    st.title("🏦 Institutional footprint")
    st.caption("Cash-market research using uploaded NSE delivery-position, bulk-deal and block-deal reports. These are disclosed/daily data, not a live institutional order feed.")
    symbol = st.text_input("NSE symbol", value=st.session_state.get("symbol", "INFY"), key="institutional_symbol").strip().upper()
    with st.expander("Automatic NSE report import", expanded=False):
        st.caption("Fetches the latest NSE full bhavcopy with delivery data, bulk deals and block deals. NSE may publish no deal rows on some sessions.")
        if st.button("Fetch latest NSE reports now", key="fetch_latest_nse_institutional"):
            try:
                with st.spinner("Connecting to NSE daily reports…"):
                    fetched = NSER.fetch_latest_reports()
                    st.session_state["_inst_fetched_delivery"] = MPRXR.normalize_delivery_report(fetched["delivery"]) if not fetched["delivery"].empty else pd.DataFrame()
                    fetched_deals = []
                    if not fetched["bulk"].empty:
                        fetched_deals.append(MPRXR.normalize_deals_report(fetched["bulk"], "bulk"))
                    if not fetched["block"].empty:
                        fetched_deals.append(MPRXR.normalize_deals_report(fetched["block"], "block"))
                    st.session_state["_inst_fetched_deals"] = pd.concat(fetched_deals, ignore_index=True) if fetched_deals else pd.DataFrame()
                    st.session_state["_inst_fetch_sources"] = fetched["sources"]
                    st.session_state["_inst_fetch_warnings"] = fetched["warnings"]
                st.success("NSE reports downloaded. Review source dates and save the results below.")
            except Exception as exc:
                st.error(f"NSE report download failed: {exc}")
    if st.session_state.get("_inst_fetch_sources"):
        with st.expander("Latest NSE import status", expanded=True):
            for name, meta in st.session_state["_inst_fetch_sources"].items():
                st.write(f"**{name.title()}** · {meta.get('trading_date')} · {meta.get('file_name')} · {meta.get('rows')} rows")
            for warning in st.session_state.get("_inst_fetch_warnings", []):
                st.warning(warning)

    st.markdown("#### 1. Upload NSE delivery report")
    delivery_file = st.file_uploader("Security-wise delivery positions or Full Bhavcopy CSV", type=["csv"], key="inst_delivery_csv")
    delivery_raw = None
    if delivery_file is not None:
        try:
            delivery_raw = pd.read_csv(delivery_file)
            delivery = MPRXR.normalize_delivery_report(delivery_raw)
            st.success(f"Loaded {len(delivery):,} delivery rows.")
            if symbol:
                result = MPRXR.analyse_delivery_history(delivery_raw, symbol)
                st.markdown(f"**{result['classification']}**")
                if result.get("status") == "INSUFFICIENT DATA":
                    st.info("Upload at least five daily records for this symbol.")
                else:
                    m1, m2, m3, m4 = st.columns(4)
                    m1.metric("Latest delivery %", fmt(result.get("latest_delivery_pct"), 1, suffix="%"))
                    m2.metric("Prior average delivery %", fmt(result.get("prior_avg_delivery_pct"), 1, suffix="%"))
                    m3.metric("Delivery quantity vs average", fmt(result.get("delivery_qty_multiple"), 2, suffix="×"))
                    m4.metric("Recent price change", fmt(result.get("price_change_pct"), 2, suffix="%"))
                    for reason in result.get("reasons", []):
                        st.write("• " + reason)
                    for limitation in result.get("limitations", []):
                        st.caption("Note: " + limitation)
                st.dataframe(delivery[delivery["symbol"].eq(symbol)].tail(30), use_container_width=True)
        except Exception as exc:
            st.error(f"Could not read delivery report: {exc}")
    # Persistent history lives on the separate data branch, never production.
    delivery_history = pd.DataFrame()
    deals_history = pd.DataFrame()
    if STORE.configured():
        try:
            saved_delivery, _ = STORE.read_file("institutional/delivery_history.csv")
            if saved_delivery:
                delivery_history = pd.read_csv(io.StringIO(saved_delivery))
            saved_deals, _ = STORE.read_file("institutional/deals_history.csv")
            if saved_deals:
                deals_history = pd.read_csv(io.StringIO(saved_deals))
            st.caption(f"Persistent history available: {len(delivery_history):,} delivery rows and {len(deals_history):,} disclosed deal rows.")
        except Exception as exc:
            st.warning(f"Could not load saved institutional history: {exc}")
    else:
        st.info("Historical persistence is not connected. Add the existing [github] token in Streamlit Secrets (Contents read/write) to save reports on the separate data branch.")
    fetched_delivery = st.session_state.get("_inst_fetched_delivery", pd.DataFrame())
    fetched_deals = st.session_state.get("_inst_fetched_deals", pd.DataFrame())
    if not fetched_delivery.empty:
        delivery_history = MPRXR.merge_delivery_history(delivery_history, fetched_delivery)
    if not fetched_deals.empty:
        deals_history = MPRXR.merge_deal_history(deals_history, fetched_deals)
    st.divider()
    st.markdown("#### 2. Upload disclosed bulk and block deals")
    c1, c2 = st.columns(2)
    with c1:
        bulk_file = st.file_uploader("NSE bulk deals CSV", type=["csv"], key="inst_bulk_csv")
    with c2:
        block_file = st.file_uploader("NSE block deals CSV", type=["csv"], key="inst_block_csv")
    deal_frames = []
    for uploaded, kind in ((bulk_file, "bulk"), (block_file, "block")):
        if uploaded is not None:
            try:
                raw = pd.read_csv(uploaded)
                normalized = MPRXR.normalize_deals_report(raw, kind)
                deal_frames.append(normalized)
                st.caption(f"{kind.title()} report: {len(normalized):,} valid disclosed rows.")
            except Exception as exc:
                st.error(f"Could not read {kind} deals report: {exc}")
    if deal_frames:
        deals = pd.concat(deal_frames, ignore_index=True)
        if symbol:
            deals = MPRXR.filter_disclosed_deals(deals, symbol)
        st.dataframe(deals, use_container_width=True)
        st.download_button("Download filtered disclosed deals", deals.to_csv(index=False).encode("utf-8"), file_name=f"{symbol or 'all'}_disclosed_deals.csv", mime="text/csv")
    if delivery_raw is not None or deal_frames or not fetched_delivery.empty or not fetched_deals.empty:
        st.divider()
        st.markdown("#### Save uploaded reports to historical storage")
        st.caption("Saving merges by report date and symbol, removes duplicates and writes only to the separate data branch.")
        if st.button("Save uploaded reports to history", key="save_institutional_history",
                     disabled=not STORE.configured()):
            try:
                upload_delivery = MPRXR.normalize_delivery_report(delivery_raw) if delivery_raw is not None else pd.DataFrame()
                incoming_delivery = MPRXR.merge_delivery_history(upload_delivery, fetched_delivery)
                merged_delivery = MPRXR.merge_delivery_history(delivery_history, incoming_delivery)
                upload_deals = pd.concat(deal_frames, ignore_index=True) if deal_frames else pd.DataFrame()
                incoming_deals = MPRXR.merge_deal_history(upload_deals, fetched_deals)
                merged_deals = MPRXR.merge_deal_history(deals_history, incoming_deals)
                if not merged_delivery.empty:
                    STORE.write_file("institutional/delivery_history.csv",
                                     merged_delivery.to_csv(index=False),
                                     "Update NSE delivery history")
                if not merged_deals.empty:
                    STORE.write_file("institutional/deals_history.csv",
                                     merged_deals.to_csv(index=False),
                                     "Update NSE disclosed deal history")
                st.success(f"Saved history: {len(merged_delivery):,} delivery rows and {len(merged_deals):,} deal rows.")
                delivery_history, deals_history = merged_delivery, merged_deals
            except Exception as exc:
                st.error(f"Could not save institutional history: {exc}")
    if not delivery_history.empty:
        st.divider()
        st.markdown("#### 3. Multi-day accumulation persistence")
        try:
            persistence = MPRXR.track_accumulation_persistence(
                delivery_history, symbols=D.UNIVERSES.get("NIFTY 50", []), lookback=20, min_rows=8)
            if persistence.empty:
                st.info("Not enough historical sessions yet. Keep importing daily reports; at least eight sessions are needed.")
            else:
                st.dataframe(persistence, hide_index=True, use_container_width=True)
                st.download_button("Download persistence tracker",
                    persistence.to_csv(index=False).encode("utf-8"),
                    file_name="nifty50_delivery_persistence.csv", mime="text/csv")
        except Exception as exc:
            st.warning(f"Persistence tracker could not run: {exc}")
    # Market-wide FII/FPI and DII flow is context, never stock-level attribution.
    st.divider()
    st.markdown("#### 4. Market-wide FII/FPI and DII cash flows")
    st.caption("Fetches the latest NSE FII/FPI & DII tables on demand, or accepts CSV uploads. These are aggregate cash-market figures, not stock-specific trades. NSE data is provisional and may be revised.")
    if st.button("Fetch latest NSE FII/DII activity", key="fetch_latest_fii_dii"):
        try:
            with st.spinner("Fetching published FII/DII activity from NSE…"):
                fetched_flows = NSER.fetch_latest_fii_dii()
                nse_flow = FII.normalize_flows(fetched_flows["nse"], source="NSE-only") if not fetched_flows["nse"].empty else pd.DataFrame()
                combined_flow = FII.normalize_flows(fetched_flows["combined"], source="Combined NSE+BSE+MSEI") if not fetched_flows["combined"].empty else pd.DataFrame()
                st.session_state["_inst_fii_dii_fetched"] = pd.concat([nse_flow, combined_flow], ignore_index=True) if not nse_flow.empty or not combined_flow.empty else pd.DataFrame()
                st.session_state["_inst_fii_dii_warnings"] = fetched_flows["warnings"]
            st.success("NSE FII/DII fetch completed. Review the source labels and warnings below.")
        except Exception as exc:
            st.error(f"NSE FII/DII fetch failed: {exc}")
    for warning in st.session_state.get("_inst_fii_dii_warnings", []):
        st.warning(warning)
    flow_file = st.file_uploader("Or upload NSE FII/DII activity CSV", type=["csv"], key="inst_fii_dii_csv")
    flow_history = pd.DataFrame()
    if STORE.configured():
        try:
            saved_flows, _ = STORE.read_file("institutional/fii_dii_history.csv")
            if saved_flows:
                flow_history = pd.read_csv(io.StringIO(saved_flows))
        except Exception as exc:
            st.warning(f"Could not load FII/DII history: {exc}")
    incoming_flows = st.session_state.get("_inst_fii_dii_fetched", pd.DataFrame())
    if flow_file is not None:
        try:
            uploaded_flows = FII.normalize_flows(pd.read_csv(flow_file), source="NSE uploaded CSV")
            incoming_flows = FII.merge_flow_history(incoming_flows, uploaded_flows)
            st.success(f"Loaded {len(uploaded_flows):,} FII/FPI and DII flow rows from CSV.")
        except Exception as exc:
            st.error(f"Could not read FII/DII report: {exc}")
    combined_flows = FII.merge_flow_history(flow_history, incoming_flows)
    if not combined_flows.empty:
        flow_summary = FII.summarize_flows(combined_flows)
        if not flow_summary.empty:
            st.dataframe(flow_summary.rename(columns={
                "source":"Market scope", "category":"Investor category",
                "latest_date":"Latest date", "latest_net_cr":"Latest net (₹ Cr)",
                "net_5d_cr":"Last 5 sessions net (₹ Cr)", "net_20d_cr":"Last 20 sessions net (₹ Cr)",
                "sessions":"Sessions"
            }), hide_index=True, use_container_width=True)
            st.download_button("Download FII/DII flow history",
                combined_flows.to_csv(index=False).encode("utf-8"),
                file_name="fii_dii_cash_market_history.csv", mime="text/csv")
        if not incoming_flows.empty and st.button("Save FII/DII flow history", key="save_fii_dii_history",
                                               disabled=not STORE.configured()):
            try:
                STORE.write_file("institutional/fii_dii_history.csv", combined_flows.to_csv(index=False),
                                 "Update market-wide FII DII cash flow history")
                st.success(f"Saved {len(combined_flows):,} market-wide flow rows to the separate data branch.")
            except Exception as exc:
                st.error(f"Could not save FII/DII history: {exc}")
    else:
        st.info("Fetch the latest NSE activity or upload a CSV to start the market-wide history. Add the existing GitHub token in Streamlit Secrets to persist it across sessions.")
    st.caption("Interpretation: positive net means reported buys exceeded sells for that investor category across the selected market segment. It does not identify which individual stocks were bought. Treat provisional exchange data as context, not a standalone trade signal.")

    if not delivery_history.empty or delivery_raw is not None:
        st.divider()
        st.markdown("#### 5. Smart institutional accumulation scanner")
        st.caption("Ranks repeated elevated-delivery sessions, price behaviour and disclosed bulk/block deal evidence. Market-wide FII/DII flows are intentionally excluded from stock-level scores. Scores are evidence checklists, not probabilities or trade signals.")
        if st.button("Run Smart NIFTY 50 accumulation scan", key="run_inst_universe_scan"):
            with st.spinner("Scanning uploaded NSE reports…"):
                universe = D.UNIVERSES.get("NIFTY 50", [])
                combined_delivery = MPRXR.merge_delivery_history(
                    delivery_history,
                    MPRXR.normalize_delivery_report(delivery_raw) if delivery_raw is not None else pd.DataFrame())
                combined_deals = MPRXR.merge_deal_history(
                    deals_history,
                    pd.concat(deal_frames, ignore_index=True) if deal_frames else pd.DataFrame())
                scan = MPRXR.scan_smart_accumulation(
                    combined_delivery,
                    combined_deals,
                    symbols=universe,
                )
            if scan.empty:
                st.warning("No NIFTY 50 symbols had enough valid delivery history. Upload a report covering at least five sessions.")
            else:
                st.dataframe(scan, hide_index=True, use_container_width=True)
                st.download_button("Download NIFTY 50 footprint scan",
                    scan.to_csv(index=False).encode("utf-8"),
                    file_name="nifty50_smart_accumulation_scan.csv", mime="text/csv")
        st.info("Interpretation: a named BUY in a disclosed bulk/block deal is direct evidence of that reported transaction. Delivery activity shows shares delivered, not who accumulated them. Neither report proves that the participant is an institution or that buying will continue. Confirm client identity independently and compare with price, liquidity and later disclosures.")

def page_screener():
    st.title("Screener")
    c1, c2 = st.columns([1, 2])
    universe = c1.selectbox("Stocks", list(D.UNIVERSES) + ["Custom list"])
    if universe == "Custom list":
        txt = c2.text_input("Symbols, comma separated", "INFY, TCS, RELIANCE, HDFCBANK, ITC")
        symbols = [s.strip().upper() for s in txt.split(",") if s.strip()]
    else:
        symbols = D.UNIVERSES[universe]
        c2.caption(", ".join(symbols))

    with st.spinner(f"Analysing {len(symbols)} stocks…"):
        table = build_table(symbols)
    if table.empty:
        st.warning("No data returned. Check the symbols or switch on demo data.")
        return

    table["Avg traded value (₹ Cr)"] = table["avg_traded_value"] / 10_000_000
    st.caption("Daily-universe scan: quality score is an explainable rule checklist, not a probability. Daily volume ratio is today's volume versus its 20-day average; it is not intraday same-time-slot RVOL.")
    with st.expander("Filters", expanded=True):
        f1, f2, f3, f4, f5 = st.columns(5)
        rsi_rng = f1.slider("RSI range", 0, 100, (0, 100))
        signals = f2.multiselect("Technical signal", [PUB.say(x) for x in ["Strong Buy", "Buy", "Neutral", "Sell", "Strong Sell"]])
        near = f3.number_input("Within % of S1 support (0 = off)", 0.0, 20.0, 0.0, 0.5)
        trend = f4.selectbox("Trend", ["Any", "Above 200-DMA", "Below 200-DMA"])
        min_quality = f5.slider("Minimum quality score", 0, 100, 0, 5)
        f6, f7, f8 = st.columns(3)
        min_rvol = f6.number_input("Minimum daily volume ×", 0.0, 10.0, 0.0, 0.1)
        min_value = f7.number_input("Minimum avg traded value (₹ Cr)", 0.0, 10000.0, 0.0, 5.0)
        setups = f8.multiselect("Setup type", ["Momentum watch", "Developing", "No clear setup"])

    t = table[(table["RSI"].fillna(50) >= rsi_rng[0]) & (table["RSI"].fillna(50) <= rsi_rng[1])]
    t = t[t["quality_score"].fillna(0) >= min_quality]
    if min_rvol > 0:
        t = t[t["daily_rvol"].fillna(0) >= min_rvol]
    if min_value > 0:
        t = t[t["Avg traded value (₹ Cr)"].fillna(0) >= min_value]
    if setups:
        t = t[t["setup"].isin(setups)]
    if signals:
        t = t[t["Signal"].isin(signals)]
    if near > 0:
        t = t[((t["Close"] / t["S1"] - 1) * 100).abs() <= near]
    if trend == "Above 200-DMA":
        t = t[t["vs 200DMA %"] > 0]
    elif trend == "Below 200-DMA":
        t = t[t["vs 200DMA %"] < 0]

    st.markdown(f"**{len(t)}** of {len(table)} stocks match")
    display_cols = ["Close", "Change %", "RSI", "Vol x Avg", "daily_rvol",
                    "atr_pct", "relative_strength_20d", "Avg traded value (₹ Cr)",
                    "quality_score", "setup", "Signal"]
    display_cols = [x for x in display_cols if x in t.columns]
    shown = t.sort_values(["quality_score", "Score"], ascending=False)[display_cols].rename(
        columns={"daily_rvol": "Daily RVOL ×", "atr_pct": "ATR %",
                 "relative_strength_20d": "RS vs NIFTY 20D %", "quality_score": "Quality /100",
                 "setup": "Setup"})
    st.dataframe(shown.style.format(precision=2, na_rep="—"),
                 width="stretch", height=min(80 + 35 * len(t), 700))
    with st.expander("Why did a stock receive this quality score?"):
        reason_symbol = st.selectbox("Select stock", list(t.index) or ["—"], key="scan_reason")
        if reason_symbol != "—":
            metric = SC.scan_metrics(get_history(D.to_yahoo(reason_symbol), "2y"))
            st.write(f"**{metric.get('setup', 'Unavailable')} · {metric.get('quality_score', '—')}/100**")
            st.write(" · ".join(metric.get("reasons", [])) or "No checklist conditions passed.")
    st.download_button("Download CSV", t.to_csv().encode(), "screener.csv", "text/csv")

    q1, q2 = st.columns(2)
    q1.markdown("**Oversold (RSI < 30)**")
    q1.write(", ".join(table[table["RSI"] < 30].index) or "None")
    q2.markdown("**Overbought (RSI > 70)**")
    q2.write(", ".join(table[table["RSI"] > 70].index) or "None")

    pick = st.selectbox("Open a stock in Stock analysis", ["—"] + list(t.index))
    if pick != "—":
        st.session_state["symbol"] = pick
        st.info(f"Selected {pick}. Choose **Stock analysis** in the sidebar.")


# ------------------------------------------------------------ buy/sell signals

def signal_params() -> "S.Params":
    with st.expander("⚙️ Strategy settings"):
        c = st.columns(4)
        atr_mult = c[0].number_input("Stop-loss (× ATR)", 0.5, 5.0, 1.5, 0.25)
        reward = c[1].number_input("Target (× risk)", 1.0, 5.0, 2.0, 0.5)
        hold = c[2].number_input("Max holding days", 3, 60, 20, 1)
        short = c[3].toggle("Count SELL as short trades", True,
                            help="Off = SELL signals only mean 'exit / avoid'.")
    return S.Params(atr_mult=atr_mult, reward=reward, max_hold=int(hold), allow_short=short)


def signal_chart(d: pd.DataFrame, sig: pd.Series, plan: dict | None, bars: int = 250):
    d, sig = d.tail(bars), sig.tail(bars)
    fig = go.Figure()
    fig.add_trace(go.Candlestick(x=d.index, open=d["Open"], high=d["High"], low=d["Low"],
                                 close=d["Close"], name="Price",
                                 increasing_line_color=UP, decreasing_line_color=DOWN))
    for col, color in (("SMA50", "#2563eb"), ("SMA200", "#7c3aed")):
        fig.add_trace(go.Scatter(x=d.index, y=d[col], name=col, line=dict(color=color, width=1.2)))
    buys, sells = sig[sig > 0].index, sig[sig < 0].index
    fig.add_trace(go.Scatter(x=buys, y=d.loc[buys, "Low"] * 0.985, mode="markers", name=PUB.say("BUY"),
                             marker=dict(symbol="triangle-up", size=12, color=UP)))
    fig.add_trace(go.Scatter(x=sells, y=d.loc[sells, "High"] * 1.015, mode="markers", name=PUB.say("SELL"),
                             marker=dict(symbol="triangle-down", size=12, color=DOWN)))
    if plan:
        for k, label, color in (("entry", "Entry", "#0f172a"), ("stop", "Stop-loss", DOWN),
                                ("target1", "Target 1", UP), ("target2", "Target 2", UP)):
            fig.add_hline(y=plan[k], line=dict(color=color, width=1.2, dash="dash"),
                          annotation_text=f"{label} {plan[k]:,.1f}", annotation_position="right")
    fig.update_layout(height=520, xaxis_rangeslider_visible=False,
                      margin=dict(l=10, r=100, t=10, b=10),
                      legend=dict(orientation="h", y=1.03, x=0))
    fig.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"])])
    return fig


def page_signals():
    st.title("Buy / Sell signals")
    st.warning("Educational tool. Signals come from fixed rules and their past results on "
               "this stock — no tool can tell exactly where a price will go. Always use the "
               "stop-loss. Not investment advice.", icon="⚠️")
    c1, c2 = st.columns([2, 1])
    symbol = c1.text_input("Stock", value=st.session_state.get("symbol", "INFY"),
                           key="sig_symbol").strip().upper()
    exchange = c2.selectbox("Exchange", ["NSE", "BSE"], key="sig_ex")
    p = signal_params()
    tab_one, tab_scan, tab_how = st.tabs(["🎯 Stock signal", "🔎 Signal scanner", "📘 Strategies"])

    with tab_one:
        if not symbol:
            return
        st.session_state["symbol"] = symbol
        ticker = D.to_yahoo(symbol, exchange)
        with st.spinner(f"Analysing {ticker}…"):
            raw = get_history(ticker, "5y")
        if raw.empty or len(raw) < 220:
            st.error(f"Not enough data for **{ticker}** (needs about a year of history).")
            return
        ev = S.evaluate(raw, p)
        d, plan = ev["data"], ev["plan"]
        close = float(d["Close"].iloc[-1])

        # --- the call
        if plan:
            color = UP if plan["side"] == "BUY" else DOWN
            fired = [r for r in ev["results"] if r["fresh"]]
            why = ", ".join(f"{r['strategy'].name} ({PUB.say('BUY') if r['fresh'] > 0 else PUB.say('SELL')})"
                            for r in fired)
            st.markdown(
                f"<div style='border-left:6px solid {color};padding:12px 16px;"
                f"background:rgba(100,116,139,.08);border-radius:6px'>"
                f"<div style='font-size:13px;opacity:.7'>SIGNAL · {d.index[-1]:%d %b %Y}</div>"
                f"<div style='font-size:30px;font-weight:800;color:{color}'>{PUB.say(plan['side'])}</div>"
                f"<div>Triggered by: {why}</div></div>", unsafe_allow_html=True)
            st.write("")
            m = st.columns(5)
            m[0].metric("Entry (around)", fmt(plan["entry"], prefix="₹"))
            m[1].metric("Stop-loss", fmt(plan["stop"], prefix="₹"),
                        f"{-plan['risk_pct'] if plan['side'] == 'BUY' else plan['risk_pct']:+.1f}%",
                        delta_color="off")
            m[2].metric("Target 1 (1R)", fmt(plan["target1"], prefix="₹"),
                        f"{(plan['target1'] / plan['entry'] - 1) * 100:+.1f}%", delta_color="off")
            m[3].metric(f"Target 2 ({plan['rr']:g}R)", fmt(plan["target2"], prefix="₹"),
                        f"{(plan['target2'] / plan['entry'] - 1) * 100:+.1f}%", delta_color="off")
            m[4].metric("Risk : Reward", f"1 : {plan['rr']:g}")
            if plan["side"] == "SELL":
                st.caption("SELL = exit if you hold it, or a short trade (intraday or via "
                           "futures/options) for experienced traders. Cash-market shorts "
                           "must be squared off the same day.")

            with st.expander("💰 Position size calculator", expanded=True):
                a, b = st.columns(2)
                capital = a.number_input("Your capital (₹)", 1000, 100_000_000, 100_000, 5000)
                risk_pct = b.slider("Max loss per trade (% of capital)", 0.25, 5.0, 1.0, 0.25)
                ps = S.position_size(capital, risk_pct, plan["entry"], plan["stop"])
                st.markdown(f"Buy/sell **{ps['qty']} shares** (≈ ₹{ps['value']:,.0f}). "
                            f"If the stop-loss is hit you lose about **₹{ps['max_loss']:,.0f}** "
                            f"({risk_pct:g}% of capital).")
        else:
            st.markdown(
                "<div style='border-left:6px solid #64748b;padding:12px 16px;"
                "background:rgba(100,116,139,.08);border-radius:6px'>"
                "<div style='font-size:13px;opacity:.7'>SIGNAL</div>"
                "<div style='font-size:30px;font-weight:800;color:#64748b'>NO TRADE</div>"
                "<div>None of the strategies has a fresh signal in the last 3 sessions. "
                "Waiting is also a position.</div></div>", unsafe_allow_html=True)

        # --- zones: always tell where buying/selling makes sense
        st.markdown("#### Where to buy and where to sell")
        sw = A.swing_levels(d)
        last = d.iloc[-1]
        piv = A.pivot_levels(float(last["High"]), float(last["Low"]), close)
        buy_zone = sw["support"][0][0] if sw["support"] else piv["S1"]
        sell_zone = sw["resistance"][0][0] if sw["resistance"] else piv["R1"]
        z1, z2 = st.columns(2)
        z1.success(f"**Buy zone: ₹{buy_zone * 0.995:,.0f} – ₹{buy_zone * 1.005:,.0f}**\n\n"
                   f"Nearest support ({(buy_zone / close - 1) * 100:+.1f}% from ₹{close:,.0f}). "
                   f"Buyers have stepped in here before. A close well below it weakens the case.")
        z2.error(f"**Sell / book-profit zone: ₹{sell_zone * 0.995:,.0f} – ₹{sell_zone * 1.005:,.0f}**\n\n"
                 f"Nearest resistance ({(sell_zone / close - 1) * 100:+.1f}%). Sellers have "
                 f"appeared here before. A close well above it is bullish.")
        trend_up = last["Close"] > last["SMA200"] if pd.notna(last["SMA200"]) else None
        if trend_up is not None:
            st.caption("Long-term trend is **up** (above 200-DMA): buying near support is the "
                       "higher-probability side." if trend_up else
                       "Long-term trend is **down** (below 200-DMA): rallies to resistance tend "
                       "to fail; buying near support is riskier — keep positions small.")

        # --- chart + per-strategy history
        st.markdown("#### Signals on the chart")
        best = max(ev["results"], key=lambda r: (r["fresh"] != 0, r["stats"]["Profit factor"] or 0))
        names = {r["strategy"].name: r for r in ev["results"]}
        pick = st.selectbox("Show markers for", list(names),
                            index=list(names).index(best["strategy"].name))
        st.plotly_chart(signal_chart(d, names[pick]["signal"], plan), width="stretch")

        st.markdown("#### How each strategy has done on this stock (last 5 years)")
        rows = []
        for r in ev["results"]:
            s = r["stats"]
            rows.append({"Strategy": r["strategy"].name,
                         "Now": {1: PUB.say("BUY"), -1: PUB.say("SELL"), 0: "—"}[r["fresh"]],
                         "Trades": s["Trades"], "Win rate %": s["Win rate %"],
                         "Avg return %": s["Avg return %"], "Total return %": s["Total return %"],
                         "Profit factor": s["Profit factor"], "Max drawdown %": s["Max drawdown %"],
                         "Avg days": s["Avg days"]})
        tbl = pd.DataFrame(rows).set_index("Strategy")
        st.dataframe(tbl.style.format(precision=1, na_rep="—"), width="stretch")
        bh = (close / float(d["Close"].iloc[0]) - 1) * 100
        st.caption(f"Buy-and-hold over the same period: {bh:+.1f}%. Profit factor above 1 means "
                   "winners outweighed losers; below 1 means the strategy lost money here. "
                   "Past results do not guarantee future results; costs and taxes not included.")
        with st.expander("All past trades for the selected strategy"):
            t = names[pick]["trades"]
            if t.empty:
                st.write("No trades.")
            else:
                st.dataframe(t.sort_values("Signal date", ascending=False)
                             .style.format(precision=2), width="stretch", hide_index=True)

    with tab_scan:
        universe = st.selectbox("Scan", list(D.UNIVERSES), key="scan_u")
        if st.button(f"Scan {len(D.UNIVERSES[universe])} stocks for fresh signals", type="primary"):
            syms = D.UNIVERSES[universe]
            frames = get_many([D.to_yahoo(s) for s in syms], period="5y")
            rows, bar = [], st.progress(0.0)
            for i, sym in enumerate(syms):
                bar.progress((i + 1) / len(syms))
                df = frames.get(D.to_yahoo(sym), pd.DataFrame())
                if df.empty or len(df) < 220:
                    continue
                try:
                    ev = S.evaluate(df, p)
                except Exception:
                    continue
                if not ev["plan"]:
                    continue
                pl = ev["plan"]
                fired = [r for r in ev["results"] if r["fresh"]]
                pfs = [r["stats"]["Profit factor"] for r in fired if r["stats"]["Profit factor"]]
                rows.append({"Symbol": sym, "Signal": PUB.say(pl["side"]), "Entry": pl["entry"],
                             "Stop-loss": pl["stop"], "Target 1": pl["target1"],
                             "Target 2": pl["target2"], "Risk %": pl["risk_pct"],
                             "Strategies": ", ".join(r["strategy"].name for r in fired),
                             "Past profit factor": sum(pfs) / len(pfs) if pfs else None})
            bar.empty()
            if not rows:
                st.info("No fresh signals in this group right now.")
            else:
                out = pd.DataFrame(rows).set_index("Symbol").sort_values(
                    "Past profit factor", ascending=False, na_position="last")
                st.dataframe(out.style.format(precision=2, na_rep="—").map(
                    lambda v: f"color:{UP if v == PUB.say('BUY') else DOWN};font-weight:700"
                    if v in (PUB.say("BUY"), PUB.say("SELL")) else "", subset=["Signal"]), width="stretch")
                st.download_button("Download CSV", out.to_csv().encode(), "signals.csv", "text/csv")

    with tab_how:
        st.markdown("Each strategy is a plugin in `signals.py`. A signal appears at the close "
                    "of a day and is acted on at the next day's open. Stop-loss = "
                    f"{p.atr_mult:g} × ATR (adjusted to nearby swing levels), Target 1 = 1× risk, "
                    f"Target 2 = {p.reward:g}× risk. When several strategies fire, each counts "
                    "in proportion to how well it has worked on that stock before.")
        for stg in S.STRATEGIES.values():
            st.markdown(f"**{stg.name}** — {stg.description}")


# ------------------------------------------------------------------ pro page

def page_pro():
    st.title("⭐ Pro signals")
    js = PRO.load_stats()
    st.caption("Long-only, high-quality setups: trades only with the market trend, only "
               "stocks beating NIFTY, scored 0–100. Confidence numbers come from a test on "
               "~110 NSE stocks over ~10 years with costs included.")
    if js:
        s = js["out_of_sample"]["at_threshold"]
        if s.get("n"):
            c = st.columns(5)
            c[0].metric("Tested trades (after 2021)", f"{s['n']:,}")
            c[1].metric("Win rate", f"{s['win_rate']:.0f}%")
            c[2].metric("Avg profit / trade", f"{s['avg_net_pct']:+.2f}%")
            c[3].metric("Profit factor", fmt(s.get("profit_factor")))
            c[4].metric("Min score used", f"{js['threshold']:.0f}")
            st.caption(f"Research updated {js['generated'][:10]} · {js['stocks_tested']} stocks · "
                       "results on data the strategy was never tuned on. "
                       "Profit factor above 1 = made money; 1.3+ good.")
        port = js.get("portfolio_oos") or {}
        if port.get("trades_taken"):
            with st.expander(f"💰 ₹1 lakh test since 2021: ₹{port['end_capital']:,.0f} "
                             f"({port['cagr_pct']:.1f}% a year)", expanded=False):
                k = st.columns(4)
                k[0].metric("₹1 lakh became", f"₹{port['end_capital']:,.0f}",
                            f"{port['total_return_pct']:+.1f}%")
                k[1].metric("Per year", f"{port['cagr_pct']:.1f}%")
                k[2].metric("NIFTY per year", fmt(js.get("nifty_cagr_oos_pct"), 1, suffix="%"))
                k[3].metric("Worst fall", f"{port['max_drawdown_pct']:.1f}%")
                curve = pd.DataFrame(port["curve"], columns=["Date", "Account (₹)"])
                curve["Date"] = pd.to_datetime(curve["Date"])
                fig = go.Figure(go.Scatter(x=curve["Date"], y=curve["Account (₹)"],
                                           line=dict(color="#2563eb", width=2), name="Account"))
                fig.add_hline(y=port["start_capital"], line=dict(color=NEUTRAL, dash="dot"))
                fig.update_layout(height=280, margin=dict(l=10, r=10, t=10, b=10))
                st.plotly_chart(fig, width="stretch")
                st.caption(f"Max {port['max_positions']} stocks at a time, risking "
                           f"{port['risk_pct']:g}% of the account per trade, costs included. "
                           "Only data the strategy was never tuned on.")
    else:
        st.info("Research results not available yet — scores are shown without "
                "historical confidence until the first research run finishes.")

    tab_one, tab_today, tab_journal, tab_report = st.tabs(
        ["🎯 Check a stock", "📋 Today's pro list", "📒 Live journal", "📑 Research report"])
    with tab_one:
        symbol = st.text_input("Stock", value=st.session_state.get("symbol", "INFY"),
                               key="pro_symbol").strip().upper()
        if symbol:
            st.session_state["symbol"] = symbol
            df = get_history(D.to_yahoo(symbol), "5y")
            nifty = get_history("^NSEI", "5y")
            if df.empty or len(df) < 260 or nifty.empty:
                st.error("Not enough data for this stock or for NIFTY right now.")
            else:
                rules = PRO.params_from_stats(js)
                ev = PRO.evaluate(df, nifty, rules, stats_json=js)
                sig = ev["signal"]
                reg = {1: "🟢 Bull", 0: "🟡 Neutral", -1: "🔴 Bear"}[ev["regime"]]
                a, b = st.columns(2)
                a.metric("NIFTY market trend", reg)
                b.metric("Quality score now", f"{ev['score_now']:.0f} / 100")
                if sig and sig["passes_threshold"]:
                    color = UP
                    title = f"{PUB.say('BUY')} — {sig['setup']}"
                elif sig:
                    color = "#f59e0b"
                    title = f"Weak {sig['setup']} (score below {ev['threshold']:.0f}) — skip"
                else:
                    color = NEUTRAL
                    title = PUB.say("NO PRO SETUP")
                st.markdown(f"<div style='border-left:6px solid {color};padding:12px 16px;"
                            f"background:rgba(100,116,139,.08);border-radius:6px'>"
                            f"<div style='font-size:28px;font-weight:800;color:{color}'>{title}</div>"
                            + (f"<div>Signal on {pd.Timestamp(sig['date']):%d %b} · score {sig['score']:.0f}</div>"
                               if sig else "<div>No setup passed the filters in the last 3 sessions. "
                               "Waiting is part of the strategy.</div>")
                            + "</div>", unsafe_allow_html=True)
                if sig:
                    st.write("")
                    m = st.columns(4)
                    m[0].metric("Entry (around)", fmt(sig["entry"], prefix="₹"))
                    m[1].metric("Stop-loss", fmt(sig["stop"], prefix="₹"),
                                f"-{sig['risk_pct']:.1f}%", delta_color="off")
                    m[2].metric("Target 1", fmt(sig["target1"], prefix="₹"))
                    m[3].metric(f"Target 2 ({rules.reward:g}R)", fmt(sig["target2"], prefix="₹"))
                    conf = sig["confidence"]
                    if conf:
                        st.success(f"**Similar setups in the past** ({sig['setup']}, score "
                                   f"{conf['bucket']}): {conf['n']} trades, won "
                                   f"{conf['win_rate']:.0f}%, average {conf['avg_net_pct']:+.2f}% "
                                   f"after costs ({conf['avg_R']:+.2f}R).")
                    be = (f"move stop to entry once price is +{rules.trail_after_r:g}R; "
                          if rules.trail_after_r else "")
                    st.caption(f"Rules (chosen by the research): stop {rules.atr_stop:g}×ATR; "
                               f"{be}exit at Target 2 ({rules.reward:g}R) or after "
                               f"{rules.max_hold} trading days.")
                st.markdown("#### Why this score")
                for label, pts, mx in ev["breakdown"]:
                    st.progress(min(pts / mx, 1.0), text=f"{label}: {pts:.0f} / {mx}")

    with tab_today:
        f = PRO.STATS_FILE.parent / "reports" / "daily_pro.csv"
        if f.exists():
            t = pd.read_csv(f)
            st.caption(f"From the after-close scan · file updated "
                       f"{pd.Timestamp(f.stat().st_mtime, unit='s'):%d %b %Y}")
            if t.empty:
                st.info("No pro setups in the latest scan.")
            else:
                st.dataframe(t, hide_index=True, width="stretch")
        else:
            st.info("The daily scan hasn't run yet.")

    with tab_journal:
        jf = PRO.STATS_FILE.parent / "reports" / "journal.csv"
        if not jf.exists():
            st.info("The journal starts with the first daily scan. Every pro signal that "
                    "passes the filter is recorded on the day it appears and followed "
                    "until it hits its target, stop-loss or time limit.")
        else:
            j = pd.read_csv(jf)
            sm = PRO.journal_summary(j)
            k = st.columns(4)
            k[0].metric("Signals recorded", sm["signals"])
            k[1].metric("Closed", sm["closed"])
            k[2].metric("Win rate", fmt(sm.get("win_rate"), 0, suffix="%"))
            k[3].metric("Avg result", fmt(sm.get("avg_net_pct"), 2, suffix="%"))
            st.caption("Real signals tracked forward — the honest test. "
                       "Judge it after 30+ closed trades, not a handful.")
            cols = [c for c in ["Symbol", "Setup", "Signal date", "Score", "Status",
                                "Entry price", "Stop (live)", "Target (live)", "Last price",
                                "Exit date", "Exit price", "Net %"] if c in j.columns]
            st.dataframe(j[cols].style.format(precision=2, na_rep="—"),
                         hide_index=True, width="stretch")

    with tab_report:
        f = PRO.STATS_FILE.parent / "reports" / "pro_research.md"
        st.markdown(f.read_text() if f.exists() else "Research report not available yet.")


# ------------------------------------------------------------- intraday page

def demo_intraday(ticker: str) -> pd.DataFrame:
    seed = int(hashlib.md5(ticker.encode()).hexdigest()[:6], 16)
    rng = np.random.default_rng(seed)
    parts, p = [], 200 + seed % 3000
    for day in pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=3):
        idx = pd.date_range(f"{day.date()} 09:15", periods=75, freq="5min")
        r = rng.normal(rng.normal(0, 0.0005), 0.002, 75)
        c = p * np.exp(np.cumsum(r))
        o = np.r_[p, c[:-1]]
        parts.append(pd.DataFrame({"Open": o, "High": np.maximum(o, c) * 1.0008,
                                   "Low": np.minimum(o, c) * 0.9992, "Close": c,
                                   "Volume": rng.integers(10_000, 60_000, 75).astype(float)},
                                  index=idx))
        p = c[-1]
    return pd.concat(parts)


def get_intraday(ticker: str) -> pd.DataFrame:
    if st.session_state.get("demo"):
        return demo_intraday(ticker)
    if PM.connected():
        broker = PM.intraday_history(ticker)
        if not broker.empty:
            st.session_state["_intraday_source"] = "Paytm Money historical API (1m → 5m)"
            return broker
    st.session_state["_intraday_source"] = "Yahoo Finance fallback"
    return D.history_intraday(ticker)


def intraday_chart(t: pd.DataFrame, levels: dict, show: set[str]) -> go.Figure:
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.03,
                        row_heights=[0.62, 0.18, 0.20])
    fig.add_trace(go.Candlestick(x=t.index, open=t["Open"], high=t["High"], low=t["Low"],
                                 close=t["Close"], name="Price",
                                 increasing_line_color=UP, decreasing_line_color=DOWN), row=1, col=1)
    fig.add_trace(go.Scatter(x=t.index, y=t["VWAP"], name="VWAP",
                             line=dict(color="#f59e0b", width=2)), row=1, col=1)
    if "EMA 9/20" in show:
        fig.add_trace(go.Scatter(x=t.index, y=t["EMA9"], name="EMA 9",
                                 line=dict(color="#2563eb", width=1.2)), row=1, col=1)
        fig.add_trace(go.Scatter(x=t.index, y=t["EMA20"], name="EMA 20",
                                 line=dict(color="#7c3aed", width=1.2)), row=1, col=1)
    styles = {"Opening range high": ("#0f172a", "dash"), "Opening range low": ("#0f172a", "dash"),
              "Prev day high": (DOWN, "dot"), "Prev day low": (UP, "dot"),
              "Prev day close": (NEUTRAL, "dot")}
    for k, v in levels.items():
        if pd.isna(v):
            continue
        if k in styles and "Day levels" in show:
            color, dash = styles[k]
        elif k.startswith(("R", "S", "Pivot")) and "Pivots" in show:
            color = DOWN if k.startswith("R") else UP if k.startswith("S") else "#0f172a"
            dash = "longdash"
        else:
            continue
        fig.add_hline(y=v, line=dict(color=color, width=1, dash=dash),
                      annotation_text=f"{k} {v:,.1f}", annotation_position="right",
                      annotation_font_size=10, row=1, col=1)
    vc = [UP if c >= o else DOWN for o, c in zip(t["Open"], t["Close"])]
    fig.add_trace(go.Bar(x=t.index, y=t["Volume"], marker_color=vc, showlegend=False,
                         name="Volume"), row=2, col=1)
    fig.add_trace(go.Scatter(x=t.index, y=t["VolAvg"], name="Vol avg",
                             line=dict(color=NEUTRAL, width=1)), row=2, col=1)
    fig.add_trace(go.Scatter(x=t.index, y=t["RSI"], name="RSI",
                             line=dict(color="#0ea5e9", width=1.3)), row=3, col=1)
    for y, c in ((60, UP), (40, DOWN)):
        fig.add_hline(y=y, line=dict(color=c, width=1, dash="dot"), row=3, col=1)
    # keep the y-axis around the day's prices so far-away levels don't squash candles
    lo, hi = float(t["Low"].min()), float(t["High"].max())
    pad = (hi - lo) * 0.6 or hi * 0.01
    fig.update_yaxes(range=[lo - pad, hi + pad], row=1, col=1)
    fig.update_yaxes(range=[0, 100], row=3, col=1)
    fig.update_layout(height=760, xaxis_rangeslider_visible=False,
                      margin=dict(l=10, r=130, t=10, b=10),
                      legend=dict(orientation="h", y=1.02, x=0))
    return fig


def india_pulse_section(ticker: str):
    """🇮🇳 India Pulse: NIFTY breadth (NBP) and this stock's pulse score (SPS)."""
    st.markdown("### 🇮🇳 India Pulse")
    st.caption("NBP = weighted % of NIFTY 50 stocks above their own VWAP (0–100). "
               "SPS = this stock's pulse score (−100 to +100). Use them as a **filter**, not as buy/sell signals.")

    @st.fragment(run_every="120s")
    def pulse():
        syms = [s for s in D.UNIVERSES["NIFTY 50"]]
        tick = tuple(D.to_yahoo(s) for s in syms)
        if st.session_state.get("demo"):
            raw = {t: demo_intraday(t) for t in tick}
            nraw = demo_intraday("^NSEI")
        else:
            raw = D.intraday_many(tick)
            nraw = get_intraday("^NSEI")
        if len(raw) < 25 or nraw.empty:
            st.info(f"Breadth needs 5-minute data for most NIFTY 50 stocks — got {len(raw)}. "
                    "Yahoo may be limiting requests; it retries every 2 minutes.")
            return
        feats = {t.replace(".NS", ""): I.features(df) for t, df in raw.items()}
        w = IP.weights_from({t.replace(".NS", ""): I.to_ist(df) for t, df in raw.items()})
        nb = IP.nbp(feats, w)
        nf = I.features(nraw)
        day = nf["Day"].iloc[-1]
        nb_today = nb[nb.index.normalize() == day]
        if nb_today.empty:
            st.info("No breadth data for the latest session yet.")
            return
        v, pu = float(nb_today["NBP"].iloc[-1]), nb_today["NBP_Pulse"].iloc[-1]
        n_last = nf[nf["Day"] == day].iloc[-1]
        n_chg = (n_last["Close"] / n_last["PDC"] - 1) * 100 if pd.notna(n_last["PDC"]) else None
        c = st.columns(3)
        c[0].metric("NBP (breadth)", f"{v:.0f} / 100",
                    f"{pu:+.0f} in 15 min" if pd.notna(pu) else None)
        c[1].metric("Reading", IP.nbp_label(v, pu if pd.notna(pu) else None).split(" — ")[0])
        c[2].metric("NIFTY today", fmt(n_chg, 2, suffix="%") if n_chg is not None else "—")
        if n_chg is not None and n_chg > 0.2 and v < 45:
            st.warning("⚠️ NIFTY is up but most stocks are below VWAP — a few heavyweights are holding "
                       "the index up. Up-moves like this often fail.")
        elif n_chg is not None and n_chg < -0.2 and v > 55:
            st.warning("⚠️ NIFTY is down but most stocks are above VWAP — the fall is narrow.")
        if 30 < v < 70:
            st.info("Mixed breadth: in testing, trend trades did worst on days like this. "
                    "Consider not trading intraday right now.")
        fig = go.Figure(go.Scatter(x=nb_today.index, y=nb_today["NBP"], name="NBP",
                                   line=dict(color="#2563eb", width=2)))
        for y, col in ((70, UP), (30, DOWN)):
            fig.add_hline(y=y, line=dict(color=col, width=1, dash="dot"))
        fig.update_layout(height=220, margin=dict(l=10, r=10, t=10, b=10), yaxis=dict(range=[0, 100]),
                          yaxis_title="NBP")
        st.plotly_chart(fig, width="stretch")

        sym = ticker.replace(".NS", "")
        if not ticker.startswith("^"):
            d = feats.get(sym)
            if d is None:
                one = get_intraday(ticker)
                d = I.features(one) if not one.empty else None
            if d is not None and len(d) > 20:
                nchg = (nf["Close"] / nf["PDC"] - 1) * 100
                s = IP.sps(d, nchg, nb["NBP"]).iloc[-1]
                st.markdown(f"**{sym} — Stock Pulse Score: {s['SPS']:+.0f}**")
                parts = {"Strength vs NIFTY": s["RS"], "Distance from VWAP": s["VWAPd"],
                         "Breadth agreement": s["Breadth"], "Volume vs usual": s["Volume"]}
                pc = st.columns(4)
                for col, (k, val) in zip(pc, parts.items()):
                    col.metric(k, "—" if pd.isna(val) else f"{val:+.2f}")
                side = "up" if s["SPS"] > 0 else "down"
                agree = (s["SPS"] > 0 and v >= 60) or (s["SPS"] < 0 and v <= 40)
                st.caption(("✅ Stock and breadth point the same way (" + side + ")." if agree else
                            "⚠️ Stock and breadth disagree — trend trades against breadth lost money in testing."))

        js = None
        try:
            js = json.loads((Path(__file__).resolve().parent / "pulse_stats.json").read_text())
        except Exception:
            pass
        if js and js.get("filter_rows"):
            rs = next((r for r in js["filter_rows"] if r["label"].startswith("Relative-strength leader · target 1R")), None)
            if rs and rs["agree"][1].get("n") and rs["agree"][0].get("n"):
                a1, x1 = rs["agree"][0], rs["against"][0]
                a2, x2 = rs["agree"][1], rs["against"][1]
                st.caption(f"Tested on {js['days']} days ({js['first_day']} → {js['last_day']}), both halves: "
                           f"relative-strength trades **with** NBP made {a1['avg_net_pct']:+.2f}% and "
                           f"{a2['avg_net_pct']:+.2f}% per trade after costs; **against** NBP lost "
                           f"{x1['avg_net_pct']:+.2f}% and {x2['avg_net_pct']:+.2f}%. "
                           "NBP/SPS on their own did not make money — use them as a filter. Small sample: paper trade first.")

    pulse()


def page_intraday():
    st.title("⏱️ Intraday levels")
    st.caption("Analysis only — no buy/sell calls. In a 60-day test the intraday breakout "
               "signals lost money after costs, so use this to read the day, not as a signal.")
    c1, c2 = st.columns([2, 1])
    symbol = c1.text_input("Stock", value=st.session_state.get("symbol", "INFY"),
                           key="intra_symbol").strip().upper()
    show = c2.multiselect("Show", ["Day levels", "Pivots", "EMA 9/20"],
                          default=["Day levels", "Pivots", "EMA 9/20"])
    if not symbol:
        return
    st.session_state["symbol"] = symbol
    ticker = D.to_yahoo(symbol)

    @st.fragment(run_every="60s")
    def live():
        raw = get_intraday(ticker)
        nraw = get_intraday("^NSEI")
        if raw.empty or len(raw) < 20:
            st.error(f"No 5-minute data for **{ticker}** right now. Yahoo may be limiting "
                     "requests — try again in a minute.")
            return
        q = SC.quality_report(raw)
        if not q["ok"]:
            st.error("Intraday candle quality check failed: " + " · ".join(q["issues"]))
            return
        st.caption(f"Data quality: {q['rows']} candles · {q['duplicates']} duplicate timestamps · OHLC checks passed")
        d = I.add_market(I.features(raw), nraw if not nraw.empty else None)
        day = d["Day"].iloc[-1]
        t = d[d["Day"] == day]
        last = t.iloc[-1]
        close = float(last["Close"])
        piv = (A.pivot_levels(float(last["PDH"]), float(last["PDL"]), float(last["PDC"]))
               if pd.notna(last["PDH"]) else {})
        levels = {"Opening range high": last["ORH"], "Opening range low": last["ORL"],
                  "Prev day high": last["PDH"], "Prev day low": last["PDL"],
                  "Prev day close": last["PDC"], **piv}
        er = DR.expected_range(get_history(ticker, "6mo"), day, float(t["Open"].iloc[0]),
                               float(t["High"].max()), float(t["Low"].min()))
        if er:
            levels["Expected high (normal move)"] = er["high"]
            levels["Expected low (normal move)"] = er["low"]

        today_ist = pd.Timestamp.now(tz="Asia/Kolkata").normalize().tz_localize(None)
        session = "today" if day == today_ist else f"last session ({day:%a %d %b})"
        st.caption(f"{ticker} · 5-minute candles · {session} · last candle "
                   f"{t.index[-1]:%H:%M} · {st.session_state.get('_intraday_source', 'Yahoo Finance')} · "
                   "refreshes every minute")

        chg = (close / last["PDC"] - 1) * 100 if pd.notna(last["PDC"]) else None
        m = st.columns(6)
        m[0].metric("Price", fmt(close, prefix="₹"), fmt(chg, 2, suffix="%") if chg is not None else None)
        m[1].metric("VWAP", fmt(last["VWAP"], prefix="₹"),
                    f"price {(close / last['VWAP'] - 1) * 100:+.2f}% from VWAP", delta_color="off")
        m[2].metric("Opening range", f"{last['ORL']:,.1f}–{last['ORH']:,.1f}"
                    if pd.notna(last["ORH"]) else "—")
        m[3].metric("RSI (5m)", fmt(last["RSI"], 1))
        nm = {1: "🟢 above VWAP", -1: "🔴 below VWAP", 0: "—"}[int(np.sign(last.get("Mkt", 0)))]
        m[4].metric("NIFTY", nm)
        m[5].metric("Relative volume", fmt(last.get("RelVol"), 2, suffix="×"),
                    "vs same 5-min slot on prior sessions", delta_color="off")

        # plain-language picture of the day
        pic = []
        pic.append(("Above VWAP — buyers in control today" if close > last["VWAP"]
                    else "Below VWAP — sellers in control today"))
        if pd.notna(last["ORH"]):
            if close > last["ORH"]:
                pic.append("Trading above the opening range — upside breakout so far")
            elif close < last["ORL"]:
                pic.append("Trading below the opening range — downside breakdown so far")
            else:
                pic.append("Still inside the opening range — no clear direction yet")
        pic.append("EMA 9 above EMA 20 — short-term trend up" if last["EMA9"] > last["EMA20"]
                   else "EMA 9 below EMA 20 — short-term trend down")
        if pd.notna(last["RSI"]):
            pic.append(f"RSI {last['RSI']:.0f} — " + ("strong momentum" if last["RSI"] > 60 else
                       "weak momentum" if last["RSI"] < 40 else "no strong momentum"))
        if pd.notna(last["VolAvg"]) and last["VolAvg"] > 0:
            vr = last["Volume"] / last["VolAvg"]
            pic.append(f"Last candle volume {vr:.1f}× average")
        if pd.notna(last["PDH"]):
            if close > last["PDH"]:
                pic.append("Above yesterday's high — strong day")
            elif close < last["PDL"]:
                pic.append("Below yesterday's low — weak day")
        st.markdown("**Today's picture:** " + " · ".join(pic))
        if er:
            used = er["used_pct"]
            note = ("most of a normal day's move is already done — late breakouts often stall" if used >= 80 else
                    "about half of a normal day's move so far" if used >= 40 else "still a small day so far")
            st.info(f"**Normal-move limits ({session}):** ₹{er['low']:,.1f} – ₹{er['high']:,.1f} (the session's open ± one normal day's move). "
                    f"It normally moves about {er['avg_pct']:.1f}% (≈ ₹{er['points']:,.1f}) in a day (last 20 sessions). "
                    f"The high–low so far is {used:.0f}% of that: {note}. "
                    "A guide, not a limit — big news days go further.")

        st.plotly_chart(intraday_chart(t, levels, set(show)), width="stretch")

        st.markdown("#### Levels")
        rows = [{"Level": k, "Price (₹)": round(float(v), 2),
                 "Distance": f"{(float(v) / close - 1) * 100:+.2f}%",
                 "Side": "above" if v > close else "below"}
                for k, v in levels.items() if pd.notna(v)]
        lv = pd.DataFrame(rows).sort_values("Price (₹)", ascending=False)
        st.dataframe(lv, hide_index=True, width="stretch")
        above = lv[lv["Side"] == "above"].tail(1)
        below = lv[lv["Side"] == "below"].head(1)
        if len(above) and len(below):
            st.info(f"Nearest resistance: **{above.iloc[0]['Level']} ₹{above.iloc[0]['Price (₹)']:,.1f}** · "
                    f"nearest support: **{below.iloc[0]['Level']} ₹{below.iloc[0]['Price (₹)']:,.1f}**")
        st.caption("Yahoo's 5-minute NSE data can lag the live market by a few minutes. "
                   "Relative volume compares the same 5-minute slot across prior sessions. "
                   "Check your broker's chart before acting.")

    live()
    india_pulse_section(ticker)


# ------------------------------------------------------------- SRT regime page

SRT_INDEX_NAMES = {"NIFTY", "NIFTY 50", "NIFTY50", "NIFTY_50", "^NSEI"}


@st.cache_data(ttl=1800, show_spinner=False)
def srt_github_bars(months: int = 5) -> pd.DataFrame:
    return SRT.to_5min(SRT.fetch_github_nifty(months))


def demo_srt_bars(days: int = 110, seed: int = 7, start: float = 24000.0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    parts, p = [], start
    for day in pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=days):
        idx = pd.date_range(f"{day.date()} 09:15", periods=75, freq="5min")
        drift = rng.normal(0, 0.0004) * (3 if rng.random() < 0.3 else 1)
        c = p * np.exp(np.cumsum(rng.normal(drift, 0.0012, 75)))
        o = np.r_[p, c[:-1]]
        parts.append(pd.DataFrame({"Open": o, "High": np.maximum(o, c) * 1.0004,
                                   "Low": np.minimum(o, c) * 0.9996, "Close": c}, index=idx))
        p = c[-1]
    return SRT.to_5min(pd.concat(parts))


def market_breadth_now(_key: str) -> tuple[float | None, str]:
    """Share of NIFTY 50 stocks above their TWAP on the latest 5-minute candle, and that candle's time."""
    br = breadth_series_now(_key)
    if br.empty:
        return None, ""
    return float(br.iloc[-1]), f"{br.index[-1]:%H:%M}"


def breadth_at_entry(_key: str, entry_time) -> float | None:
    """Breadth on the signal candle of a trade that entered at entry_time (what the tests used)."""
    import market_breadth as MBR
    try:
        return MBR.at_signal(breadth_series_now(_key), entry_time)
    except Exception:  # noqa: BLE001
        return None


@st.cache_data(ttl=300, show_spinner="Checking the whole market (NIFTY 50)…")
def breadth_series_now(_key: str) -> pd.Series:
    """Share of NIFTY 50 stocks above their TWAP for every 5-minute candle today."""
    import market_breadth as MBR
    import yfinance as yf
    from scripts.pro_research import NIFTY50
    raw = yf.download([f"{s}.NS" for s in NIFTY50], period="1d", interval="5m", group_by="ticker",
                      auto_adjust=False, progress=False, threads=True)
    series = {}
    for s_ in NIFTY50:
        try:
            d = SRT.to_5min(raw[f"{s_}.NS"][["Open", "High", "Low", "Close"]].dropna())
        except Exception:  # noqa: BLE001
            continue
        if len(d):
            series[s_] = MBR.above_twap(d)
    return MBR.breadth(series).dropna()


def srt_data(symbol: str) -> dict:
    """Bars, daily context, parameters and a source label for NIFTY or any NSE stock."""
    if symbol in SRT_INDEX_NAMES:
        p = SRT.Params()
        if st.session_state.get("demo"):
            return {"bars": demo_srt_bars(), "ctx": None, "params": p, "src": "Demo prices", "index": True}
        base = srt_github_bars()
        src = "GitHub NIFTY 1-min history (updated after each close)"
        try:
            live = get_intraday("^NSEI")
        except Exception:  # noqa: BLE001
            live = pd.DataFrame()
        merged = SRT.merge_live(base, live)
        if not base.empty and len(merged) > len(base):
            src += f" + today live from {st.session_state.get('_intraday_source', 'Yahoo Finance')}"
        return {"bars": merged, "ctx": None, "params": p, "src": src, "index": True}
    p = SRT.Params(cost=SRT.STOCK_COST, expiry="monthly")
    ticker = D.to_yahoo(symbol)
    if st.session_state.get("demo"):
        seed = int(hashlib.md5(ticker.encode()).hexdigest()[:6], 16)
        return {"bars": demo_srt_bars(seed=seed, start=200 + seed % 3000), "ctx": None, "params": p,
                "src": "Demo prices", "index": False}
    base = SRT.to_5min(D.history_intraday(ticker, period="60d"))
    try:
        live = get_intraday(ticker)
    except Exception:  # noqa: BLE001
        live = pd.DataFrame()
    merged = SRT.merge_live(base, live)
    src = "Yahoo Finance 5-min (last ~60 days)"
    if len(merged) > len(base):
        src += f" + today from {st.session_state.get('_intraday_source', 'Yahoo Finance')}"
    ctx = SRT.daily_context_from_daily(get_history(ticker, "2y"))
    return {"bars": merged, "ctx": ctx, "params": p, "src": src + " · CPR from 2-year daily history",
            "index": False}


def srt_stock_test(symbol: str) -> dict | None:
    f = Path(__file__).parent / "srt_stock_stats.json"
    if not f.exists():
        return None
    try:
        return json.loads(f.read_text()).get("results", {}).get(symbol)
    except Exception:  # noqa: BLE001
        return None


def srt_test_banner(symbol: str):
    r = srt_stock_test(symbol)
    if r is None:
        st.warning(f"**SRT has not been tested on {symbol}.** It was built and tested on NIFTY 50; the stock test "
                   "covers NIFTY 50 stocks only. Treat these signals as untested and paper-trade first.")
        return
    s, ha = r["srt"], r["ha_3confirm"]
    line = (f"60-day test on {symbol} ({r['from']} → {r['to']}, cost {SRT.STOCK_COST*100:.2f}%): "
            f"SRT {s['trades']} trades, win {s['win_rate']:.0f}%, net **{s['net_pct']:+.2f}%**, max drawdown "
            f"{s['max_dd_pct']:.2f}% · Heikin Ashi 3-confirm net {ha['net_pct']:+.2f}% on {ha['trades']} trades.")
    v = r["verdict"]
    if v == "held up":
        st.success(f"**Held up in the 60-day test.** {line} 60 days is short — this rules nothing in for sure.")
    elif v == "only at low cost":
        st.warning(f"**Profitable only at low cost (0.05%: {s['net_at_0.05']:+.2f}%).** {line}")
    elif v == "lost money":
        st.error(f"**SRT lost money on {symbol} in the 60-day test.** {line} Consider not using SRT on this stock.")
    else:
        st.info(f"**Too few trades to judge.** {line}")


def srt_chart(b: pd.DataFrame, cx: pd.Series, show_cpr: bool, name: str = "NIFTY") -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Candlestick(x=b.index, open=b.Open, high=b.High, low=b.Low, close=b.Close,
                                 name=name, increasing_line_color=UP, decreasing_line_color=DOWN))
    fig.add_trace(go.Scatter(x=b.index, y=b.TWAP, name="Session TWAP", line=dict(color="#f59e0b", width=2)))
    orb = b[b.bar >= SRT.Params().or_bars - 1]
    fig.add_trace(go.Scatter(x=orb.index, y=orb.OR_H, name="Opening range high",
                             line=dict(color="#0d9488", width=1, dash="dash")))
    fig.add_trace(go.Scatter(x=orb.index, y=orb.OR_L, name="Opening range low",
                             line=dict(color="#9f1239", width=1, dash="dash")))
    stp = b.stop.where(b.pos != 0)
    fig.add_trace(go.Scatter(x=b.index, y=stp, name="Trailing stop", mode="lines",
                             line=dict(color="#7c3aed", width=2), connectgaps=False))
    if show_cpr and pd.notna(cx.cpr_p):
        for k, nm in (("cpr_tc", "CPR top"), ("cpr_p", "Pivot"), ("cpr_bc", "CPR bottom")):
            fig.add_hline(y=cx[k], line=dict(color="#2563eb", width=1, dash="dot"),
                          annotation_text=f"{nm} {cx[k]:,.1f}", annotation_position="right",
                          annotation_font_size=10)
    # grey bands where the regime filter says "don't trade"
    off = ~b.regime_ok
    if off.any():
        grp = (off != off.shift()).cumsum()
        for _, seg in b[off].groupby(grp[off]):
            fig.add_vrect(x0=seg.index[0], x1=seg.index[-1] + pd.Timedelta(minutes=5),
                          fillcolor="#94a3b8", opacity=0.12, line_width=0, layer="below")
    marks = {"buy": ("triangle-up", UP, b.Low * 0.9995, PUB.say("BUY")),
             "sell": ("triangle-down", DOWN, b.High * 1.0005, PUB.say("SELL")),
             "exit": ("x", NEUTRAL, b.High * 1.0005, "Exit"),
             "flat": ("x", NEUTRAL, b.High * 1.0005, "Day-end exit")}
    for s, (sym, colr, y, nm) in marks.items():
        m = b.signal == s
        if m.any():
            fig.add_trace(go.Scatter(x=b.index[m], y=y[m], mode="markers+text" if s in ("buy", "sell") else "markers",
                                     text=[nm] * int(m.sum()) if s in ("buy", "sell") else None,
                                     textposition="bottom center" if s == "buy" else "top center",
                                     marker=dict(symbol=sym, size=13, color=colr), name=nm))
    lo, hi = float(b.Low.min()), float(b.High.max())
    pad = (hi - lo) * 0.35 or hi * 0.005
    fig.update_yaxes(range=[lo - pad, hi + pad])
    fig.update_layout(height=560, xaxis_rangeslider_visible=False, margin=dict(l=10, r=110, t=10, b=10),
                      legend=dict(orientation="h", y=1.02, x=0))
    return fig


def srt_trades_table(t: pd.DataFrame, with_date: bool) -> pd.DataFrame:
    show = t.sort_values("entry_time", ascending=not with_date).assign(
        Side=lambda x: x.side.map({1: "LONG", -1: "SHORT"}),
        Date=lambda x: x.date.dt.strftime("%d %b %Y"),
        Entry=lambda x: x.entry_time.dt.strftime("%H:%M"),
        Exit=lambda x: x.exit_time.dt.strftime("%H:%M").fillna("open"))
    cols = (["Date"] if with_date else []) + ["Side", "Entry", "entry", "Exit", "exit", "points", "pct"]
    return show[cols].rename(columns={"entry": "Entry price", "exit": "Exit price",
                                      "points": "Points", "pct": "Net %"})


def page_srt():
    st.title("🧭 SRT regime")
    st.caption("Session Regime Trend: trades only when the day (narrow CPR), the move (efficiency ratio) "
               "and the structure (opening-range breakout on the right side of TWAP) all agree. "
               "Built to avoid the sideways whipsaws where Heikin Ashi loses. Research tool — not advice.")
    st.session_state.setdefault("srt_symbol", "NIFTY 50")
    raw = st.text_input("Index or NSE stock", key="srt_symbol", help="NIFTY 50 (tested 9 years) or any NSE stock, e.g. INFY, RELIANCE").strip().upper()
    symbol = "NIFTY 50" if raw in SRT_INDEX_NAMES or not raw else raw
    if symbol not in SRT_INDEX_NAMES:
        srt_test_banner(symbol)
        st.caption(f"Stock settings: cost {SRT.STOCK_COST*100:.2f}% per round trip (fees + slippage) · "
                   "no entries after 13:30 on monthly F&O expiry day.")
    tab_today, tab_recent, tab_journal, tab_test, tab_how = st.tabs(
        ["📡 Today", "📜 Recent trades", "📒 Live journal", "📊 Backtest vs Heikin Ashi", "📘 How it works"])

    with tab_today:
        @st.fragment(run_every="60s")
        def live():
            x = srt_data(symbol)
            d = x["bars"]
            need = 62 if x["ctx"] is None else 2
            if d.empty or d.date.nunique() < need:
                st.error(f"Couldn't load enough 5-minute data for **{symbol}**. Check the symbol, try again in a "
                         "minute (Yahoo may be limiting requests), or switch on Demo data.")
                return
            bars, trades, ctx = SRT.compute(d, x["params"], x["ctx"])
            days = [dd for dd in ctx.index[::-1] if dd in set(bars.date) and ctx.loc[dd, "cpr_valid"]][:40]
            if not days:
                st.error(f"Not enough daily history for **{symbol}** to judge the day type (needs ~3 months).")
                return
            day = st.selectbox("Day", days, format_func=lambda v: f"{v:%a %d %b %Y}", key=f"srt_day_{symbol}")
            stt = SRT.day_status(bars, ctx, day, x["params"])
            cx = ctx.loc[day]
            st.caption(f"Data: {x['src']} · last candle {stt['time']:%d %b %H:%M} IST")
            dt = trades[trades.date == day]
            sv = SS.simple_view(stt, int((bars.date == day).sum()), dt, x["params"], is_latest=(day == days[0] and day == pd.Timestamp.now(tz="Asia/Kolkata").normalize().tz_localize(None)), public=PUB.PUBLIC)
            box = {"success": st.success, "error": st.error, "warning": st.warning, "info": st.info}[sv["kind"]]
            box(f"### {symbol}: {sv['title']}\n" + "\n".join(f"{ln}  " for ln in sv["lines"]))
            if not x.get("index", False) and not PUB.PUBLIC and day == days[0] and sv["kind"] != "info":
                with st.expander("📏 Position size (your account)", expanded=True):
                    c1, c2 = st.columns(2)
                    capital = c1.number_input("Capital ₹", 1000, 10_000_000, 80_000, 5000, key="acct_capital")
                    risk = c2.number_input("Max loss per trade ₹", 100, 1_000_000, 800, 100, key="acct_risk")
                    for ln in SS.size_lines(stt, x["params"], risk, capital):
                        st.markdown(ln)
                    st.caption("Shares = max loss ÷ distance to the stop. Charges (about ₹60–100 a trade) come on top.")
            is_today = day == pd.Timestamp.now(tz="Asia/Kolkata").normalize().tz_localize(None)
            if not x.get("index", False) and is_today and stt["narrow"] and not st.session_state.get("demo"):
                import market_breadth as MBR
                try:
                    share, at = market_breadth_now(pd.Timestamp.now(tz="Asia/Kolkata").strftime("%Y-%m-%d %H:%M")[:-1])
                except Exception:  # noqa: BLE001
                    share, at = None, ""
                side = {"LONG": 1, "SHORT": -1}.get(stt["position"], 0)
                note = MBR.explain(share) + (f" (candle {at} IST)" if at else "")
                op = dt[dt.open] if len(dt) else dt
                sig = breadth_at_entry(pd.Timestamp.now(tz="Asia/Kolkata").strftime("%Y-%m-%d %H:%M")[:-1],
                                       op.entry_time.iloc[-1]) if side and len(op) else None
                if sig is not None:
                    note += f" At the signal candle it was {sig * 100:.0f}% — that is what counts."
                    share = sig
                if side and share is not None:
                    v = MBR.verdict(side, share)
                    note += {"agree": " ✅ This trade is **with** the market.",
                             "mixed": " ⚠️ This trade is in a **mixed** market (weaker in testing).",
                             "against": " ⚠️ This trade goes **against** the market (weaker in testing)."}[v]
                st.caption(note)
            k = st.columns(4)
            k[0].metric("Day type", "Trend-friendly" if stt["narrow"] else "Sit-out",
                        f"CPR width percentile {stt['cpr_pct']:.0f}", delta_color="off")
            k[1].metric("Efficiency ratio", f"{stt['er']:.2f}" if pd.notna(stt["er"]) else "—",
                        "trending" if stt["trending"] else "choppy", delta_color="off")
            k[2].metric("Position", stt["position"],
                        f"stop {stt['stop']:,.2f}" if stt["stop"] else None, delta_color="off")
            k[3].metric("Signals this day", stt["signals_today"],
                        "expiry day" if stt["expiry"] else None, delta_color="off")
            show_cpr = st.toggle("Show CPR lines", value=True, key="srt_cpr")
            b = bars[bars.date == day]
            st.plotly_chart(srt_chart(b, cx, show_cpr, symbol), width="stretch")
            st.caption("Grey bands = no-trade regime (wide CPR or choppy). Signals appear at candle close; "
                       "the trade is taken at the next candle's open.")
            if len(dt):
                st.dataframe(srt_trades_table(dt, False).style.format(precision=2),
                             hide_index=True, width="stretch")
        live()

    with tab_recent:
        x = srt_data(symbol)
        d = x["bars"]
        if d.empty:
            st.error("No data.")
        else:
            bars, trades, ctx = SRT.compute(d, x["params"], x["ctx"])
            valid = ctx.index[ctx.cpr_valid & ctx.index.isin(d.date.unique())]
            t = trades[trades.date.isin(valid)] if len(valid) else trades.iloc[0:0]
            sm = SRT.summary(t)
            if len(valid):
                st.caption(f"Trades from {valid.min():%d %b %Y} to {valid.max():%d %b %Y} on the data loaded here "
                           f"(cost {x['params'].cost*100:.2f}% per round trip). A few months is too short to judge — "
                           "see the Backtest tab.")
            k = st.columns(5)
            k[0].metric("Trades", sm["trades"])
            k[1].metric("Win rate", f"{sm['win_rate']:.0f}%")
            k[2].metric("Net", f"{sm['net_pct']:+.2f}%")
            k[3].metric("Points (gross)", f"{sm['net_points']:+,.1f}")
            k[4].metric("Max drawdown", f"{sm['max_dd_pct']:.2f}%")
            if len(t):
                closed = t[~t.open]
                eq = closed.groupby("date").pct.sum().cumsum()
                fig = go.Figure(go.Scatter(x=eq.index, y=eq.values, mode="lines", line=dict(color=UP, width=2)))
                fig.update_layout(height=260, margin=dict(l=10, r=10, t=10, b=10), yaxis_title="Cumulative net %")
                st.plotly_chart(fig, width="stretch")
                tb = srt_trades_table(t, True)
                st.dataframe(tb.style.format(precision=2), hide_index=True, width="stretch")
                st.download_button("Download trades CSV", tb.to_csv(index=False), f"srt_trades_{symbol}.csv")

    with tab_journal:
        jdir = Path(__file__).parent / "reports"
        jt, jd, js = jdir / "srt_journal.csv", jdir / "srt_days.csv", jdir / "srt_journal_summary.json"
        st.caption("Every SRT trade recorded forward after each close by the daily GitHub job — wins and losses, "
                   "never edited afterwards. This is the honest test: judge it after 30+ trades, not a few days.")
        if not js.exists():
            st.info("The live journal starts with the first trading day after it was switched on; "
                    "results appear here after that day's 16:17 IST run.")
        else:
            summ = json.loads(js.read_text())
            trades = pd.read_csv(jt) if jt.exists() else pd.DataFrame()
            days = pd.read_csv(jd) if jd.exists() else pd.DataFrame()
            st.caption(f"Recording since {summ.get('start')} · {summ.get('days_recorded', 0)} trading days · "
                       f"updated {summ.get('updated', '')[:16].replace('T', ' ')} UTC")
            exp = summ.get("expected", {})
            for kind, title in (("index", "NIFTY 50 (index futures cost 0.03%)"), ("stock", "NIFTY 50 stocks (cost 0.10%)")):
                s = summ.get(kind, {})
                st.subheader(title)
                if not s.get("trades"):
                    st.write(f"No trades yet · SRT stood aside on {s.get('stood_aside_pct', 0):.0f}% of "
                             f"{s.get('symbol_days', 0)} symbol-days.")
                    continue
                k = st.columns(5)
                k[0].metric("Trades", s["trades"])
                k[1].metric("Win rate", f"{s['win_rate']:.0f}%")
                k[2].metric("Avg per trade", f"{s['avg_net_pct']:+.2f}%")
                k[3].metric("Total", f"{s['total_net_pct']:+.2f}%")
                k[4].metric("Stood aside", f"{s.get('stood_aside_pct', 0):.0f}%", help="Share of symbol-days with no trade")
                e = exp.get(kind)
                if e and kind == "index" and e.get("avg_net_pct") is not None:
                    st.caption(f"Backtest expectation ({e['source']}): win rate {e['win_rate']:.0f}%, "
                               f"avg {e['avg_net_pct']:+.3f}% per trade, profit factor {e['profit_factor']:.2f}.")
                elif e and kind == "stock":
                    st.caption(f"Backtest expectation ({e['source']}): average {e['avg_net_pct_per_stock']:+.2f}% per stock "
                               "over 60 days — roughly breakeven to slightly negative.")
                t = trades[trades.kind == kind] if len(trades) else trades
                if len(t):
                    eq = t.groupby("date").net_pct.sum().cumsum()
                    fig = go.Figure(go.Scatter(x=pd.to_datetime(eq.index), y=eq.values, mode="lines+markers",
                                               line=dict(color=UP if eq.iloc[-1] >= 0 else DOWN, width=2)))
                    fig.update_layout(height=230, margin=dict(l=10, r=10, t=10, b=10), yaxis_title="Cumulative net %")
                    st.plotly_chart(fig, width="stretch")
            if len(trades):
                with st.expander(f"All {len(trades)} recorded trades"):
                    pick = st.selectbox("Symbol", ["All"] + sorted(trades.symbol.unique()), key="srt_j_sym")
                    tv = trades if pick == "All" else trades[trades.symbol == pick]
                    st.dataframe(tv.sort_values(["date", "entry_time"], ascending=False)
                                 .drop(columns=["kind"]).style.format(precision=2), hide_index=True, width="stretch")
                    st.download_button("Download journal CSV", tv.to_csv(index=False), "srt_journal.csv")
            if len(days):
                with st.expander("Day types recorded (including days SRT stood aside)"):
                    st.dataframe(days.sort_values(["date", "kind", "symbol"], ascending=[False, True, True]),
                                 hide_index=True, width="stretch")

    with tab_test:
        f = Path(__file__).parent / "srt_stats.json"
        st.subheader("NIFTY 50 — 9 years")
        if not f.exists():
            st.info("Run `python scripts/srt_research.py` to create the backtest.")
        else:
            o = json.loads(f.read_text())
            st.caption(f"NIFTY 50 5-minute bars, {o['data_from']} → {o['data_to']}, cost {o['cost_pct']:.2f}% per round trip. "
                       f"Rules chosen on data before {o['split']}; the test period was never used for tuning.")
            for per, title in (("test", f"Test period ({o['split'][:4]} onward) — the honest result"), ("full", "Full period")):
                st.markdown(f"**{title}**")
                tb = pd.DataFrame(o["periods"][per]).T[["net_pct", "max_dd_pct", "trades", "win_rate",
                                                         "profit_factor", "losing_days_pct", "worst_day_pct"]]
                tb.columns = ["Net %", "Max drawdown %", "Trades", "Win %", "Profit factor", "Losing days %", "Worst day %"]
                st.dataframe(tb.style.format({"Trades": "{:,.0f}"}, precision=2), width="stretch")
            c1, c2 = st.columns(2)
            yr = pd.Series(o["srt_by_year"])
            fig = go.Figure(go.Bar(x=yr.index, y=yr.values, marker_color=[UP if v >= 0 else DOWN for v in yr.values]))
            fig.update_layout(height=280, margin=dict(l=10, r=10, t=30, b=10), title="SRT net % by year")
            c1.plotly_chart(fig, width="stretch")
            eq = pd.Series(o["srt_equity"])
            fig = go.Figure(go.Scatter(x=pd.to_datetime(eq.index), y=eq.values, line=dict(color=UP, width=2)))
            fig.add_vline(x=pd.Timestamp(o["split"]).timestamp() * 1000, line=dict(color=NEUTRAL, dash="dash"),
                          annotation_text="test starts")
            fig.update_layout(height=280, margin=dict(l=10, r=10, t=30, b=10), title="SRT cumulative net %")
            c2.plotly_chart(fig, width="stretch")
            sens = " · ".join(f"{k}: {v:+.1f}%" for k, v in o["cost_sensitivity_test"].items())
            st.warning(f"**Not proven profitable on its own.** SRT loses far less than Heikin Ashi, but on the test "
                       f"period it is roughly breakeven, and costs matter a lot (test-period net by cost: {sens}).")
            rep = Path(__file__).parent / "reports" / "srt_research.md"
            if rep.exists():
                with st.expander("Full NIFTY research report"):
                    st.markdown(rep.read_text())

        st.subheader("NIFTY 50 stocks — 60-day test")
        fs = Path(__file__).parent / "srt_stock_stats.json"
        if not fs.exists():
            st.info("The stock test runs on GitHub Actions (mode `srt_stocks`). Results appear here after its first run.")
        else:
            so = json.loads(fs.read_text())
            a = so.get("aggregate", {})
            if not so.get("stocks"):
                st.info("The last stock test downloaded no data.")
            else:
                r0 = next(iter(so["results"].values()))
                st.caption(f"{so['stocks']} stocks · ≈ {r0['from']} → {r0['to']} · cost {so['cost_pct']:.2f}% per round trip · "
                           "same SRT rules, nothing re-tuned. 60 days can rule a stock out, not prove one is good.")
                ag = pd.DataFrame({n: a[k] for k, n in (("srt", "SRT"), ("ha_flip", "Heikin Ashi flip"),
                                                       ("ha_3confirm", "Heikin Ashi 3-confirm"))}).T
                ag.columns = ["Avg net % per stock", "Avg max drawdown %", "Total trades", "Stocks with profit"]
                st.dataframe(ag.style.format({"Total trades": "{:,.0f}", "Stocks with profit": "{:,.0f}"}, precision=2),
                             width="stretch")
                v = a.get("verdicts", {})
                k = st.columns(4)
                k[0].metric("Held up", v.get("held up", 0))
                k[1].metric("Only at 0.05% cost", v.get("only at low cost", 0))
                k[2].metric("Lost money", v.get("lost money", 0))
                k[3].metric("Too few trades", v.get("too few trades", 0))
                st.caption(f"SRT lost less than Heikin Ashi 3-confirm on {a.get('srt_beats_ha3_loss', 0)} of {so['stocks']} stocks.")
                rows = [{"Stock": s, "Verdict": r["verdict"], "SRT trades": r["srt"]["trades"],
                         "SRT win %": r["srt"]["win_rate"], "SRT net %": r["srt"]["net_pct"],
                         "SRT net @0.05%": r["srt"]["net_at_0.05"], "SRT max DD %": r["srt"]["max_dd_pct"],
                         "HA 3-confirm net %": r["ha_3confirm"]["net_pct"], "HA flip net %": r["ha_flip"]["net_pct"]}
                        for s, r in so["results"].items()]
                st.dataframe(pd.DataFrame(rows).style.format(precision=2), hide_index=True, width="stretch")

    with tab_how:
        st.markdown("""
| Step | Rule | Why |
|---|---|---|
| 1. Day filter | Today's **CPR** (from yesterday's high/low/close) is in the **narrowest 50%** of the last 60 days | Trend-following signals worked better on narrow-CPR days than on randomly chosen days, in both test periods. It does **not** mean a bigger or more one-way day — those moved slightly *less* |
| 2. Wait | Mark the **opening range** 09:15–09:45; no entries before 09:45 | The first 30 minutes are noisy |
| 3. Trend strength | **Efficiency ratio** (12 bars) ≥ 0.50 | Skips churning, back-and-forth price |
| 4. Entry | **BUY**: close above opening-range high *and* above session TWAP · **SELL**: mirror | Breakout on the right side of the day's average price |
| 5. Timing | No entries 12:00–13:15 (lunch lull) or after 13:30 on **expiry day** (NIFTY: weekly Tuesday · stocks: monthly) · max 2 entries a day | Avoids NSE-specific noise and over-trading |
| 6. Exit | Trailing stop **3.5 × ATR(14)**; everything closed by **15:10** | Lets trends run, no overnight risk |

**Stocks:** same rules; the CPR filter uses 2 years of daily prices, costs are 0.10% per round trip (vs 0.03% for NIFTY futures),
and only ~60 days of 5-minute data are available, so the stock test is much weaker than NIFTY's 9-year test.

TradingView version: `tradingview/srt_indicator.pine` in this repo. Rules and tests: `srt.py`,
`scripts/srt_research.py` (NIFTY), `scripts/srt_stock_research.py` (stocks).
""")


# ------------------------------------------------------------- risk manager

def rm_load():
    if "_rm_journal" not in st.session_state:
        try:
            st.session_state["_rm_journal"] = RM.normalize(STORE.load_journal())
            st.session_state["_rm_rules"] = RM.RiskRules.from_dict(STORE.load_rules())
            st.session_state["_rm_err"] = None
        except Exception as e:  # noqa: BLE001
            st.session_state["_rm_journal"] = RM.empty_journal()
            st.session_state["_rm_rules"] = RM.RiskRules()
            st.session_state["_rm_err"] = str(e)
    return st.session_state["_rm_journal"], st.session_state["_rm_rules"]


def rm_save_journal(j, msg):
    st.session_state["_rm_journal"] = RM.normalize(j)
    try:
        STORE.save_journal(j, msg)
        return True, None
    except Exception as e:  # noqa: BLE001
        return False, str(e)


def market_facts(symbol: str) -> dict:
    """Trend, market regime, pro score and results date for the checks."""
    if st.session_state.get("demo"):
        df, nifty, dres = demo_frame(D.to_yahoo(symbol)), demo_frame("^NSEI"), None
    else:
        df, nifty = get_history(D.to_yahoo(symbol), "2y"), get_history("^NSEI", "2y")
        dres = D.days_to_results(D.to_yahoo(symbol))
    out = {"days_to_results": dres}
    if not df.empty and len(df) > 210:
        d = A.add_indicators(df)
        last = d.iloc[-1]
        out.update(close=float(last["Close"]), sma50=float(last["SMA50"]),
                   sma200=float(last["SMA200"]), atr=float(last["ATR"]))
        if not nifty.empty and len(nifty) > 210:
            out["nifty_regime"] = int(PRO.regime(nifty).iloc[-1])
            try:
                out["pro_score"] = float(PRO.score(PRO.features(df, nifty)).iloc[-1])
            except Exception:
                pass
    return out


def page_risk():
    st.title("🛡️ Risk Manager")
    j, rules = rm_load()
    if STORE.configured():
        st.caption("Journal and rules are saved to your GitHub repo ('data' branch).")
    else:
        st.warning("Not saving yet — add a GitHub token in Streamlit Secrets (see README). "
                   "Until then trades are kept only while this page is open.", icon="💾")
    if st.session_state.get("_rm_err"):
        st.error(f"Couldn't load saved data: {st.session_state['_rm_err']}")

    ds, ms = RM.day_stats(j), RM.month_stats(j, rules)
    k = st.columns(4)
    k[0].metric("Trades today", f"{ds['trades_today']} / {rules.max_trades_day}")
    k[1].metric("Losses today", f"{ds['losses_today']} / {rules.max_losses_day}")
    k[2].metric("This month", f"₹{ms['pnl_month']:,.0f}", f"{ms['pnl_month_pct']:+.1f}%")
    k[3].metric("Open positions", f"{ds['open_positions']} / {rules.max_open}")
    if ds["losses_today"] >= rules.max_losses_day:
        st.error("🛑 Daily loss limit reached — no more trades today. Come back tomorrow.")
    elif ds["trades_today"] >= rules.max_trades_day:
        st.error("🛑 Daily trade limit reached — no more trades today.")
    if ms["pnl_month_pct"] <= -rules.monthly_loss_pct:
        st.error(f"⏸️ Down {abs(ms['pnl_month_pct']):.1f}% this month — trading paused until "
                 "next month. Review your journal.")

    t_check, t_journal, t_results, t_rules = st.tabs(
        ["✅ Check a trade", "📒 My journal", "📊 Results", "⚙️ My rules"])

    with t_check:
        a, b = st.columns([2, 1])
        symbol = a.text_input("Stock", value=st.session_state.get("symbol", "INFY"),
                              key="rm_symbol").strip().upper()
        side = b.radio("Side", ["BUY", "SELL"], horizontal=True, key="rm_side")
        facts = market_facts(symbol) if symbol else {}
        px, atr = facts.get("close"), facts.get("atr")
        if px:
            sgn = 1 if side == "BUY" else -1
            sug_stop = round(px - sgn * 1.5 * atr, 2) if atr else round(px * (1 - sgn * 0.03), 2)
            sug_tgt = round(px + sgn * 2 * abs(px - sug_stop), 2)
        else:
            sug_stop = sug_tgt = 0.0
        with st.form("rm_check"):
            c = st.columns(4)
            entry = c[0].number_input("Entry ₹", 0.0, value=float(px or 0.0), step=0.05, format="%.2f")
            stop = c[1].number_input("Stop-loss ₹", 0.0, value=float(sug_stop), step=0.05, format="%.2f",
                                     help="Suggested: 1.5 × the stock's normal daily move")
            target = c[2].number_input("Target ₹", 0.0, value=float(sug_tgt), step=0.05, format="%.2f")
            qty = c[3].number_input("Shares (0 = suggest)", 0, 1_000_000, 0, 1)
            go_ = st.form_submit_button("Check this trade", type="primary")
        if go_ and symbol and entry > 0:
            res = RM.check_trade(rules, j, side, entry, stop or None, target or None,
                                 int(qty) or None, facts)
            st.session_state["_rm_last"] = {"res": res, "symbol": symbol, "side": side,
                                            "entry": entry, "stop": stop, "target": target,
                                            "qty": int(qty) or res["size"]["qty"]}
        last = st.session_state.get("_rm_last")
        if last and last["symbol"] == symbol:
            res = last["res"]
            color = {"ALLOWED": UP, "CAUTION": "#f59e0b", "BLOCKED": DOWN}[res["verdict"]]
            icon = {"ALLOWED": "✅", "CAUTION": "⚠️", "BLOCKED": "🛑"}[res["verdict"]]
            st.markdown(f"<div style='border-left:6px solid {color};padding:10px 16px;"
                        f"background:rgba(100,116,139,.08);border-radius:6px'>"
                        f"<div style='font-size:28px;font-weight:800;color:{color}'>{icon} "
                        f"{res['verdict']}</div><div>{last['side']} {last['symbol']} · "
                        f"{last['qty']} shares · max loss ₹{last['qty'] * abs(last['entry'] - last['stop']):,.0f}"
                        f"</div></div>", unsafe_allow_html=True)
            for ch in res["checks"]:
                mark = "✅" if ch["ok"] else ("❔" if ch["ok"] is None else ("🛑" if ch["hard"] else "⚠️"))
                st.markdown(f"{mark} **{ch['rule']}** — {ch['detail']}")
            if res["verdict"] == "BLOCKED":
                st.error("This trade breaks your rules, so it can't be logged. "
                         "Fix the red items or skip it.")
            else:
                m1, m2 = st.columns([1, 2])
                mode = m1.radio("Type", ["Paper", "Real"], horizontal=True, key="rm_mode")
                notes = m2.text_input("Why this trade? (setup / reason)", key="rm_notes")
                if st.button(f"📝 Log {last['side']} {last['symbol']} in journal"):
                    nj = RM.add_trade(j, last["symbol"], last["side"], last["qty"], last["entry"],
                                      last["stop"], last["target"] or None, mode, notes)
                    ok, err = rm_save_journal(nj, f"Open {last['side']} {last['symbol']}")
                    st.session_state.pop("_rm_last", None)
                    (st.success if ok else st.warning)(
                        "Logged and saved." if ok else f"Logged for this session, but saving failed: {err}")
                    st.rerun()

    with t_journal:
        jj = st.session_state["_rm_journal"]
        open_t = jj[jj["Status"] == "Open"]
        st.markdown(f"**Open trades ({len(open_t)})**")
        if open_t.empty:
            st.caption("No open trades.")
        else:
            st.dataframe(open_t[["id", "Opened", "Symbol", "Side", "Qty", "Entry", "Stop", "Target",
                                 "Mode", "Notes"]], hide_index=True, width="stretch")
            with st.form("rm_close"):
                c = st.columns([2, 1, 1])
                labels = {f"#{int(r.id)} {r.Side} {r.Symbol} @ {r.Entry:,.2f}": int(r.id)
                          for r in open_t.itertuples()}
                pick = c[0].selectbox("Close trade", list(labels))
                exit_px = c[1].number_input("Exit ₹", 0.0, step=0.05, format="%.2f")
                cost = c[2].number_input("Costs %", 0.0, 1.0, 0.1, 0.05,
                                         help="Brokerage + taxes, round trip")
                if st.form_submit_button("Close trade") and exit_px > 0:
                    nj = RM.close_trade(jj, labels[pick], exit_px, cost)
                    ok, err = rm_save_journal(nj, f"Close {pick}")
                    if not ok:
                        st.warning(f"Closed for this session, but saving failed: {err}")
                    st.rerun()
        closed = jj[jj["Status"] == "Closed"].sort_values("Closed", ascending=False)
        st.markdown(f"**Closed trades ({len(closed)})**")
        if not closed.empty:
            st.dataframe(closed[["id", "Opened", "Closed", "Symbol", "Side", "Qty", "Entry", "Exit",
                                 "PnL", "PnL %", "Mode", "Notes"]].style.format(precision=2, na_rep="—")
                         .map(lambda v: f"color:{UP if v > 0 else DOWN}" if isinstance(v, (int, float))
                              and not pd.isna(v) else "", subset=["PnL", "PnL %"]),
                         hide_index=True, width="stretch")
            st.download_button("Download journal (CSV)", jj.to_csv(index=False).encode(),
                               "my_trades.csv", "text/csv")

    with t_results:
        jj = st.session_state["_rm_journal"]
        o = RM.overall(jj)
        if not o.get("closed"):
            st.info("Results appear after you close your first trade.")
        else:
            k = st.columns(5)
            k[0].metric("Closed trades", o["closed"])
            k[1].metric("Win rate", f"{o['win_rate']:.0f}%")
            k[2].metric("Total P&L", f"₹{o['total_pnl']:,.0f}")
            k[3].metric("Avg win / loss", f"₹{o['avg_win'] or 0:,.0f} / ₹{o['avg_loss'] or 0:,.0f}")
            k[4].metric("Profit factor", fmt(o["profit_factor"]))
            if o["avg_win"] and o["avg_loss"] and o["avg_win"] < abs(o["avg_loss"]):
                st.warning("Your average loss is bigger than your average win — "
                           "keep stops tight and let winners reach the target.")
            mode = st.radio("Show", ["All", "Paper", "Real"], horizontal=True, key="rm_res_mode")
            sub = jj if mode == "All" else jj[jj["Mode"] == mode]
            a, b = st.columns(2)
            a.markdown("**By week**")
            a.dataframe(RM.summary(sub, "W"), hide_index=True, width="stretch")
            b.markdown("**By month**")
            b.dataframe(RM.summary(sub, "M"), hide_index=True, width="stretch")

    with t_rules:
        with st.form("rm_rules"):
            c = st.columns(3)
            cap = c[0].number_input("Trading capital ₹", 1000.0, 1e9, float(rules.capital), 1000.0)
            rp = c[1].number_input("Max loss per trade %", 0.1, 5.0, float(rules.risk_pct), 0.1)
            mrr = c[2].number_input("Min reward : risk", 0.5, 5.0, float(rules.min_reward_risk), 0.5)
            c = st.columns(3)
            mtd = c[0].number_input("Max trades a day", 1, 20, int(rules.max_trades_day))
            mld = c[1].number_input("Stop after losses a day", 1, 10, int(rules.max_losses_day))
            mlp = c[2].number_input("Pause if month down %", 1.0, 50.0, float(rules.monthly_loss_pct), 0.5)
            c = st.columns(3)
            mo = c[0].number_input("Max open positions", 1, 50, int(rules.max_open))
            rd = c[1].number_input("Avoid results within days", 0, 30, int(rules.results_days))
            tr = c[2].checkbox("Buys only in uptrends", rules.require_trend)
            mk = c[2].checkbox("Buys only when NIFTY isn't falling", rules.require_market)
            if st.form_submit_button("Save rules"):
                nr = RM.RiskRules(capital=cap, risk_pct=rp, max_trades_day=int(mtd),
                                  max_losses_day=int(mld), monthly_loss_pct=mlp, max_open=int(mo),
                                  min_reward_risk=mrr, results_days=int(rd),
                                  require_trend=tr, require_market=mk)
                st.session_state["_rm_rules"] = nr
                try:
                    STORE.save_rules(nr.to_dict())
                    st.success("Rules saved.")
                except Exception as e:  # noqa: BLE001
                    st.warning(f"Rules applied for this session, but saving failed: {e}")
        st.caption("Tip: change rules only on weekends, never in the middle of a losing day.")


# -------------------------------------------------------- balanced intraday page

def page_balanced_intraday():
    st.title("⚖️ Balanced intraday strategy")
    st.caption("5-minute VWAP pullback research · NSE cash · paper trading only · no orders")
    symbol = st.text_input("NSE stock", value=st.session_state.get("symbol", "INFY"),
                           key="balanced_symbol").strip().upper()
    if not symbol:
        return
    ticker = D.to_yahoo(symbol)
    raw = get_intraday(ticker)
    nifty = get_intraday("^NSEI")
    if raw.empty or len(raw) < 100:
        st.warning("Not enough 5-minute history. Load several complete sessions before evaluating this setup.")
        return
    quality = SC.quality_report(raw)
    nq = SC.quality_report(nifty) if not nifty.empty else {"ok": False, "issues": ["NIFTY candles unavailable"]}
    if not quality["ok"] or not nq["ok"]:
        st.error("Candle validation failed. " + " · ".join(quality["issues"] + nq["issues"]))
        return
    p = BI.Params()
    d = BI.prepare(raw, nifty)
    trades = BI.backtest(d, p, symbol)
    m = BI.metrics(trades)
    regime = IR.classify_regime(nifty)
    session_count = int(d.Day.nunique())
    st.markdown("#### Market regime filter")
    rc = st.columns(3)
    rc[0].metric("NIFTY regime", regime["regime"])
    rc[1].metric("Regime bias", {1: "Bullish", -1: "Bearish", 0: "Neutral / unavailable"}.get(regime["bias"], "Neutral"))
    rc[2].metric("Median 5m range", fmt(regime.get("volatility_pct"), 2, suffix="%"))
    st.caption(regime["reason"])
    if session_count < 20:
        st.warning(f"Only {session_count} trading sessions are available. Same-slot RVOL and performance statistics are preliminary; collect at least 20 complete sessions, preferably several months of broker-grade candles, before evaluating the strategy.")
    last_day = d.Day.iloc[-1]
    today = d[d.Day == last_day]
    sig = BI.signal_frame(d, p).loc[today.index]
    hits = sig[sig != 0]
    last = today.iloc[-1]
    # Export only completed Balanced Intraday BUY signals from the current loaded session.
    # This is a signal/plan feed, not a broker execution feed.
    export_rows = []
    if len(hits):
        prev_close_all = d.Close.shift(1)
        tr_all = pd.concat([
            d.High - d.Low,
            (d.High - prev_close_all).abs(),
            (d.Low - prev_close_all).abs(),
        ], axis=1).max(axis=1)
        atr_all = tr_all.rolling(14, min_periods=14).mean()
        for export_time, export_side in hits.items():
            if int(export_side) <= 0:
                continue
            export_bar = d.loc[export_time]
            export_atr = float(atr_all.loc[export_time])
            if not np.isfinite(export_atr) or export_atr <= 0:
                continue
            export_plan = MPRX.build_plan(
                {"High": float(export_bar.High), "Low": float(export_bar.Low),
                 "Close": float(export_bar.Close)},
                "BUY", export_atr, symbol=symbol,
            )
            stamp = pd.Timestamp(export_time)
            if stamp.tzinfo is None:
                stamp = stamp.tz_localize("Asia/Kolkata")
            export_verdict = "BALANCED BUY SIGNAL"
            export_rows.append(MPRXEXP.build_signal_record(
                symbol=symbol, timeframe="5m", signal_time=stamp.isoformat(),
                decision_result={"verdict": export_verdict},
                plan_result={"verdict": export_verdict, "status": export_plan["status"],
                             "reason": export_plan["reason"], "execution": export_plan},
                signal_bar={"High": float(export_bar.High), "Low": float(export_bar.Low),
                            "Close": float(export_bar.Close)},
                source="Market Analyser / Balanced Intraday",
            ))
    if export_rows:
        st.download_button(
            "Download current-session MPR-X signal feed (JSON)",
            MPRXEXP.export_json(export_rows).encode("utf-8"),
            file_name=f"{symbol.lower()}_mprx_signals.json",
            mime="application/json",
            key=f"mprx_signal_json_{symbol}_{last_day}",
        )
        st.download_button(
            "Download current-session MPR-X signal feed (CSV)",
            MPRXEXP.export_csv(export_rows).encode("utf-8"),
            file_name=f"{symbol.lower()}_mprx_signals.csv",
            mime="text/csv",
            key=f"mprx_signal_csv_{symbol}_{last_day}",
        )
        st.caption("Publishing writes this research feed to the repository's separate data branch. That branch is public because this repository is public.")
        if st.button("Publish these signals to TradeTested feed", key=f"publish_mprx_{symbol}_{last_day}",
                     disabled=not STORE.configured()):
            try:
                feed_path = "mprx/signals.json"
                existing_text, _ = STORE.read_file(feed_path)
                existing = json.loads(existing_text) if existing_text else {}
                existing_rows = existing.get("signals", []) if isinstance(existing, dict) else []
                by_id = {str(row.get("signal_id")): row for row in existing_rows
                         if isinstance(row, dict) and row.get("signal_id")}
                for row in export_rows:
                    by_id[str(row["signal_id"])] = row
                merged_rows = sorted(by_id.values(), key=lambda row: str(row.get("signal_time", "")))[-500:]
                STORE.write_file(feed_path, MPRXEXP.export_json(merged_rows),
                                 f"Publish MPR-X research signals for {symbol}")
                st.success(f"Published {len(export_rows)} current-session signal record(s). TradeTested will display them after its next site build.")
            except Exception as exc:
                st.error(f"Could not publish the MPR-X feed: {exc}")
        if not STORE.configured():
            st.info("Publishing is disabled until GitHub storage is configured in Streamlit Secrets. No signal data has been published.")
    else:
        st.caption("No completed Balanced Intraday BUY signals with a valid ATR are available for export in the loaded session.")
    c = st.columns(5)
    c[0].metric("Latest price", fmt(last.Close, prefix="₹"))
    c[1].metric("VWAP", fmt(last.VWAP, prefix="₹"))
    c[2].metric("EMA trend", "Bullish" if last.EMA9 > last.EMA20 else "Bearish")
    c[3].metric("NIFTY filter", "Aligned" if last.NiftySide != 0 else "Not aligned")
    c[4].metric("Same-slot RVOL", fmt(last.RVOL, 2, suffix="×"))

    # MPR-X trigger plan and manually confirmed paper position tracking.
    st.markdown("#### MPR-X trigger plan (paper research)")
    st.caption("Completed OHLC bars only. A trigger touch is not a fill; position tracking starts only after you manually confirm a paper fill.")
    if len(hits) and int(hits.iloc[-1]) > 0:
        signal_time = hits.index[-1]
        signal_bar = d.loc[signal_time]
        previous_close = d.Close.shift(1)
        true_range = pd.concat([
            d.High - d.Low,
            (d.High - previous_close).abs(),
            (d.Low - previous_close).abs(),
        ], axis=1).max(axis=1)
        atr_value = float(true_range.rolling(14, min_periods=14).mean().loc[signal_time])
        if not np.isfinite(atr_value) or atr_value <= 0:
            st.warning("MPR-X plan unavailable: not enough completed candles to calculate ATR.")
        else:
            try:
                mprx_plan = MPRX.build_plan(
                    {"High": float(signal_bar.High), "Low": float(signal_bar.Low),
                     "Close": float(signal_bar.Close)},
                    "BUY", atr_value, symbol=symbol,
                )
                if mprx_plan["status"] == "REJECTED":
                    st.error("MPR-X rejected this setup: " + mprx_plan["reason"])
                else:
                    monitor = {"status": "WAITING", "reason": "No later completed bar has reached the trigger."}
                    later_bars = d.loc[d.index > signal_time]
                    checked_time = None
                    for bar_time, bar in later_bars.iterrows():
                        monitor = MPRX.monitor_entry_bar(
                            mprx_plan,
                            {"High": float(bar.High), "Low": float(bar.Low),
                             "Close": float(bar.Close)},
                            bar_time.to_pydatetime() if hasattr(bar_time, "to_pydatetime") else bar_time,
                        )
                        checked_time = bar_time
                        if monitor["status"] != "WAITING":
                            break
                    st.info(f"Signal candle: {signal_time:%d %b %Y %H:%M} IST · entry status: {monitor['status']}")
                    pm = st.columns(5)
                    pm[0].metric("Entry trigger", fmt(mprx_plan["entry_trigger"], 2, prefix="₹"))
                    pm[1].metric("Max entry", fmt(mprx_plan["entry_limit"], 2, prefix="₹"))
                    pm[2].metric("Stop-loss", fmt(mprx_plan["stop_loss"], 2, prefix="₹"))
                    pm[3].metric("Target 1", fmt(mprx_plan["target1"], 2, prefix="₹"))
                    pm[4].metric("Target 2", fmt(mprx_plan["target2"], 2, prefix="₹"))
                    st.caption(monitor["reason"])
                    st.caption(f"Risk {mprx_plan['risk_pct']:.3f}% · entry cutoff {mprx_plan['last_entry_time']} IST · no orders are sent.")

                    position_key = f"_mprx_paper_position_{symbol}_{signal_time.strftime('%Y%m%d_%H%M')}"
                    cursor_key = position_key + "_cursor"
                    if position_key not in st.session_state:
                        if monitor["status"] == "TRIGGER TOUCHED" and checked_time == d.index[-1]:
                            st.markdown("**Manually confirm paper entry**")
                            fill_price = st.number_input(
                                "Paper fill price (₹)", min_value=0.05,
                                value=float(mprx_plan["entry_trigger"]), step=0.05,
                                key=position_key + "_fill",
                            )
                            quantity = st.number_input(
                                "Paper quantity (shares)", min_value=1, value=1, step=1,
                                key=position_key + "_quantity",
                            )
                            if st.button("Confirm paper position", key=position_key + "_confirm"):
                                confirmed = MPRX.confirm_fill(mprx_plan, float(fill_price))
                                if confirmed["accepted"]:
                                    st.session_state[position_key] = MPRX.create_position_state(
                                        confirmed, int(quantity)
                                    )
                                    st.session_state[cursor_key] = d.index[-1]
                                    st.success("Paper position created in this app session. No broker order was placed.")
                                else:
                                    st.error("Paper fill rejected: " + confirmed["reason"])
                        elif monitor["status"] == "TRIGGER TOUCHED":
                            st.caption("A previous candle touched the trigger. For safety, manual paper confirmation is offered only when the latest completed candle is the trigger candle.")
                    position = st.session_state.get(position_key)
                    if position:
                        cursor = st.session_state.get(cursor_key, signal_time)
                        new_bars = d.loc[d.index > cursor]
                        for bar_time, bar in new_bars.iterrows():
                            bar_atr = float(true_range.rolling(14, min_periods=14).mean().loc[bar_time])
                            position = MPRX.monitor_position_bar(
                                position,
                                {"High": float(bar.High), "Low": float(bar.Low),
                                 "Close": float(bar.Close)},
                                bar_time.to_pydatetime() if hasattr(bar_time, "to_pydatetime") else bar_time,
                                atr=bar_atr if np.isfinite(bar_atr) and bar_atr > 0 else None,
                            )
                            st.session_state[position_key] = position
                            st.session_state[cursor_key] = bar_time
                            if position["status"] != "OPEN":
                                break
                        st.markdown("**Paper position tracker**")
                        st.info(f"{position['status']} · {position.get('event', 'OPEN')}")
                        pc = st.columns(5)
                        pc[0].metric("Entry", fmt(position["entry"], 2, prefix="₹"))
                        pc[1].metric("Current stop", fmt(position["stop_loss"], 2, prefix="₹"))
                        pc[2].metric("Target 1", fmt(position["target1"], 2, prefix="₹"))
                        pc[3].metric("Target 2", fmt(position["target2"], 2, prefix="₹"))
                        pc[4].metric("Quantity", position["quantity"])
                        st.caption(position["reason"])
                        st.caption("Target 1 is a milestone only; no partial quantity or exit is assumed. Confirm all actual executions independently.")
            except (KeyError, TypeError, ValueError) as exc:
                st.warning(f"MPR-X could not build or monitor this plan: {exc}")
    elif len(hits) and int(hits.iloc[-1]) < 0:
        st.info("Latest Balanced VWAP signal is SELL. This MPR-X dashboard panel is currently BUY-only; no short plan is displayed.")
    else:
        st.caption("No completed BUY signal in the latest session, so no MPR-X plan is available.")
    # Separate MPR-X completed-trade journal; never mixes with the general Risk Manager journal.
    st.markdown("#### MPR-X trade journal & performance")
    if "_mprx_journal" not in st.session_state:
        loaded = None
        if STORE.configured():
            try:
                saved_text, _saved_sha = STORE.read_file("journal/mprx_trades.csv")
                if saved_text:
                    from io import StringIO
                    loaded = pd.read_csv(StringIO(saved_text))
            except Exception as exc:
                st.warning(f"Could not load saved MPR-X journal: {exc}")
        st.session_state["_mprx_journal"] = MPRXJ.normalize(loaded)
    journal = MPRXJ.normalize(st.session_state["_mprx_journal"])
    with st.expander("Add a completed paper trade", expanded=journal.empty):
        with st.form("mprx_add_closed_trade"):
            j1, j2, j3 = st.columns(3)
            j_symbol = j1.text_input("Symbol", value=str(symbol).upper())
            j_side = j2.selectbox("Side", ["BUY", "SELL"])
            j_qty = j3.number_input("Quantity", min_value=1, value=1, step=1)
            j4, j5, j6 = st.columns(3)
            j_entry = j4.number_input("Entry price (₹)", min_value=0.05, value=max(0.05, float(last.Close)), step=0.05)
            j_exit = j5.number_input("Exit price (₹)", min_value=0.05, value=max(0.05, float(last.Close)), step=0.05)
            default_stop = max(0.05, float(last.Close) * (0.995 if j_side == "BUY" else 1.005))
            j_stop = j6.number_input("Initial stop (₹)", min_value=0.05, value=default_stop, step=0.05)
            j7, j8, j9 = st.columns(3)
            j_t1 = j7.number_input("Target 1 (₹, optional)", min_value=0.0, value=0.0, step=0.05)
            j_t2 = j8.number_input("Target 2 (₹, optional)", min_value=0.0, value=0.0, step=0.05)
            j_cost = j9.number_input("Round-trip costs (% of entry value)", min_value=0.0, max_value=5.0, value=0.10, step=0.05)
            j_notes = st.text_input("Setup / execution notes")
            submitted = st.form_submit_button("Save completed paper trade")
        if submitted:
            try:
                new_journal = MPRXJ.add_closed_trade(
                    journal, j_symbol, j_side, int(j_qty), float(j_entry), float(j_exit),
                    float(j_stop), target1=float(j_t1) if j_t1 > 0 else None,
                    target2=float(j_t2) if j_t2 > 0 else None,
                    cost_pct=float(j_cost), mode="Paper", notes=j_notes,
                )
                st.session_state["_mprx_journal"] = new_journal
                if STORE.configured():
                    try:
                        STORE.write_file("journal/mprx_trades.csv", new_journal.to_csv(index=False),
                                         f"Add MPR-X paper trade {j_symbol.upper()}")
                        st.success("Paper trade saved to the GitHub data branch.")
                    except Exception as exc:
                        st.warning(f"Trade added to this session, but GitHub save failed: {exc}")
                else:
                    st.success("Paper trade added to this session. Configure GitHub journal storage for persistence.")
                st.rerun()
            except (TypeError, ValueError) as exc:
                st.error(f"Trade not added: {exc}")

    journal = MPRXJ.normalize(st.session_state["_mprx_journal"])
    mode_filter = st.radio("Journal view", ["All", "Paper"], horizontal=True, key="mprx_journal_mode")
    metrics = MPRXJ.analytics(journal, mode_filter)
    if metrics["trades"] == 0:
        st.info("No completed MPR-X trades recorded yet. Add completed paper trades to build reliable statistics.")
    else:
        jm = st.columns(6)
        jm[0].metric("Closed trades", metrics["trades"])
        jm[1].metric("Win rate", f"{metrics['win_rate_pct']:.1f}%")
        jm[2].metric("Net P&L", fmt(metrics["net_pnl"], 2, prefix="₹"))
        jm[3].metric("Profit factor", fmt(metrics["profit_factor"], 2))
        jm[4].metric("Expectancy", fmt(metrics["expectancy_r"], 2, suffix="R"))
        jm[5].metric("Max drawdown", fmt(metrics["max_drawdown"], 2, prefix="₹"))
        st.caption(f"Gross P&L {fmt(metrics['gross_pnl'], 2, prefix='₹')} · estimated costs {fmt(metrics['costs'], 2, prefix='₹')} · average trade {fmt(metrics['avg_trade'], 2, prefix='₹')}. Profit factor is unavailable when there are no losing trades.")
        st.markdown("**Performance by week**")
        st.dataframe(MPRXJ.period_summary(journal, "W"), hide_index=True, width="stretch")
        st.markdown("**Performance by symbol**")
        st.dataframe(MPRXJ.symbol_summary(journal), hide_index=True, width="stretch")
        st.dataframe(journal.sort_values("Closed", ascending=False), hide_index=True, width="stretch")
        st.download_button("Download MPR-X journal CSV", journal.to_csv(index=False).encode("utf-8"),
                           "mprx_paper_journal.csv", "text/csv")
    st.caption("Journal metrics use manually recorded completed trades and estimated round-trip costs. Small samples are descriptive, not evidence of a profitable edge.")

    if len(hits):
        side = PUB.say("BUY") if hits.iloc[0] > 0 else PUB.say("SELL")
        st.success(f"{side} detected at {hits.index[0]:%H:%M}. Confirm the next candle and broker price; this is a research signal, not an order.")
    else:
        st.info(f"{PUB.say('NO TRADE')}: no fully confirmed VWAP pullback setup in the latest session.")
    st.markdown("#### Historical sample on the candles currently available")
    k = st.columns(5)
    k[0].metric("Trades", m["trades"])
    k[1].metric("Win rate", fmt(m["win_rate_pct"], 1, suffix="%"))
    k[2].metric("Profit factor", fmt(m["profit_factor"], 2))
    k[3].metric("Net expectancy / trade", fmt(m["expectancy_pct"], 3, suffix="%"))
    k[4].metric("Max drawdown", fmt(m["max_drawdown_pct"], 2, suffix="%"))
    st.caption("This is a descriptive result on the candles currently available, not proof of an edge. The rolling windows below are chronological slices; they do not optimize parameters on training data.")
    if not trades.empty:
        st.markdown("#### Cost sensitivity")
        st.caption("Net results recalculated from gross trade returns under alternative estimated round-trip costs.")
        st.dataframe(IR.cost_sensitivity(trades), hide_index=True, width="stretch")
    with st.expander("Position size calculator (paper planning only)"):
        z1, z2, z3, z4 = st.columns(4)
        capital = z1.number_input("Capital (₹)", min_value=1000.0, value=100000.0, step=5000.0, key="bi_capital")
        risk_pct = z2.number_input("Risk per trade (%)", min_value=0.05, max_value=2.0, value=0.5, step=0.05, key="bi_risk_pct")
        entry_px = z3.number_input("Planned entry (₹)", min_value=0.05, value=float(last.Close), step=1.0, key="bi_entry")
        stop_px = z4.number_input("Planned stop (₹)", min_value=0.01, value=float(last.Close * 0.995), step=1.0, key="bi_stop")
        try:
            sizing = IR.position_size(capital, risk_pct, entry_px, stop_px, max_notional_pct=100)
            scols = st.columns(4)
            scols[0].metric("Shares", sizing["shares"])
            scols[1].metric("Risk budget", fmt(sizing["risk_budget"], 2, prefix="₹"))
            scols[2].metric("Estimated stop risk", fmt(sizing["estimated_risk"], 2, prefix="₹"))
            scols[3].metric("Position value", fmt(sizing["notional"], 2, prefix="₹"))
            if sizing["shares"] == 0:
                st.warning("No whole share fits the selected risk and capital limits.")
        except ValueError as exc:
            st.error(str(exc))
    wf = BI.walk_forward(trades, train_days=20, test_days=5)
    if not wf.empty:
        st.markdown("#### Chronological test windows")
        st.dataframe(wf, hide_index=True, width="stretch")
    if not trades.empty:
        st.markdown("#### Paper-trade log")
        st.dataframe(trades, hide_index=True, width="stretch")
    with st.expander("Strategy rules and risk assumptions"):
        st.markdown("""
- NIFTY and stock must agree on VWAP direction.
- EMA 9/20 separation and VWAP slope must confirm a directional session.
- RSI, same-time-slot relative volume (≥1.2×), and a VWAP retest/reclaim are required.
- Avoid chasing when price is more than 0.60% from VWAP; one signal per symbol per day.
- Entry is next 5-minute candle open; target defaults to 1.5R; stop beyond the signal candle/VWAP buffer.
- Setups with stop distance above 1% are skipped. Estimated round-trip costs are 0.15%.
- If stop and target are touched in one candle, stop is counted first.
""")
    st.caption("No live execution. Validate all candles and actual charges with your broker before any real-money use.")


# ------------------------------------------------------------- strategy lab

@st.cache_data(ttl=900, show_spinner=False)
def _cached_mprx_yahoo_pair(stock_ticker: str, start_date, end_date):
    """Cache Yahoo 5-minute stock/NIFTY downloads for 15 minutes."""
    return MPRXY.download_pair(stock_ticker, "^NSEI", start_date, end_date)


def page_strategy_lab():
    st.title("🧪 Intraday strategy lab")
    st.caption("Compare LTR, Balanced VWAP and MPR-X using Yahoo Finance 5-minute candles or matching CSV uploads. Research and paper testing only.")
    st.warning("No live orders are placed. Yahoo intraday history is limited; data availability and completeness are not guaranteed. Estimated costs are not exact broker charges.")

    source = st.radio("Historical data source", ["Yahoo Finance (5-minute)", "Upload CSV files"],
                      horizontal=True, key="lab_data_source")
    symbol = st.text_input("Stock symbol", value=st.session_state.get("symbol", "INFY"), key="lab_symbol").strip().upper()
    cost_pct = st.number_input("Estimated round-trip cost (%)", min_value=0.0, max_value=2.0, value=0.15, step=0.05, key="lab_cost")

    stock_file = nifty_file = None
    if source == "Yahoo Finance (5-minute)":
        today_ist = pd.Timestamp.now(tz="Asia/Kolkata").date()
        min_day = today_ist - pd.Timedelta(days=59)
        dc1, dc2 = st.columns(2)
        start_date = dc1.date_input("Start date (Yahoo intraday window)",
                                    value=today_ist - pd.Timedelta(days=29),
                                    min_value=min_day, max_value=today_ist, key="lab_yahoo_start")
        end_date = dc2.date_input("End date", value=today_ist, min_value=min_day,
                                  max_value=today_ist, key="lab_yahoo_end")
        st.caption("Yahoo 5-minute history is generally limited to about 60 calendar days. Choose a range within that window.")
    else:
        c1, c2 = st.columns(2)
        stock_file = c1.file_uploader("Stock 5-minute CSV", type=["csv"], key="ltr_stock_csv")
        nifty_file = c2.file_uploader("NIFTY 5-minute CSV", type=["csv"], key="ltr_nifty_csv")

    def read_uploaded_csv(upload, label):
        frame = pd.read_csv(upload)
        timestamp_col = next((col for col in frame.columns
                              if str(col).strip().lower() in {"timestamp", "datetime", "date", "time"}), None)
        if timestamp_col is None:
            raise ValueError(f"{label}: CSV needs a timestamp, datetime, date or time column.")
        frame[timestamp_col] = pd.to_datetime(frame[timestamp_col], errors="coerce")
        if frame[timestamp_col].isna().any():
            raise ValueError(f"{label}: some timestamps could not be parsed.")
        frame = frame.set_index(timestamp_col).sort_index()
        frame.columns = [str(col).strip().title() for col in frame.columns]
        required = {"Open", "High", "Low", "Close", "Volume"}
        missing = required - set(frame.columns)
        if missing:
            raise ValueError(f"{label}: missing columns: {', '.join(sorted(missing))}.")
        return frame

    if source == "Upload CSV files" and (not stock_file or not nifty_file):
        st.info("Upload both CSV files to run the comparison. Keep timestamps in the same timezone and use matching 5-minute intervals.")
        st.markdown("CSV format: timestamp, Open, High, Low, Close, Volume.")
        return

    if st.button("Run strategy comparison", type="primary", key="run_strategy_lab"):
        try:
            if source == "Yahoo Finance (5-minute)":
                if start_date > end_date:
                    st.error("Start date must be on or before end date.")
                    return
                if (end_date - start_date).days > 58:
                    st.error("Choose a maximum 59-calendar-day date span for Yahoo 5-minute history.")
                    return
                yahoo_ticker = D.to_yahoo(symbol or "INFY")
                pair = _cached_mprx_yahoo_pair(yahoo_ticker, str(start_date), str(end_date))
                stock_raw, nifty_raw = pair["stock"], pair["nifty"]
                if stock_raw.empty or nifty_raw.empty or pair["shared_candles"] == 0:
                    st.error("Yahoo did not return matching stock and NIFTY 5-minute candles for this range. Try a more recent range or upload CSVs.")
                    return
                st.caption(f"Yahoo tickers: {yahoo_ticker} and ^NSEI · Shared 5-minute candles: {pair['shared_candles']}")
            else:
                stock_raw = read_uploaded_csv(stock_file, "Stock file")
                nifty_raw = read_uploaded_csv(nifty_file, "NIFTY file")
            data_quality = MPRXQ.assess_pair(stock_raw, nifty_raw, symbol or "Stock", "NIFTY")
            quality_rows = []
            for item in (data_quality["stock"], data_quality["benchmark"]):
                quality_rows.append({
                    "Instrument": item["label"], "Status": item["status"],
                    "Candles": item["rows"], "Sessions": item["sessions"],
                    "Duplicates": item["duplicates"], "Missing 5m bars": item["missing_intervals"],
                    "Out of session": item["out_of_session"], "Off grid": item["off_grid"],
                })
            st.markdown("#### MPR-X data quality gate")
            st.dataframe(pd.DataFrame(quality_rows), hide_index=True, width="stretch")
            st.caption(
                f"Exact stock/NIFTY timestamp overlap: {data_quality['alignment_pct']:.1f}% "
                f"({data_quality['shared_timestamps']} shared of {data_quality['union_timestamps']} unique timestamps). "
                "No missing candles or exchange holidays are fabricated."
            )
            if data_quality["status"] == "REJECT":
                st.error("MPR-X data-quality gate rejected this sample. Correct the structural issues before backtesting.")
                for issue in data_quality["issues"]:
                    st.write(f"• {issue}")
                return
            if data_quality["status"] == "WARNING":
                st.warning("Data-quality warnings found. Results may be affected by gaps or stock/NIFTY timestamp differences.")
                for issue in data_quality["issues"]:
                    st.write(f"• {issue}")
            else:
                st.success("MPR-X structural data checks passed. This does not prove that the source prices are accurate or the session is complete.")

            stock_quality = SC.quality_report(stock_raw)
            nifty_quality = SC.quality_report(nifty_raw)
            problems = stock_quality.get("issues", []) + nifty_quality.get("issues", [])
            if not stock_quality.get("ok", False) or not nifty_quality.get("ok", False):
                st.error("Candle validation failed: " + " · ".join(problems))
                return
            stock_days = set(pd.DatetimeIndex(stock_raw.index).normalize())
            nifty_days = set(pd.DatetimeIndex(nifty_raw.index).normalize())
            common_days = stock_days & nifty_days
            if not common_days:
                st.error("The stock and NIFTY files have no matching trading dates.")
                return
            stock_raw = stock_raw[stock_raw.index.normalize().isin(common_days)]
            nifty_raw = nifty_raw[nifty_raw.index.normalize().isin(common_days)]

            ltr_params = LTR.Params(cost_pct=float(cost_pct))
            ltr_data = LTR.prepare(stock_raw, nifty_raw)
            ltr_trades = LTR.backtest(ltr_data, ltr_params, symbol or "STOCK")
            vwap_params = BI.Params(cost_pct=float(cost_pct))
            vwap_data = BI.prepare(stock_raw, nifty_raw)
            vwap_trades = BI.backtest(vwap_data, vwap_params, symbol or "STOCK")
            mprx_result = MPRXBT.run_backtest(
                vwap_data, strategy_params=vwap_params, symbol=symbol or "STOCK",
                cost_pct=float(cost_pct),
            )

            ltr_metrics = LTR.metrics(ltr_trades)
            vwap_metrics = BI.metrics(vwap_trades)
            mprx_metrics = mprx_result["metrics"]
            st.success(f"Comparison completed on {len(common_days)} shared sessions.")
            if len(common_days) < 20:
                st.warning(f"Only {len(common_days)} shared sessions. Treat all performance figures as preliminary; several months of complete broker-grade candles are preferable.")

            summary = pd.DataFrame([
                {"Strategy": "Liquidity Trap Reversal", **ltr_metrics},
                {"Strategy": "Balanced VWAP Pullback", **vwap_metrics},
            ])
            st.subheader("Side-by-side performance")
            display_cols = ["Strategy", "trades", "trading_days", "win_rate_pct", "profit_factor", "expectancy_pct", "max_drawdown_pct"]
            summary = summary.reindex(columns=display_cols)
            st.dataframe(summary.rename(columns={
                "trades": "Trades", "trading_days": "Trading days", "win_rate_pct": "Win rate %",
                "profit_factor": "Profit factor", "expectancy_pct": "Net expectancy %",
                "max_drawdown_pct": "Max drawdown %"
            }).style.format({"Win rate %": "{:.1f}", "Profit factor": "{:.2f}",
                             "Net expectancy %": "{:.3f}", "Max drawdown %": "{:.2f}"}),
                hide_index=True, width="stretch")

            st.subheader("MPR-X execution simulation")
            st.caption("Same Balanced VWAP signals, but with MPR-X trigger/limit entry, structural stop, 1R/2R targets and post-Target-1 ATR trailing. Ambiguous candles are excluded, not guessed.")
            mc = st.columns(5)
            mc[0].metric("MPR-X trades", mprx_metrics["trades"])
            mc[1].metric("Win rate", f'{mprx_metrics["win_rate_pct"]:.1f}%')
            mc[2].metric("Net P&L / unit", fmt(mprx_metrics["net_pnl"], 2, prefix="₹"))
            mc[3].metric("Profit factor", fmt(mprx_metrics["profit_factor"], 2))
            mc[4].metric("Ambiguous", mprx_metrics["ambiguous"])
            if not mprx_result["trades"].empty:
                st.dataframe(mprx_result["trades"], hide_index=True, width="stretch")
                st.download_button(
                    "Download MPR-X trades CSV",
                    mprx_result["trades"].to_csv(index=False).encode("utf-8"),
                    file_name=f"{symbol or 'stock'}_mprx_backtest.csv", mime="text/csv",
                )
            if not mprx_result["diagnostics"].empty:
                with st.expander("MPR-X signal diagnostics"):
                    st.dataframe(mprx_result["diagnostics"], hide_index=True, width="stretch")
                    st.download_button(
                        "Download MPR-X diagnostics CSV",
                        mprx_result["diagnostics"].to_csv(index=False).encode("utf-8"),
                        file_name=f"{symbol or 'stock'}_mprx_diagnostics.csv", mime="text/csv",
                    )
            st.caption("MPR-X figures are per share/unit, not account-level returns. Cost is an estimate; ambiguous OHLC sequences are omitted.")

            st.subheader("Cost sensitivity")
            cost_table = pd.concat([
                LTR.cost_sensitivity(ltr_trades).assign(Strategy="LTR"),
                IR.cost_sensitivity(vwap_trades).assign(Strategy="Balanced VWAP"),
            ], ignore_index=True)
            if not cost_table.empty:
                st.dataframe(cost_table[["Strategy", "Cost %", "Win rate %", "Expectancy %", "Profit factor"]].style.format(
                    {"Cost %": "{:.2f}", "Win rate %": "{:.1f}", "Expectancy %": "{:.3f}", "Profit factor": "{:.2f}"}),
                    hide_index=True, width="stretch")

            with st.expander("LTR trade log"):
                st.dataframe(ltr_trades, hide_index=True, width="stretch")
                if not ltr_trades.empty:
                    st.download_button("Download LTR trades CSV", ltr_trades.to_csv(index=False).encode("utf-8"),
                                       file_name=f"{symbol or 'stock'}_ltr_trades.csv", mime="text/csv")
            with st.expander("Balanced VWAP trade log"):
                st.dataframe(vwap_trades, hide_index=True, width="stretch")
                if not vwap_trades.empty:
                    st.download_button("Download VWAP trades CSV", vwap_trades.to_csv(index=False).encode("utf-8"),
                                       file_name=f"{symbol or 'stock'}_vwap_trades.csv", mime="text/csv")
            st.caption("Both strategies use the same uploaded stock/NIFTY sessions and selected estimated cost. Their entry/exit rules differ. This is a historical simulation, not a prediction or evidence of future profitability.")
        except Exception as exc:
            st.error(f"Could not run comparison: {exc}")
            st.info("Check CSV headers and ensure timestamps, OHLC prices and volume are valid.")

# ------------------------------------------------------------- momentum page

def page_momentum():
    st.title("📈 Momentum portfolio")
    root = Path(__file__).resolve().parent
    sf = root / "momentum_stats.json"
    js = json.loads(sf.read_text()) if sf.exists() else None
    if not js or "params" not in js:
        st.info("The first momentum test hasn't finished yet. It runs on GitHub and this page "
                "fills in automatically when it's done.")
        return
    p = MOM.params_from(js["params"])
    st.markdown(
        f"**How it works:** on the last trading day of each month, hold the **{p.top_n} strongest "
        f"stocks** (biggest rise over the past {p.lookback_m} months, skipping the latest month"
        f"{', adjusted for how bumpy they were' if p.risk_adj else ''}) that are above their "
        f"200-day average, in **equal amounts**. "
        + ("When NIFTY falls below its 200-day average, **move to cash**." if p.regime
           else "Always stay invested.")
        + " Check once a month — no daily watching.")

    o = js.get("out_of_sample") or {}
    ni = o.get("nifty") or {}
    if o:
        st.markdown(f"#### Test on unseen years ({o['start'][:4]}–{o['end'][:4]})")
        k = st.columns(4)
        k[0].metric("Momentum per year", fmt(o.get("cagr_pct"), 1, suffix="%"),
                    f"{o['cagr_pct'] - ni['cagr_pct']:+.1f}% vs NIFTY" if ni.get("cagr_pct") is not None else None)
        k[1].metric("NIFTY per year", fmt(ni.get("cagr_pct"), 1, suffix="%"))
        k[2].metric("Worst fall", fmt(o.get("max_drawdown_pct"), 1, suffix="%"),
                    f"NIFTY {ni.get('max_drawdown_pct', 0):.1f}%", delta_color="off")
        k[3].metric("₹1 lakh became", f"₹{100000 * (1 + o['total_return_pct'] / 100):,.0f}",
                    f"NIFTY ₹{100000 * (1 + ni.get('total_return_pct', 0) / 100):,.0f}", delta_color="off")
        if js.get("curve"):
            c = pd.DataFrame(js["curve"], columns=["Date", "Momentum", "NIFTY"])
            c["Date"] = pd.to_datetime(c["Date"])
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=c["Date"], y=c["Momentum"] * 100000, name="Momentum",
                                     line=dict(color="#2563eb", width=2)))
            fig.add_trace(go.Scatter(x=c["Date"], y=c["NIFTY"] * 100000, name="NIFTY 50",
                                     line=dict(color=NEUTRAL, width=2)))
            fig.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10),
                              yaxis_title="₹ (from ₹1 lakh)", legend=dict(orientation="h", y=1.1))
            st.plotly_chart(fig, width="stretch")
        st.caption("Costs included. The stock list is today's large caps, which makes past "
                   "results look better than they really were — expect less in real life.")

    st.markdown("#### This month's portfolio")
    now = js.get("now") or {}
    nf = root / "reports" / "momentum_now.csv"
    default_cap = float(getattr(st.session_state.get("_rm_rules"), "capital", 30000) or 30000)
    cap = st.number_input("Money for this portfolio (₹)", 5000.0, 1e9, default_cap, 1000.0)
    if not now.get("hold", True):
        st.error("NIFTY is below its 200-day average — the strategy says **hold cash** this month. "
                 "Sell existing momentum holdings at the month-end rebalance.")
    elif nf.exists():
        t = pd.read_csv(nf)
        if t.empty:
            st.info("No stock qualifies right now — hold cash.")
        else:
            per = cap / p.top_n
            t["Amount ₹"] = per
            t["Shares"] = (per // t["Price"]).astype(int)
            t["Cost ₹"] = t["Shares"] * t["Price"]
            st.dataframe(t[["Rank", "Stock", "Price", "Shares", "Cost ₹"]]
                         .style.format({"Price": "₹{:,.2f}", "Cost ₹": "₹{:,.0f}"}),
                         hide_index=True, width="stretch")
            spent = float(t["Cost ₹"].sum())
            st.caption(f"List from the close of {now.get('date', '—')} · ₹{per:,.0f} per stock · "
                       f"total ₹{spent:,.0f} (rest stays as cash). "
                       + (f"Only {len(t)} stocks qualify, so part stays in cash. " if len(t) < p.top_n else ""))
            zero = t[t["Shares"] == 0]
            if len(zero):
                st.warning(f"₹{per:,.0f} is less than one share of {', '.join(zero['Stock'])}. "
                           "Use more money, or hold fewer stocks (e.g. the top 10).")
    st.markdown("""
**Monthly routine**
1. On the **last trading day of the month**, after 3 PM, open this page.
2. **Sell** stocks you hold that are no longer in the list.
3. **Buy** the new ones with equal amounts. Keep the ones still in the list.
4. Don't touch it during the month — the strategy needs patience through ups and downs.
""")
    rf = root / "reports" / "momentum_research.md"
    if rf.exists():
        with st.expander("📑 Full research report"):
            st.markdown(rf.read_text())


# ------------------------------------------------------------------ learn page

@st.cache_data(ttl=900, show_spinner="Collecting global cues and news…")
def _brief_live(_key: str) -> dict:
    import morning_brief as MB
    return MB.build()


def page_brief():
    import morning_brief as MB  # noqa: F401
    st.title("☀️ Morning briefing")
    st.caption("Global cues, news headlines and today's NIFTY levels in one place. "
               "Made automatically every weekday at about 08:35 IST.")
    today = pd.Timestamp.now(tz="Asia/Kolkata")
    f = Path(__file__).resolve().parent / "reports" / "morning_brief.json"
    b = json.loads(f.read_text()) if f.exists() else None
    fresh = st.button("🔄 Refresh now", help="Collect the latest cues and news (takes about a minute).")
    if fresh or b is None or b.get("date") != today.strftime("%Y-%m-%d"):
        try:
            b = _brief_live(today.strftime("%Y-%m-%d %H") + ("r" if fresh else ""))
        except Exception as e:  # noqa: BLE001
            if b is None:
                st.error(f"Could not build the briefing: {e}")
                return
            st.warning("Could not refresh; showing the last saved briefing.")
    st.caption(f"Made at {b['made_at']} IST")

    m = b.get("mood", {})
    box = {"positive": st.success, "negative": st.error}.get(m.get("label"), st.info)
    box(f"**Overall mood: {m.get('label', 'mixed').upper()}** · {m.get('positive', 0)} good signs, "
        f"{m.get('negative', 0)} bad signs\n\n{m.get('text', '')}")

    lv = b.get("nifty") or {}
    if lv:
        st.subheader("📍 NIFTY levels for today")
        tf = lv.get("trend_friendly")
        (st.success if tf else st.warning)(
            f"CPR width rank **{lv.get('cpr_pct')}%** → "
            + ("**trend-friendly day** (SRT may trade)" if tf else "**sit-out day** (SRT stays out)"))
        st.table(pd.DataFrame([
            ["R2", lv["r2"]], ["R1 (resistance)", lv["r1"]], ["CPR top", lv["cpr_high"]], ["Pivot", lv["pivot"]],
            ["CPR bottom", lv["cpr_low"]], ["S1 (support)", lv["s1"]], ["S2", lv["s2"]],
            ["Yesterday close", lv["prev_close"]]], columns=["Level", "Price"]).set_index("Level")
            .style.format("{:,.2f}"))
        st.caption(f"Based on {lv['based_on']}: high {lv['prev_high']:,.2f}, low {lv['prev_low']:,.2f}.")

    icon = {"positive": "🟢", "negative": "🔴", "neutral": "⚪"}
    if b.get("cues"):
        st.subheader("🌍 Global cues")
        st.caption("Last day's change. Green = usually good for Indian stocks, red = usually bad.")
        st.dataframe(pd.DataFrame([{"": icon[c["effect"]], "Market": c["name"], "Last": c["last"],
                                    "Change %": c["change_pct"], "As of": c["as_of"]} for c in b["cues"]]),
                     hide_index=True, width="stretch")
    for name, rows in (b.get("news") or {}).items():
        st.subheader(("🇮🇳 India" if name == "India" else "🌐 Global") + " news")
        if not rows:
            st.caption("No headlines collected.")
        for n in rows:
            st.markdown(f"{icon[n['mood']]} [{n['title']}]({n['link']}) · *{n['source']} {n['time']}*")
    st.caption("ℹ️ The 🟢/🔴 marks on headlines come from simple keyword rules, not real understanding. "
               "Read the headline yourself before deciding. For learning only — not investment advice.")


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def _scan_daily(day: str) -> dict:
    from scripts.pro_research import NIFTY50
    return D.history_many(tuple(f"{s}.NS" for s in NIFTY50), "2y")


@st.cache_data(ttl=150, show_spinner=False)
def _scan_intraday(key: str) -> dict:
    from scripts.pro_research import NIFTY50
    return D.intraday_many(tuple(f"{s}.NS" for s in NIFTY50), "1mo")


def page_scan():
    import live_scan as LV
    import market_breadth as MBR
    st.title("🔎 Check now")
    st.caption("All NIFTY 50 stocks and NIFTY through the tested rules at once. Paper / learning use — it cannot "
               "guarantee profit; it keeps you to the rules. Prices from Yahoo can be a few minutes late.")
    now = pd.Timestamp.now(tz="Asia/Kolkata").tz_localize(None)
    today = now.normalize()
    c1, c2, c3 = st.columns([1, 1, 1])
    capital = c1.number_input("Capital ₹", 1000, 10_000_000, 80_000, 5000, key="acct_capital")
    risk = c2.number_input("Max loss per trade ₹", 100, 1_000_000, 800, 100, key="acct_risk")
    if c3.button("🔄 Refresh now", width="stretch"):
        _scan_intraday.clear()
    if st.session_state.get("demo"):
        st.info("Turn off demo data to scan live prices.")
        return
    with st.spinner("Checking all 50 stocks… (about a minute the first time)"):
        intra = _scan_intraday(now.strftime("%Y-%m-%d %H:%M")[:-1])
        daily = _scan_daily(str(today.date()))
        p = SRT.Params(cost=SRT.STOCK_COST, expiry="monthly")
        res = LV.compute_all(intra, daily, today, p)
    if not res:
        st.info("No candles for today yet — the market may be closed (holiday or weekend), or opens at 09:15.")
        return
    df, br, dd = LV.scan(res, today, p, risk, capital)
    last = max(b.index.max() for b, _, _ in res.values())
    share = float(br.iloc[-1]) if len(br) else None
    st.session_state["day_dir"] = (str(today.date()), dd["side"]) if dd else None

    k = st.columns(4)
    k[0].metric("Last candle", f"{last:%H:%M} IST")
    k[1].metric("Market agreement", "—" if share is None else f"{share * 100:.0f}%",
                "favours BUYs" if share is not None and share >= MBR.THRESHOLD else
                "favours SELLs" if share is not None and share <= 1 - MBR.THRESHOLD else "mixed", delta_color="off")
    k[2].metric("Today's direction", "not set yet" if not dd else ("BUY" if dd["side"] == 1 else "SELL"),
                f"{dd['symbol']} {dd['time']}" if dd else "first clean signal sets it", delta_color="off")
    k[3].metric("Signals now", int(df.Verdict.isin(["TRADE BUY", "TRADE SELL"]).sum()) if len(df) else 0)
    if len(br) > 1:
        st.line_chart((br * 100).rename("% of NIFTY 50 above their TWAP"), height=160)
    if dd:
        st.caption(f"Today's first clean signal: **{dd['symbol']} {'BUY' if dd['side'] == 1 else 'SELL'} at {dd['time']}** "
                   f"(₹{dd['entry']:,.2f}). Signals in the other direction are skipped today — in testing such "
                   "flips lost (PF 0.51 vs 1.24).")

    # NIFTY
    with st.expander("🧭 NIFTY", expanded=True):
        try:
            x = srt_data("NIFTY 50")
            bars, trades, ctx = SRT.compute(x["bars"], x["params"], x["ctx"])
            day = bars.date.max()
            stt = SRT.day_status(bars, ctx, day, x["params"])
            sv = SS.simple_view(stt, int((bars.date == day).sum()), trades[trades.date == day], x["params"],
                                is_latest=(day == today))
            box = {"success": st.success, "error": st.error, "warning": st.warning, "info": st.info}[sv["kind"]]
            box(f"**NIFTY: {sv['title']}**  \n" + "  \n".join(sv["lines"]))
        except Exception as e:  # noqa: BLE001
            st.caption(f"NIFTY not available ({e!r}).")

    def show(frame, cols, title, note=""):
        if frame.empty:
            return
        st.subheader(title)
        if note:
            st.caption(note)
        st.dataframe(frame[cols], hide_index=True, width="stretch")

    if df.empty:
        return
    trade = df[df.Verdict.isin(["TRADE BUY", "TRADE SELL"])]
    if trade.empty:
        st.info("**No TRADE signal right now.** Waiting is part of the plan.")
    show(trade, ["Stock", "Verdict", "Entry time", "Entry", "Price", "Stop", "Shares", "Risk ₹", "Market at signal", "CPR %"],
         "✅ TRADE now", "Take one, not all — they are usually the same bet on the market. Enter only near the entry "
         "price; place the stop at once; exit by 15:10.")
    show(df[df.Verdict == "LATE"], ["Stock", "Side", "Entry time", "Entry", "Price", "Result %", "Why"], "⏰ LATE — don't chase")
    show(df[df.Verdict == "SKIP"], ["Stock", "Side", "Entry time", "Entry", "Price", "Market at signal", "Why"],
         "⚠️ SKIP — signal, but a tested check failed")
    w = df[df.Verdict == "WAIT"].sort_values("Distance %")
    show(w.head(12), ["Stock", "Price", "BUY above", "SELL below", "Distance %", "Trend strength", "CPR %"],
         "👀 Closest to a signal", "A signal needs a 5-minute close beyond the line, trend strength 0.50+, and the market "
         "agreeing on that candle.")
    closed = [(r.Stock, *c) for r in df.itertuples() for c in r.closed]
    if closed:
        st.subheader("📒 Closed today")
        st.dataframe(pd.DataFrame(closed, columns=["Stock", "Side", "Entry", "Result %"]), hide_index=True, width="stretch")
    n_off = int((df.Verdict == "NO TRADE").sum())
    st.caption(f"{n_off} stocks have no trade today (sit-out day, one loss and done, two trades already, or too late).")


def page_review():
    st.title("🌇 Day review")
    st.caption("Made automatically after each close (about 15:50 IST): the market, and what the rules said vs "
               "what happened. Paper / education only — not advice.")
    root = Path(__file__).resolve().parent / "reports" / "daily"
    files = sorted(root.glob("*.md"), reverse=True) if root.exists() else []
    if not files:
        st.info("The first day review appears after today's close.")
        return
    f = st.selectbox("Day", files, format_func=lambda x: pd.Timestamp(x.stem).strftime("%a %d %b %Y"))
    st.markdown(f.read_text())


def page_weekly():
    st.title("📅 Weekly report")
    st.caption("Made automatically every Saturday from the paper journal. Paper results only — not advice.")
    root = Path(__file__).resolve().parent / "reports"
    so = root / "swing_open.csv"
    if so.exists():
        with st.expander("🌊 Swing trend journal — open now", expanded=False):
            o = pd.read_csv(so)
            o = o[o.portfolio == "yes"] if len(o) else o
            if o.empty:
                st.caption("No open swing trades in the paper portfolio.")
            else:
                st.dataframe(o[["symbol", "entry_date", "entry", "last_close", "stop_now", "open_pct", "shares",
                                "open_rupees"]], hide_index=True, width="stretch")
            st.caption("Buy on a new 20-day high above the 100-day average; sell when a close falls below the stop. "
                       "Paper trades from 14 Dec 2026, updated after each close.")
    files = sorted((root / "weekly").glob("*.md"), reverse=True) if (root / "weekly").exists() else []
    if not files:
        st.info("The first weekly report appears after Saturday's run.")
        return
    f = st.selectbox("Week ending", files, format_func=lambda x: pd.Timestamp(x.stem).strftime("%a %d %b %Y"))
    st.markdown(f.read_text())


def page_learn():
    st.title("📚 Learn")
    st.markdown(LEARN.INTRO)
    t_start, t_terms, t_strat, t_results, t_risk, t_routine, t_pages = st.tabs(
        ["🚀 Start here", "📖 Terms", "🧠 Strategies", "🔬 What our tests found",
         "🛡️ Safety rules", "🗓️ Daily routine", "🧭 App pages"])

    with t_start:
        st.markdown("""
#### If you read only one thing
- **Trading is not a guaranteed income.** Even good strategies have losing weeks and months.
- **Small losses, bigger wins** matters more than winning often.
- **Start with paper trading** for 4–6 weeks. Move to small real money only if your journal shows profit after costs.
- **Most of your savings:** an index fund or SIP. **Trading:** only money you can afford to lose.

#### Where to begin in this app
1. Read **📖 Terms** (10 minutes).
2. Read **🧠 Strategies** → start with **📈 Momentum** (best in our tests).
3. Set your capital and rules in **🛡️ Risk Manager → ⚙️ My rules**.
4. Follow **🗓️ Daily routine** in Paper mode.
""")
        st.markdown("#### What SEBI's studies say")
        st.markdown(LEARN.SEBI)

    with t_terms:
        q = st.text_input("Search a term", placeholder="e.g. VWAP, stop-loss, RSI", key="learn_q").strip().lower()
        rows = [t for t in LEARN.TERMS if not q or q in t[0].lower() or q in t[1].lower()]
        if not rows:
            st.info("No term found. Try another word.")
        for term, meaning, example in rows:
            st.markdown(f"**{term}** — {meaning}" + (f"  \n  _Example: {example}_" if example else ""))

    with t_strat:
        st.caption("Ordered from most to least useful in our own tests on Indian stocks.")
        for i, (title, body) in enumerate(LEARN.STRATEGIES.items()):
            with st.expander(title, expanded=(i == 0)):
                st.markdown(body)

    with t_results:
        rows = LEARN.results_rows()
        if rows:
            st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
            st.caption("Numbers are from years/days the strategies were NOT tuned on, with costs included. "
                       "They update automatically when the GitHub research jobs re-run. "
                       "Past results do not guarantee future results.")
        else:
            st.info("Research results are not available yet.")
        st.markdown("""
**How to read this table**
- **Win rate** = how often a trade made money. **Per year** = how fast ₹ grew. **Worst fall** = the biggest drop.
- A high win rate alone is not enough — *buy the dip* wins 64% of trades but grew slower than NIFTY.
- **Momentum** was the only strategy that clearly beat simply holding NIFTY.
- **Intraday** strategies lost money or broke even once brokerage and taxes were included.
""")

    with t_risk:
        st.markdown(LEARN.RISK_RULES)
        st.markdown("#### Quick position-size calculator")
        c = st.columns(4)
        cap = c[0].number_input("Trading money ₹", 1000.0, 1e9, 30000.0, 1000.0, key="learn_cap")
        rp = c[1].number_input("Risk per trade %", 0.25, 5.0, 1.0, 0.25, key="learn_rp")
        en = c[2].number_input("Buy price ₹", 1.0, 1e6, 1000.0, 1.0, key="learn_en")
        sl = c[3].number_input("Stop-loss ₹", 0.0, 1e6, 980.0, 1.0, key="learn_sl")
        if 0 < sl < en:
            budget = cap * rp / 100
            qty = int(min(budget // (en - sl), cap // en))
            st.success(f"Buy **{qty} shares** (₹{qty * en:,.0f}). If the stop-loss is hit you lose about "
                       f"**₹{qty * (en - sl):,.0f}** — {rp:g}% of your money.")
        else:
            st.warning("For a buy, the stop-loss must be below the buy price.")

    with t_routine:
        st.markdown(LEARN.ROUTINE)

    with t_pages:
        for name, what in LEARN.PAGES:
            st.markdown(f"**{name}** — {what}")


# ---------------------------------------------------------- "can I buy this?"

def live_nbp():
    """(NBP frame, NIFTY 5-min features) for the latest data; None if unavailable."""
    tick = tuple(D.to_yahoo(s) for s in D.UNIVERSES["NIFTY 50"])
    if st.session_state.get("demo"):
        raw = {t: demo_intraday(t) for t in tick}
        nraw = demo_intraday("^NSEI")
    else:
        raw = D.intraday_many(tick)
        nraw = get_intraday("^NSEI")
    if len(raw) < 25 or nraw.empty:
        return None, None, len(raw)
    feats = {t.replace(".NS", ""): I.features(df) for t, df in raw.items()}
    w = IP.weights_from({t.replace(".NS", ""): I.to_ist(df) for t, df in raw.items()})
    return IP.nbp(feats, w), I.features(nraw), len(raw)


def _limits_from_rm() -> dict:
    j, rules = rm_load()
    ds, ms = RM.day_stats(j), RM.month_stats(j, rules)
    probs = []
    if ds["trades_today"] >= rules.max_trades_day:
        probs.append(f"{ds['trades_today']} trades today (max {rules.max_trades_day})")
    if ds["losses_today"] >= rules.max_losses_day:
        probs.append(f"{ds['losses_today']} losses today (stop at {rules.max_losses_day})")
    if ms["pnl_month_pct"] <= -rules.monthly_loss_pct:
        probs.append(f"month down {abs(ms['pnl_month_pct']):.1f}%")
    if ds["open_positions"] >= rules.max_open:
        probs.append(f"{ds['open_positions']} open positions (max {rules.max_open})")
    return {"ok": not probs, "detail": "; ".join(probs) if probs else
            f"{ds['trades_today']} trades, {ds['losses_today']} losses today"}


def _verdict_card(verdict: str, sym: str, plan: dict | None, qty: int | None, intraday: bool = False):
    color = {"BUY OK": UP, "WAIT": "#f59e0b", "DON'T BUY": DOWN}[verdict]
    icon = {"BUY OK": "✅", "WAIT": "⏳", "DON'T BUY": "🛑"}[verdict]
    shown = "ALL CHECKS PASS · paper trade only" if (intraday and verdict == "BUY OK") else PUB.say(verdict)
    msg = {"BUY OK": ("Every check passes — but in testing even these intraday trades lost money. "
                      "Practise with paper trades only." if intraday else "Every deciding check passes."),
           "WAIT": "Market, trend and safety are fine — but the timing isn't right yet. Check again later.",
           "DON'T BUY": "Important checks fail. Skip this trade."}[verdict]
    if PUB.PUBLIC:
        msg += " This is a checklist reading, not a recommendation — decide for yourself."
    st.markdown(f"<div style='border-left:6px solid {color};padding:12px 16px;"
                f"background:rgba(100,116,139,.08);border-radius:6px'>"
                f"<div style='font-size:13px;opacity:.7'>{sym}</div>"
                f"<div style='font-size:30px;font-weight:800;color:{color}'>{icon} {shown}</div>"
                f"<div>{msg}</div></div>", unsafe_allow_html=True)
    if verdict == "BUY OK" and plan:
        st.write("")
        c = st.columns(4)
        c[0].metric(PUB.say("Buy around"), fmt(plan["entry"], prefix="₹"))
        c[1].metric("Stop-loss", fmt(plan["stop"], prefix="₹"), f"-{plan['risk_pct']:.2f}%", delta_color="off")
        c[2].metric("Target", fmt(plan["target"], prefix="₹"),
                    f"+{(plan['target'] / plan['entry'] - 1) * 100:.2f}%", delta_color="off")
        c[3].metric("Shares (your 1% risk)", qty if qty is not None else "—")


def _checklist(checks: list[dict]):
    groups = {}
    for ch in checks:
        groups.setdefault(ch["group"], []).append(ch)
    for g, items in groups.items():
        passed = sum(1 for c in items if c["ok"])
        st.markdown(f"**{g}** — {passed}/{len(items)} passed")
        for c in items:
            mark = "✅" if c["ok"] else ("❔" if c["ok"] is None else ("🛑" if c["hard"] else "⚠️"))
            st.markdown(f"{mark} {c['name']} — <span style='opacity:.75'>{c['detail']}</span>",
                        unsafe_allow_html=True)


def _log_button(kind: str, sym: str, plan: dict, qty: int):
    if qty <= 0:
        return
    if st.button(f"📝 Log {sym} as a paper trade in my journal", key=f"log_{kind}_{sym}"):
        j, _ = rm_load()
        nj = RM.add_trade(j, sym, "BUY", qty, plan["entry"], plan["stop"], plan["target"], "Paper",
                          f"{kind} checklist: {PUB.say('BUY OK')}")
        ok, err = rm_save_journal(nj, f"Open BUY {sym} ({kind} checklist)")
        (st.success if ok else st.warning)("Logged in 🛡️ Risk Manager → My journal." if ok
                                          else f"Logged for this session; saving failed: {err}")


def _decision_results(part: str):
    try:
        js = json.loads((Path(__file__).resolve().parent / "decision_stats.json").read_text())
    except Exception:
        return
    p = js.get(part) or {}
    f, b = p.get("full"), p.get("baseline")
    if not f or not f[1].get("n"):
        return
    a = f[1]
    base = b[1] if b and b[1].get("n") else {}
    period = (f"{p['split_day']} → {p['last_day']}" if part == "intraday" else "2021 onwards")
    st.caption(f"Tested ({period}, costs included): {PUB.say('BUY OK')} trades — {a['n']} trades, "
               f"win {a['win_rate']:.0f}%, {a['avg_net_pct']:+.2f}% per trade"
               + (f" · simpler rules: {base['avg_net_pct']:+.2f}% per trade" if base else "")
               + ". Past results don't guarantee future results.")


@st.cache_data(ttl=900, show_spinner=False)
def _stock_news(symbol: str) -> list[dict]:
    import stock_check as SC
    try:
        return SC.fetch_news(symbol)
    except Exception:  # noqa: BLE001
        return []


def page_decide():
    import stock_check as SC
    st.title("🚦 One-stock check")
    st.caption("Type one stock: every rule that passed our tests is checked, and you get one answer for "
               "intraday and one for swing. News and levels are shown for understanding only — they don't decide. "
               + ("Rule readings for learning — not advice." if PUB.PUBLIC else "It cannot guarantee profit; it keeps you to the tested rules."))
    sym = st.text_input("Stock", value=st.session_state.get("symbol", "ADANIENT"), key="dec_symbol").strip().upper()
    if not sym:
        return
    st.session_state["symbol"] = sym
    ticker = D.to_yahoo(sym)
    if ticker.startswith("^") or sym in SRT_INDEX_NAMES:
        st.info("This page is for single stocks. For NIFTY use 🧭 SRT regime.")
        return
    word = (lambda v: SC.PUBLIC_VERDICT.get(v, v)) if PUB.PUBLIC else (lambda v: v)
    colour = {"TRADE BUY": st.success, "BUY": st.success, "HOLD": st.success, "TRADE SELL": st.error, "LATE": st.warning,
              "EXIT": st.error, "SKIP": st.warning, "WAIT": st.warning, "NO TRADE": st.info, "NO": st.info}
    icon = {True: "✅", False: "❌", None: "⏳"}
    now = pd.Timestamp.now(tz="Asia/Kolkata").tz_localize(None)

    with st.spinner(f"Checking {sym}…"):
        x = srt_data(sym)
        daily = get_history(ticker, "2y")
    if x["bars"].empty or daily.empty or len(daily) < 130:
        st.error(f"Couldn't load enough data for **{sym}**. Check the symbol or try again in a minute.")
        return
    bars, trades, ctx = SRT.compute(x["bars"], x["params"], x["ctx"])
    day = bars.date.max()
    stt = SRT.day_status(bars, ctx, day, x["params"])
    is_today = day == now.normalize() and not st.session_state.get("demo")
    share = share_sig = None
    dtr = trades[trades.date == day]
    if is_today and stt.get("narrow"):
        key = now.strftime("%Y-%m-%d %H:%M")[:-1]
        try:
            share, _ = market_breadth_now(key)
        except Exception:  # noqa: BLE001
            share = None
        op = dtr[dtr.open] if len(dtr) else dtr
        if len(op):
            share_sig = breadth_at_entry(key, op.entry_time.iloc[-1])
    ddir = st.session_state.get("day_dir")
    ddir = ddir[1] if ddir and ddir[0] == str(now.normalize().date()) else None
    intra = SC.intraday(stt, int((bars.date == day).sum()), dtr, share, x["params"], is_today, share_signal=share_sig,
                        day_dir=ddir)
    dd = daily.copy()
    dd.index = pd.DatetimeIndex(dd.index).tz_localize(None) if pd.DatetimeIndex(dd.index).tz is not None else dd.index
    if len(dd) and dd.index[-1].normalize() == now.normalize() and now.time() < pd.Timestamp("15:35").time():
        dd = dd.iloc[:-1]                      # today's daily candle isn't finished yet
    sw = SC.swing(dd)
    price = float(stt.get("close", dd.Close.iloc[-1]))
    st.caption(f"Price ₹{price:,.2f} · last candle {pd.Timestamp(stt['time']):%a %d %b %H:%M} IST · {x['src']}")

    c1, c2 = st.columns(2)
    with c1:
        why = intra.get("why_public", intra["why"]) if PUB.PUBLIC else intra["why"]
        colour[intra["verdict"]](f"### ⚡ Intraday: {word(intra['verdict'])}\n{why}")
    with c2:
        colour[sw["verdict"]](f"### 🌊 Swing: {word(sw['verdict'])}\n{sw['why']}")

    if not PUB.PUBLIC:
        with st.expander("📏 Position size", expanded=intra["verdict"].startswith("TRADE") or sw["verdict"] == "BUY"):
            k1, k2 = st.columns(2)
            capital = k1.number_input("Capital ₹", 1000, 10_000_000, 80_000, 5000, key="acct_capital")
            risk = k2.number_input("Max loss per trade ₹", 100, 1_000_000, 800, 100, key="acct_risk")
            if intra["verdict"].startswith("TRADE"):
                for ln in SS.size_lines(stt, x["params"], risk, capital):
                    st.markdown("Intraday " + ln)
            if sw.get("stop") and sw["verdict"] in ("BUY", "HOLD"):
                z = SS.position_size(price, sw["stop"], risk, capital)
                if z and z["shares"]:
                    st.markdown(f"🌊 Swing: **{z['shares']} shares** (≈ ₹{z['value']:,.0f}) with the stop at "
                                f"₹{sw['stop']:,.2f}; you lose about ₹{z['loss_at_stop']:,.0f} + charges if it's hit.")
            if not intra["verdict"].startswith("TRADE") and sw["verdict"] not in ("BUY", "HOLD"):
                st.caption("No trade to size right now.")

    st.subheader("Checks")
    rows = [{"": icon[c["ok"]], "Check": c["name"], "Now": c["detail"], "Test evidence": c["evidence"]}
            for c in intra["checks"]] + [{"": icon[c["ok"]], "Check": "Swing · " + c["name"], "Now": c["detail"],
                                          "Test evidence": c["evidence"]} for c in sw["checks"]]
    if rows:
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

    lv = SC.levels(dd, price)
    st.subheader("Levels (for understanding)")
    l1, l2 = st.columns(2)
    l1.markdown("**Resistance above**\n\n" + "\n".join(f"- {k}: ₹{v:,.2f}" for k, v in lv["resistance"]) if lv["resistance"] else "**Resistance above**\n\n- none nearby")
    l2.markdown("**Support below**\n\n" + "\n".join(f"- {k}: ₹{v:,.2f}" for k, v in lv["support"]) if lv["support"] else "**Support below**\n\n- none nearby")
    st.caption("Reminder from testing: buying just because price is at support lost money. Levels help you place "
               "stops and expect pauses — they are not signals.")

    with st.expander(f"📰 {sym} news (last 7 days)"):
        news = [] if st.session_state.get("demo") else _stock_news(sym)
        if not news:
            st.caption("No headlines found.")
        mood = {"positive": "🟢", "negative": "🔴", "neutral": "⚪"}
        for n in news:
            st.markdown(f"{mood[n['mood']]} [{n['title']}]({n['link']}) · *{n['source']} {n['time']}*")
        st.caption("News explains moves; in our tests it did not predict the direction after the open.")


# ------------------------------------------------------------------------ main

from datetime import datetime
from zoneinfo import ZoneInfo

_now_ist = datetime.now(ZoneInfo("Asia/Kolkata"))
_session_window = _now_ist.weekday() < 5 and (
    (_now_ist.hour, _now_ist.minute) >= (9, 15)
    and (_now_ist.hour, _now_ist.minute) <= (15, 30)
)
_market_label = "Regular session time window" if _session_window else "Outside regular session time"
_data_label = "Paytm Money connected" if PM.connected() else (
    "Demo prices" if st.session_state.get("demo") else "Yahoo Finance · may be delayed"
)
st.markdown(
    f'<section class="dashboard-hero">'
    f'<h2>📈 Indian Market Analyser</h2>'
    f'<p>Research, compare and manage risk across NSE &amp; BSE markets.</p>'
    f'<span class="status-chip">{_market_label} · IST {_now_ist:%H:%M}</span> '
    f'<span class="status-chip">{_data_label}</span>'
    f'</section>',
    unsafe_allow_html=True,
)
if page == "Market overview":
    _t, _m, _ex, _n, _tot = LEARN.term_of_the_day(_now_ist.date())
    st.markdown(
        f'<div style="border:1px solid rgba(37,99,235,.35);border-left:6px solid #2563eb;'
        f'border-radius:8px;padding:10px 14px;margin:6px 0 12px;background:rgba(37,99,235,.06)">'
        f'<div style="font-size:12px;opacity:.7">📖 TERM OF THE DAY · {_n}/{_tot}</div>'
        f'<div style="font-size:20px;font-weight:700">{_t}</div>'
        f'<div>{_m}</div>'
        + (f'<div style="opacity:.8;font-style:italic">Example: {_ex}</div>' if _ex else '')
        + '</div>', unsafe_allow_html=True)
    st.caption("All terms, strategies and safety rules: **📚 Learn** in the menu.")

{"☀️ Morning briefing": page_brief,
 "🔎 Check now": page_scan,
 "🌇 Day review": page_review,
 "📅 Weekly report": page_weekly,
 "🚦 One-stock check": page_decide,
 "📚 Learn": page_learn,
 "Market overview": page_overview,
 "Stock analysis": page_stock,
 "📈 Momentum portfolio": page_momentum,
 "🛡️ Risk Manager": page_risk,
 "⭐ Pro signals": page_pro,
 "⏱️ Intraday levels": page_intraday,
 "🧭 SRT regime": page_srt,
 "⚖️ Balanced intraday": page_balanced_intraday,
 "🧪 Strategy lab": page_strategy_lab,
 "Buy / Sell signals": page_signals,
 "Screener": page_screener,
 "🏦 Institutional footprint": page_institutional_footprint}[page]()

st.divider()
st.caption("⚠️ For learning and research only. Not investment advice. "
           "Prices may be delayed; verify before trading.")
