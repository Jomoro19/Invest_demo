"""
QuantVision — Trade Setup Page
=================================
Suggested entry, stop, take-profit, position-size calculator, and R:R.
"""

from __future__ import annotations

import streamlit as st
from config import Colors as C


def render_trade_setup():
    st.markdown("# 📐 Trade Setup")

    if "_risk" not in st.session_state:
        st.info("👈 Run the Dashboard analysis first, then switch to this page.")
        return

    risk = st.session_state["_risk"]
    signal = st.session_state["_signal"]
    ticker = st.session_state["ticker"]
    info = st.session_state.get("_info", {})

    is_buy = signal.signal in ("Strong Buy", "Buy")
    direction = "LONG" if is_buy else "SHORT"
    dir_color = C.BULLISH if is_buy else C.BEARISH

    st.markdown(f"### {ticker} — {direction} Setup")

    # ── Entry / Stop / TP Card ──
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Entry Price", f"${risk.entry_price:.2f}")
        st.caption(f"Zone: ${risk.entry_zone_low:.2f} — ${risk.entry_zone_high:.2f}")
    with col2:
        st.metric("Stop Loss", f"${risk.stop_loss_recommended:.2f}",
                  f"-${risk.risk_per_share:.2f}/share")
    with col3:
        st.metric("Take Profit 1", f"${risk.take_profit_1:.2f}")
        st.metric("Take Profit 2", f"${risk.take_profit_2:.2f}")

    st.markdown("---")

    # ── Risk / Reward ──
    col_a, col_b = st.columns(2)
    with col_a:
        rr = risk.risk_reward_ratio
        rr_color = C.BULLISH if rr >= 2 else (C.NEUTRAL if rr >= 1.5 else C.BEARISH)
        st.markdown(f'### Risk:Reward — **{rr:.1f}:1**')
        if rr >= 2:
            st.success("✅ Favourable risk-reward ratio (≥ 2:1)")
        elif rr >= 1.5:
            st.warning("⚠️ Acceptable risk-reward ratio")
        else:
            st.error("❌ Poor risk-reward ratio — consider passing this trade")

    with col_b:
        st.markdown("### Stop Methods")
        st.markdown(f"- **ATR-Based Stop:** ${risk.stop_loss_atr:.2f}")
        st.markdown(f"- **Swing-Based Stop:** ${risk.stop_loss_swing:.2f}")
        st.markdown(f"- **Recommended (tighter):** ${risk.stop_loss_recommended:.2f}")
        st.caption(f"Method: {risk.method}")

    st.markdown("---")

    # ── Position Sizing Calculator ──
    st.markdown("### 📏 Position Sizing")

    account = st.session_state.get("account_size", 100_000)
    risk_pct = st.session_state.get("risk_pct", 1.0)

    col_p1, col_p2, col_p3, col_p4 = st.columns(4)
    with col_p1:
        st.metric("Account Size", f"${account:,.0f}")
    with col_p2:
        st.metric("Risk per Trade", f"{risk_pct:.2f}%")
    with col_p3:
        st.metric("Max Risk ($)", f"${account * risk_pct / 100:,.0f}")
    with col_p4:
        st.metric("Shares", f"{risk.position_size_shares:,}" if risk.position_size_shares else "—")

    if risk.position_size_shares and risk.position_size_shares > 0:
        st.markdown(
            f"**Position Value:** ${risk.position_size_dollars:,.2f}  |  "
            f"**Total Risk:** ${risk.total_risk_dollars:,.2f}  |  "
            f"**Portfolio Exposure:** {risk.position_size_dollars / account * 100:.1f}%"
        )

        if risk.position_size_dollars / account > 0.2:
            st.warning("⚠️ Position size exceeds 20% of portfolio — consider reducing exposure.")

    st.markdown("---")

    # ── Invalidation ──
    st.markdown("### 🚫 Trade Invalidation")
    st.markdown(risk.invalidation)

    # ── Quick Summary ──
    st.markdown("---")
    st.markdown("### 📋 Trade Plan Summary")
    summary = f"""
| Parameter | Value |
|---|---|
| Direction | {direction} |
| Entry | ${risk.entry_price:.2f} |
| Entry Zone | ${risk.entry_zone_low:.2f} — ${risk.entry_zone_high:.2f} |
| Stop Loss | ${risk.stop_loss_recommended:.2f} |
| Take Profit 1 | ${risk.take_profit_1:.2f} |
| Take Profit 2 | ${risk.take_profit_2:.2f} |
| Risk per Share | ${risk.risk_per_share:.2f} |
| R:R Ratio | {risk.risk_reward_ratio:.1f}:1 |
| Position Size | {risk.position_size_shares:,} shares |
| Total Risk | ${risk.total_risk_dollars:,.2f} |
"""
    st.markdown(summary)
