"""
QuantVision — Backtesting Page
=================================
Historical simulation of the signal engine with equity curve, trade log,
and performance comparison to buy-and-hold.
"""

from __future__ import annotations

import streamlit as st
import pandas as pd

from config import PERIOD_OPTIONS, INTERVAL_OPTIONS, DISCLAIMER
from core.data_provider import get_provider
from core.indicators import IndicatorEngine
from core.backtester import Backtester
from ui.charts import build_equity_chart


def render_backtest():
    st.markdown("# 📈 Backtesting")
    st.caption(
        "⚠️ This is a historical simulation, not a guarantee of future performance. "
        "Backtests are subject to survivorship bias and may not account for slippage, "
        "commissions, or market impact."
    )

    ticker = st.session_state.get("ticker", "AAPL")
    mode = st.session_state.get("mode", "balanced")

    col1, col2, col3 = st.columns(3)
    with col1:
        bt_period = st.selectbox(
            "Backtest Period",
            ["6 Months", "1 Year", "2 Years", "5 Years"],
            index=1,
            key="bt_period",
        )
    with col2:
        bt_interval = st.selectbox(
            "Candle Interval",
            ["1 Day", "1 Week"],
            index=0,
            key="bt_interval",
        )
    with col3:
        hold_bars = st.slider("Hold Period (bars)", 3, 20, 5, key="bt_hold")

    if st.button("▶️ Run Backtest", type="primary", use_container_width=True):
        period = PERIOD_OPTIONS[bt_period]
        interval = INTERVAL_OPTIONS[bt_interval]

        with st.spinner(f"Backtesting {ticker} over {bt_period}…"):
            provider = get_provider()
            df = provider.fetch_ohlcv(ticker, period, interval)
            if df.empty or len(df) < 80:
                st.error("Not enough data for backtesting. Try a longer period.")
                return

            ind_engine = IndicatorEngine()
            df = ind_engine.compute_all(df)

            bt = Backtester(mode=mode, hold_bars=hold_bars)
            result = bt.run(df)

        if result is None:
            st.error("Backtest could not run — insufficient data after indicator warm-up.")
            return

        # ── Equity Curve ──
        st.plotly_chart(
            build_equity_chart(result.equity_curve, result.buy_hold_curve),
            use_container_width=True, key="bt_equity",
        )

        # ── Performance Stats ──
        st.markdown("### Performance Summary")
        col_a, col_b, col_c, col_d = st.columns(4)
        with col_a:
            st.metric("Strategy Return", f"{result.total_return_pct:+.1f}%")
            st.metric("Buy & Hold Return", f"{result.buy_hold_return_pct:+.1f}%")
        with col_b:
            st.metric("Win Rate", f"{result.win_rate:.1f}%")
            st.metric("# Trades", f"{result.num_trades}")
        with col_c:
            st.metric("Avg Gain", f"{result.avg_gain_pct:+.2f}%")
            st.metric("Avg Loss", f"{result.avg_loss_pct:+.2f}%")
        with col_d:
            st.metric("Sharpe Ratio", f"{result.sharpe_ratio:.2f}")
            st.metric("Max Drawdown", f"{result.max_drawdown_pct:.1f}%")

        st.metric("Profit Factor", f"{result.profit_factor:.2f}")

        # ── Trade Log ──
        if result.trades:
            st.markdown("### Trade Log")
            log = []
            for t in result.trades:
                log.append({
                    "Direction": t.direction.title(),
                    "Entry Price": f"${t.entry_price:.2f}",
                    "Exit Price": f"${t.exit_price:.2f}",
                    "Return": f"{t.return_pct:+.2f}%",
                    "Bars Held": t.bars_held,
                    "Win": "✅" if t.is_win else "❌",
                })
            st.dataframe(
                pd.DataFrame(log),
                use_container_width=True,
                hide_index=True,
                key="bt_log",
            )

        # ── Disclaimer ──
        st.markdown("---")
        st.caption(DISCLAIMER)
