"""
QuantVision — Screener Page
==============================
Scan a watchlist of tickers and rank by signal quality and setup category.
"""

from __future__ import annotations

import streamlit as st

from config import SP500_TOP30, SECTOR_ETFS, PERIOD_OPTIONS, INTERVAL_OPTIONS
from core.screener import Screener


def render_screener():
    st.markdown("# 🔎 Stock Screener")

    mode = st.session_state.get("mode", "balanced")

    col1, col2 = st.columns(2)
    with col1:
        preset = st.selectbox(
            "Watchlist Preset",
            ["S&P 500 Top 30", "Sector ETFs", "Custom"],
            key="scr_preset",
        )
    with col2:
        scr_interval = st.selectbox(
            "Interval", ["1 Day", "1 Week"], index=0, key="scr_interval"
        )

    if preset == "Custom":
        custom_input = st.text_input(
            "Enter tickers (comma-separated)",
            value="AAPL, MSFT, GOOGL, AMZN, TSLA",
            key="scr_custom",
        )
        tickers = [t.strip().upper() for t in custom_input.split(",") if t.strip()]
    elif preset == "Sector ETFs":
        tickers = SECTOR_ETFS
    else:
        tickers = SP500_TOP30

    st.caption(f"Scanning {len(tickers)} tickers…")

    if st.button("🔍 Run Screener", type="primary", use_container_width=True):
        interval = INTERVAL_OPTIONS[scr_interval]
        screener = Screener(mode=mode)
        progress = st.progress(0, text="Starting scan…")

        def update_progress(pct, msg):
            progress.progress(pct, text=msg)

        results = screener.scan(tickers, period="6mo", interval=interval,
                                progress_callback=update_progress)
        progress.empty()

        if results.empty:
            st.warning("No results returned. Check tickers or try a longer period.")
            return

        # Show results
        st.markdown(f"### Scan Results — {len(results)} Tickers")

        # Color-code signal column
        def highlight_signal(val):
            if "Buy" in str(val):
                return "color: #00e676"
            elif "Sell" in str(val):
                return "color: #ff5252"
            return "color: #ffd740"

        styled = results.style.applymap(highlight_signal, subset=["Signal"])
        st.dataframe(styled, use_container_width=True, hide_index=True, key="scr_results")

        # Top picks
        buys = results[results["Signal"].isin(["Strong Buy", "Buy"])]
        if not buys.empty:
            st.markdown("### 🏆 Top Picks")
            for _, row in buys.head(5).iterrows():
                with st.expander(f"**{row['Ticker']}** — {row['Signal']} "
                                 f"(Score: {row['Score']:.0f}, Confidence: {row['Confidence']:.0f}%)"):
                    st.markdown(f"- **Category:** {row['Category']}")
                    st.markdown(f"- **Regime:** {row['Regime']}")
                    st.markdown(f"- **RSI:** {row.get('RSI', 'N/A')}")
                    st.markdown(f"- **Rel Volume:** {row.get('Rel Vol', 'N/A')}×")
                    st.markdown(f"- {row['Summary']}")
