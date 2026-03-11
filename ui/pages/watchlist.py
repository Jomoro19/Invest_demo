"""
QuantVision — Watchlist / Portfolio Tracker
=============================================
Persistent watchlist with at-a-glance signal summaries, sparklines,
and optional P&L tracking.
"""

from __future__ import annotations

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from config import Colors as C
from core.data_provider import get_provider
from core.indicators import IndicatorEngine
from core.candlestick import CandlestickAnalyzer
from core.regime import RegimeDetector
from core.signal_engine import SignalEngine
from ui.theme import signal_badge


def render_watchlist():
    st.markdown("# 📋 Watchlist")

    # ── Session state init ──
    if "watchlist" not in st.session_state:
        st.session_state["watchlist"] = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA"]
    if "portfolio" not in st.session_state:
        st.session_state["portfolio"] = {}

    # ── Add / Remove ──
    col_add, col_remove = st.columns(2)
    with col_add:
        new_ticker = st.text_input("Add Ticker", key="wl_add_input").upper().strip()
        if st.button("➕ Add", key="wl_add_btn") and new_ticker:
            if new_ticker not in st.session_state["watchlist"]:
                st.session_state["watchlist"].append(new_ticker)
                st.rerun()
            else:
                st.warning(f"{new_ticker} is already in your watchlist.")

    with col_remove:
        if st.session_state["watchlist"]:
            remove_ticker = st.selectbox(
                "Remove Ticker",
                st.session_state["watchlist"],
                key="wl_remove_input",
            )
            if st.button("➖ Remove", key="wl_remove_btn"):
                st.session_state["watchlist"].remove(remove_ticker)
                st.session_state["portfolio"].pop(remove_ticker, None)
                st.rerun()

    tickers = st.session_state["watchlist"]
    if not tickers:
        st.info("Your watchlist is empty. Add tickers above.")
        return

    st.markdown("---")
    mode = st.session_state.get("mode", "balanced")

    # ── Scan all tickers ──
    with st.spinner("Scanning watchlist…"):
        rows = []
        sparklines = {}
        provider = get_provider()
        ind_engine = IndicatorEngine()
        candle_analyzer = CandlestickAnalyzer()
        regime_detector = RegimeDetector()
        signal_engine = SignalEngine(mode=mode)

        for t in tickers:
            try:
                df = provider.fetch_ohlcv(t, "6mo", "1d")
                if df.empty or len(df) < 20:
                    continue
                df = ind_engine.compute_all(df)
                patterns = candle_analyzer.analyze(df)
                regime = regime_detector.detect(df)
                sig = signal_engine.compute(df, regime, patterns)
                last = df.iloc[-1]
                close = last["Close"]

                # Previous close for daily change
                prev_close = df["Close"].iloc[-2] if len(df) > 1 else close
                chg_pct = ((close - prev_close) / prev_close) * 100

                rows.append({
                    "Ticker": t,
                    "Price": close,
                    "Change": chg_pct,
                    "Signal": sig.signal,
                    "Score": sig.composite_score,
                    "Confidence": sig.confidence,
                    "Regime": regime.label.replace("_", " ").title(),
                    "RSI": last.get("RSI", 0) if "RSI" in df.columns else None,
                })

                # Sparkline data (last 30 bars)
                sparklines[t] = df["Close"].tail(30).tolist()
            except Exception:
                continue

    if not rows:
        st.warning("Could not fetch data for any watchlist tickers.")
        return

    # ── Display watchlist cards ──
    st.markdown(f"### Tracking {len(rows)} Tickers")

    for row in rows:
        t = row["Ticker"]
        chg_color = C.BULLISH if row["Change"] >= 0 else C.BEARISH
        chg_icon = "▲" if row["Change"] >= 0 else "▼"

        with st.container():
            cols = st.columns([1.5, 1.5, 2, 1.5, 1.5, 2])
            with cols[0]:
                st.markdown(f"**{t}**")
                st.markdown(
                    f'<span style="color:{chg_color};font-weight:600;">'
                    f'${row["Price"]:.2f} {chg_icon} {row["Change"]:+.2f}%</span>',
                    unsafe_allow_html=True,
                )
            with cols[1]:
                st.markdown("**Signal**")
                st.markdown(signal_badge(row["Signal"]), unsafe_allow_html=True)
            with cols[2]:
                # Sparkline
                if t in sparklines and len(sparklines[t]) > 2:
                    fig = _build_sparkline(sparklines[t], t)
                    st.plotly_chart(fig, use_container_width=True,
                                   key=f"wl_spark_{t}")
            with cols[3]:
                st.metric("Score", f"{row['Score']:.0f}")
            with cols[4]:
                st.metric("Conf.", f"{row['Confidence']:.0f}%")
            with cols[5]:
                st.caption(f"Regime: {row['Regime']}")
                if row["RSI"]:
                    st.caption(f"RSI: {row['RSI']:.1f}")
                # Quick-analyze button
                if st.button(f"Analyze {t}", key=f"wl_analyze_{t}"):
                    st.session_state["ticker"] = t
                    st.session_state["analyzed"] = True
                    st.rerun()

            st.markdown(
                '<hr style="margin:4px 0;border-color:rgba(255,255,255,0.06);">',
                unsafe_allow_html=True,
            )

    # ── Portfolio mode ──
    with st.expander("💼 Portfolio Tracker (Optional)"):
        st.caption("Track your positions and see unrealized P&L.")
        portfolio = st.session_state["portfolio"]

        port_cols = st.columns(4)
        with port_cols[0]:
            pt = st.selectbox("Ticker", tickers, key="port_ticker")
        with port_cols[1]:
            shares = st.number_input("Shares", min_value=0, value=0, key="port_shares")
        with port_cols[2]:
            avg_cost = st.number_input("Avg Cost ($)", min_value=0.0, value=0.0,
                                       step=1.0, format="%.2f", key="port_cost")
        with port_cols[3]:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("Add Position", key="port_add_btn") and shares > 0 and avg_cost > 0:
                portfolio[pt] = {"shares": shares, "avg_cost": avg_cost}
                st.session_state["portfolio"] = portfolio
                st.rerun()

        if portfolio:
            port_rows = []
            for ptick, pos in portfolio.items():
                # Find current price from rows
                current = next((r["Price"] for r in rows if r["Ticker"] == ptick), None)
                if current:
                    pnl = (current - pos["avg_cost"]) * pos["shares"]
                    pnl_pct = ((current - pos["avg_cost"]) / pos["avg_cost"]) * 100
                    port_rows.append({
                        "Ticker": ptick,
                        "Shares": pos["shares"],
                        "Avg Cost": f"${pos['avg_cost']:.2f}",
                        "Current": f"${current:.2f}",
                        "P&L": f"${pnl:+,.2f}",
                        "P&L %": f"{pnl_pct:+.2f}%",
                    })

            if port_rows:
                st.dataframe(
                    pd.DataFrame(port_rows),
                    use_container_width=True,
                    hide_index=True,
                    key="port_table",
                )


def _build_sparkline(prices: list, ticker: str) -> go.Figure:
    """Build a tiny sparkline chart."""
    color = C.BULLISH if prices[-1] >= prices[0] else C.BEARISH
    fig = go.Figure(go.Scatter(
        y=prices,
        mode="lines",
        line=dict(color=color, width=2),
        fill="tozeroy",
        fillcolor=f"rgba({','.join(str(int(color.lstrip('#')[i:i+2], 16)) for i in (0, 2, 4))},0.1)",
    ))
    fig.update_layout(
        margin=dict(l=0, r=0, t=0, b=0),
        height=60,
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
    )
    return fig
