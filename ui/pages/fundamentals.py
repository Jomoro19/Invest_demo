"""
QuantVision — Fundamentals Page
==================================
Key valuation, growth, dividend, and institutional ownership metrics
pulled from yfinance ticker info.
"""

from __future__ import annotations

import streamlit as st
import yfinance as yf

from config import Colors as C
from ui.theme import metric_card


def render_fundamentals():
    st.markdown("# 📊 Fundamentals")

    ticker = st.session_state.get("ticker", "AAPL")

    if not st.session_state.get("analyzed"):
        st.info("👈 Enter a ticker and click **Analyze** to begin.")
        return

    info = st.session_state.get("_info", {})
    name = info.get("name", ticker.upper())

    # Fetch extended fundamentals
    with st.spinner(f"Loading fundamentals for {ticker}…"):
        extended = _fetch_fundamentals(ticker)

    st.markdown(f"### {name} ({ticker.upper()})")

    if not extended:
        st.warning("Unable to fetch fundamental data for this ticker.")
        return

    # ── Valuation Metrics ──
    st.markdown("### 💰 Valuation")
    val1, val2, val3, val4 = st.columns(4)
    with val1:
        _fmt_metric("P/E Ratio", extended.get("trailingPE"), fmt=".1f")
    with val2:
        _fmt_metric("Forward P/E", extended.get("forwardPE"), fmt=".1f")
    with val3:
        _fmt_metric("P/B Ratio", extended.get("priceToBook"), fmt=".2f")
    with val4:
        _fmt_metric("EV/EBITDA", extended.get("enterpriseToEbitda"), fmt=".1f")

    # ── Growth Metrics ──
    st.markdown("### 📈 Growth & Earnings")
    g1, g2, g3, g4 = st.columns(4)
    with g1:
        _fmt_metric("EPS (TTM)", extended.get("trailingEps"), prefix="$", fmt=".2f")
    with g2:
        _fmt_metric("Forward EPS", extended.get("forwardEps"), prefix="$", fmt=".2f")
    with g3:
        rev_growth = extended.get("revenueGrowth")
        _fmt_metric("Revenue Growth", rev_growth, suffix="%",
                    fmt=".1f", multiply=100 if rev_growth else None)
    with g4:
        earn_growth = extended.get("earningsGrowth")
        _fmt_metric("Earnings Growth", earn_growth, suffix="%",
                    fmt=".1f", multiply=100 if earn_growth else None)

    # ── Market Info ──
    st.markdown("### 🏢 Market Info")
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        mcap = extended.get("marketCap")
        if mcap:
            st.metric("Market Cap", _format_large(mcap))
        else:
            st.metric("Market Cap", "N/A")
    with m2:
        st.metric("Sector", extended.get("sector", "N/A"))
    with m3:
        st.metric("Industry", extended.get("industry", "N/A"))
    with m4:
        st.metric("Exchange", extended.get("exchange", "N/A"))

    st.markdown("---")

    # ── 52-Week Range ──
    st.markdown("### 📏 52-Week Range")
    w52_low = extended.get("fiftyTwoWeekLow")
    w52_high = extended.get("fiftyTwoWeekHigh")
    current = extended.get("currentPrice") or extended.get("regularMarketPrice")

    if w52_low and w52_high and current:
        range_val = w52_high - w52_low
        if range_val > 0:
            pct_pos = (current - w52_low) / range_val
            pct_pos = max(0, min(1, pct_pos))

            st.markdown(
                f'<div style="display:flex;align-items:center;gap:12px;">'
                f'<span style="color:{C.BEARISH};font-weight:600;">${w52_low:.2f}</span>'
                f'<div style="flex:1;height:12px;background:linear-gradient(90deg,'
                f'{C.BEARISH} 0%,{C.NEUTRAL} 50%,{C.BULLISH} 100%);'
                f'border-radius:6px;position:relative;">'
                f'<div style="position:absolute;left:{pct_pos*100:.0f}%;top:-6px;'
                f'transform:translateX(-50%);width:4px;height:24px;'
                f'background:{C.ACCENT_BLUE};border-radius:2px;"></div>'
                f'</div>'
                f'<span style="color:{C.BULLISH};font-weight:600;">${w52_high:.2f}</span>'
                f'</div>'
                f'<div style="text-align:center;margin-top:8px;color:{C.TEXT_SECONDARY};">'
                f'Current: ${current:.2f} ({pct_pos:.0%} of range)</div>',
                unsafe_allow_html=True,
            )
    else:
        st.info("52-week range data not available.")

    st.markdown("---")

    # ── Dividends ──
    st.markdown("### 💵 Dividends")
    d1, d2, d3 = st.columns(3)
    with d1:
        div_yield = extended.get("dividendYield")
        _fmt_metric("Dividend Yield", div_yield, suffix="%",
                    fmt=".2f", multiply=100 if div_yield else None)
    with d2:
        _fmt_metric("Dividend Rate", extended.get("dividendRate"), prefix="$", fmt=".2f")
    with d3:
        _fmt_metric("Payout Ratio", extended.get("payoutRatio"), suffix="%",
                    fmt=".0f", multiply=100 if extended.get("payoutRatio") else None)

    # ── Institutional Holdings ──
    st.markdown("### 🏛️ Ownership")
    o1, o2, o3 = st.columns(3)
    with o1:
        inst = extended.get("heldPercentInstitutions")
        _fmt_metric("Institutional", inst, suffix="%",
                    fmt=".1f", multiply=100 if inst else None)
    with o2:
        insider = extended.get("heldPercentInsiders")
        _fmt_metric("Insider", insider, suffix="%",
                    fmt=".1f", multiply=100 if insider else None)
    with o3:
        short_pct = extended.get("shortPercentOfFloat")
        _fmt_metric("Short Interest", short_pct, suffix="%",
                    fmt=".1f", multiply=100 if short_pct else None)


# ── Helpers ────────────────────────────────────────────────────────

@st.cache_data(ttl=300, show_spinner=False)
def _fetch_fundamentals(ticker: str) -> dict:
    try:
        t = yf.Ticker(ticker)
        info = t.info or {}
        return info
    except Exception:
        return {}


def _fmt_metric(
    label: str,
    value,
    prefix: str = "",
    suffix: str = "",
    fmt: str = ".2f",
    multiply: float = None,
):
    """Display a metric, handling None gracefully."""
    if value is None:
        st.metric(label, "N/A")
        return

    try:
        v = float(value)
        if multiply:
            v *= multiply
        st.metric(label, f"{prefix}{v:{fmt}}{suffix}")
    except (ValueError, TypeError):
        st.metric(label, "N/A")


def _format_large(num: float) -> str:
    """Format large numbers: 1.5T, 250B, 12.3M."""
    if num >= 1e12:
        return f"${num/1e12:.2f}T"
    elif num >= 1e9:
        return f"${num/1e9:.1f}B"
    elif num >= 1e6:
        return f"${num/1e6:.1f}M"
    return f"${num:,.0f}"
