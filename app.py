"""
QuantVision — Main Streamlit Application
==========================================
Entry point for the QuantVision stock analysis platform.
Handles page navigation, sidebar controls, and session state.
"""

import sys, os

# Ensure project root is on the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
from config import DISCLAIMER

# ── Page config (must be first Streamlit call) ──
st.set_page_config(
    page_title="QuantVision — Stock Analysis",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Theme injection ──
from ui.theme import inject_theme
inject_theme()

# ── Page imports ──
from ui.pages.dashboard import render_dashboard
from ui.pages.analysis import render_analysis
from ui.pages.trade_setup import render_trade_setup
from ui.pages.backtest import render_backtest
from ui.pages.screener_page import render_screener
from ui.pages.fundamentals import render_fundamentals
from ui.pages.watchlist import render_watchlist
from ui.pages.settings import render_settings

# ── Session state defaults ──
DEFAULTS = {
    "ticker": "AAPL",
    "period": "6 Months",
    "interval": "1 Day",
    "mode": "balanced",
    "user_mode": "Beginner",
    "account_size": 100_000.0,
    "risk_pct": 1.0,
    "analyzed": False,
}
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ── Sidebar ─────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 📊 QuantVision")
    st.caption("Professional Stock Analysis")
    st.divider()

    page = st.radio(
        "Navigation",
        ["🏠 Dashboard", "🔍 Analysis", "📐 Trade Setup",
         "📈 Backtesting", "🔎 Screener", "📊 Fundamentals",
         "📋 Watchlist", "⚙️ Settings"],
        label_visibility="collapsed",
    )

    st.divider()

    # Ticker input
    st.session_state["ticker"] = st.text_input(
        "Ticker Symbol", value=st.session_state["ticker"]
    ).upper().strip()

    # Period
    from config import PERIOD_OPTIONS, INTERVAL_OPTIONS
    st.session_state["period"] = st.selectbox(
        "Period", list(PERIOD_OPTIONS.keys()),
        index=list(PERIOD_OPTIONS.keys()).index(st.session_state["period"]),
    )
    st.session_state["interval"] = st.selectbox(
        "Interval", list(INTERVAL_OPTIONS.keys()),
        index=list(INTERVAL_OPTIONS.keys()).index(st.session_state["interval"]),
    )

    st.divider()

    # User mode
    st.session_state["user_mode"] = st.radio(
        "User Mode", ["Beginner", "Advanced"],
        index=0 if st.session_state["user_mode"] == "Beginner" else 1,
    )

    # Trading mode
    st.session_state["mode"] = st.radio(
        "Signal Mode", ["conservative", "balanced", "aggressive"],
        index=1,
        format_func=str.title,
    )

    st.divider()

    # Risk settings
    st.session_state["account_size"] = st.number_input(
        "Account Size ($)", min_value=1000.0, value=st.session_state["account_size"],
        step=5000.0, format="%.0f",
    )
    st.session_state["risk_pct"] = st.slider(
        "Risk Per Trade (%)", 0.25, 5.0, st.session_state["risk_pct"], 0.25,
    )

    # Analyze button
    st.divider()
    if st.button("🚀 Analyze", use_container_width=True, type="primary"):
        st.session_state["analyzed"] = True

    st.divider()
    st.markdown(
        '<div class="qv-disclaimer">' + DISCLAIMER + '</div>',
        unsafe_allow_html=True,
    )

# ── Page Router ─────────────────────────────────────────────────────
if page.startswith("🏠"):
    render_dashboard()
elif page.startswith("🔍"):
    render_analysis()
elif page.startswith("📐"):
    render_trade_setup()
elif page.startswith("📈"):
    render_backtest()
elif page.startswith("🔎"):
    render_screener()
elif page == "📊 Fundamentals":
    render_fundamentals()
elif page.startswith("📋"):
    render_watchlist()
elif page.startswith("⚙"):
    render_settings()
