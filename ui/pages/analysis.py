"""
QuantVision — Single Ticker Analysis Page
============================================
Deep dive: full indicator table, candlestick detections, score breakdown,
multi-TF read, and risk plan.
"""

from __future__ import annotations

import streamlit as st
import pandas as pd
import numpy as np

from config import Colors as C
from ui.theme import confidence_bar
from core.explainer import Explainer
from ui.charts import (
    build_main_chart, build_volume_chart, build_rsi_chart,
    build_macd_chart, build_score_radar,
)


def render_analysis():
    st.markdown("# 🔍 Detailed Analysis")

    if "_df" not in st.session_state:
        st.info("👈 Run the Dashboard analysis first, then switch to this page.")
        return

    df = st.session_state["_df"]
    signal = st.session_state["_signal"]
    regime = st.session_state["_regime"]
    patterns = st.session_state["_patterns"]
    risk = st.session_state["_risk"]
    info = st.session_state["_info"]
    mtf_result = st.session_state.get("_mtf")
    ticker = st.session_state["ticker"]
    user_mode = st.session_state.get("user_mode", "Beginner").lower()
    explainer = Explainer(mode=user_mode)

    # ── Tabs ──
    tab_chart, tab_indicators, tab_candles, tab_scores, tab_cases = st.tabs([
        "📊 Charts", "📋 Indicators", "🕯️ Candlesticks", "🎯 Score Breakdown", "📝 Bull/Bear"
    ])

    # ── Tab: Charts ──
    with tab_chart:
        st.plotly_chart(
            build_main_chart(df, patterns=patterns, risk=risk,
                             title=f"{ticker} — Price Action"),
            use_container_width=True, key="an_main_chart",
        )
        col1, col2 = st.columns(2)
        with col1:
            st.plotly_chart(build_rsi_chart(df), use_container_width=True, key="an_rsi_chart")
        with col2:
            st.plotly_chart(build_macd_chart(df), use_container_width=True, key="an_macd_chart")
        st.plotly_chart(build_volume_chart(df), use_container_width=True, key="an_vol_chart")

    # ── Tab: Indicators ──
    with tab_indicators:
        last = df.iloc[-1]
        st.markdown("### Current Indicator Values")

        indicator_data = []

        # Trend
        for col in ["SMA_20", "SMA_50", "SMA_200", "EMA_9", "EMA_21"]:
            if col in df.columns and not np.isnan(last[col]):
                pos = "Above" if last["Close"] > last[col] else "Below"
                indicator_data.append({
                    "Category": "Trend",
                    "Indicator": col.replace("_", " "),
                    "Value": f"${last[col]:.2f}",
                    "Position": pos,
                })

        if "MACD" in df.columns:
            indicator_data.append({
                "Category": "Trend",
                "Indicator": "MACD",
                "Value": f"{last['MACD']:.3f}",
                "Position": "Bullish" if last["MACD"] > last["MACD_Signal"] else "Bearish",
            })

        if "ADX" in df.columns and not np.isnan(last.get("ADX", np.nan)):
            indicator_data.append({
                "Category": "Trend",
                "Indicator": "ADX",
                "Value": f"{last['ADX']:.1f}",
                "Position": "Strong" if last["ADX"] > 25 else "Weak",
            })

        # Momentum
        if "RSI" in df.columns:
            rsi_val = last["RSI"]
            zone = "Overbought" if rsi_val > 70 else ("Oversold" if rsi_val < 30 else "Neutral")
            indicator_data.append({
                "Category": "Momentum",
                "Indicator": "RSI (14)",
                "Value": f"{rsi_val:.1f}",
                "Position": zone,
            })

        if "Stoch_K" in df.columns:
            indicator_data.append({
                "Category": "Momentum",
                "Indicator": "Stochastic %K",
                "Value": f"{last['Stoch_K']:.1f}",
                "Position": "Overbought" if last["Stoch_K"] > 80 else (
                    "Oversold" if last["Stoch_K"] < 20 else "Neutral"),
            })

        if "ROC" in df.columns and not np.isnan(last.get("ROC", np.nan)):
            indicator_data.append({
                "Category": "Momentum",
                "Indicator": "ROC (12)",
                "Value": f"{last['ROC']:.2f}%",
                "Position": "Positive" if last["ROC"] > 0 else "Negative",
            })

        # Volatility
        if "ATR" in df.columns:
            indicator_data.append({
                "Category": "Volatility",
                "Indicator": "ATR (14)",
                "Value": f"${last['ATR']:.2f}",
                "Position": "",
            })

        if "BB_Pct" in df.columns:
            indicator_data.append({
                "Category": "Volatility",
                "Indicator": "BB %B",
                "Value": f"{last['BB_Pct']:.2f}",
                "Position": "Above upper" if last["BB_Pct"] > 1 else (
                    "Below lower" if last["BB_Pct"] < 0 else "Within bands"),
            })

        # Volume
        if "Rel_Vol" in df.columns:
            indicator_data.append({
                "Category": "Volume",
                "Indicator": "Relative Volume",
                "Value": f"{last['Rel_Vol']:.2f}×",
                "Position": "High" if last["Rel_Vol"] > 1.5 else (
                    "Low" if last["Rel_Vol"] < 0.5 else "Normal"),
            })

        if "OBV" in df.columns:
            obv_trend = "Rising" if df["OBV"].iloc[-1] > df["OBV"].iloc[-5] else "Falling"
            indicator_data.append({
                "Category": "Volume",
                "Indicator": "OBV Trend",
                "Value": f"{last['OBV']:,.0f}",
                "Position": obv_trend,
            })

        # Structure
        if "Support" in df.columns:
            indicator_data.append({
                "Category": "Structure",
                "Indicator": "Support",
                "Value": f"${df['Support'].iloc[-1]:.2f}",
                "Position": "",
            })
        if "Resistance" in df.columns:
            indicator_data.append({
                "Category": "Structure",
                "Indicator": "Resistance",
                "Value": f"${df['Resistance'].iloc[-1]:.2f}",
                "Position": "",
            })

        if indicator_data:
            st.dataframe(
                pd.DataFrame(indicator_data),
                use_container_width=True,
                hide_index=True,
                key="an_indicators",
            )

        # Regime
        st.markdown("---")
        st.markdown(f"**Market Regime:** {regime.label.replace('_', ' ').title()}")
        st.markdown(f"> {regime.description}")

        if mtf_result:
            st.markdown(f"**Multi-Timeframe:** {mtf_result.description}")

    # ── Tab: Candlestick Detections ──
    with tab_candles:
        st.markdown("### Detected Candlestick Patterns")
        if patterns:
            pat_rows = []
            for p in patterns:
                pat_rows.append({
                    "Pattern": p.name,
                    "Direction": p.direction.title(),
                    "Raw Strength": f"{p.raw_strength:.2f}",
                    "Contextual Strength": f"{p.contextual_strength:.2f}",
                    "Description": p.description,
                })
            st.dataframe(
                pd.DataFrame(pat_rows),
                use_container_width=True,
                hide_index=True,
                key="an_patterns",
            )
        else:
            st.info("No notable candlestick patterns detected in the recent lookback window.")

    # ── Tab: Score Breakdown ──
    with tab_scores:
        st.markdown("### Signal Sub-Score Breakdown")
        col_r, col_t = st.columns([1, 1])
        with col_r:
            st.plotly_chart(
                build_score_radar(signal.sub_scores.as_dict()),
                use_container_width=True, key="an_radar",
            )
        with col_t:
            for k, v in signal.sub_scores.as_dict().items():
                w = signal.weights_used.get(k, 0)
                label = k.replace("_", " ").title()
                bar_color = C.BULLISH if v > 60 else (C.BEARISH if v < 40 else C.NEUTRAL)
                st.markdown(f"**{label}**: {v:.0f}/100 *(weight {w:.0%})*")
                st.progress(v / 100)

            st.markdown("---")
            st.markdown(f"**Composite Score:** {signal.composite_score:.0f}/100")
            st.markdown(f"**Signal:** {signal.signal}")
            st.markdown(f"**Confidence:** {signal.confidence:.0f}%")

        # ── ML Probability Section ──
        ml_result = st.session_state.get("_ml_result")
        if ml_result:
            st.markdown("---")
            with st.expander("🤖 ML Probability Estimate", expanded=True):
                ml_c1, ml_c2 = st.columns(2)
                with ml_c1:
                    st.markdown("**Probability of Upside**")
                    prob_color = C.BULLISH if ml_result.probability_up > 0.55 else (
                        C.BEARISH if ml_result.probability_up < 0.45 else C.NEUTRAL)
                    st.markdown(f"### {ml_result.probability_up:.1%}")
                    st.markdown(confidence_bar(ml_result.probability_up * 100, prob_color),
                                unsafe_allow_html=True)
                with ml_c2:
                    st.markdown("**Probability of Downside**")
                    st.markdown(f"### {ml_result.probability_down:.1%}")
                    st.markdown(confidence_bar(ml_result.probability_down * 100, C.BEARISH),
                                unsafe_allow_html=True)

                ml_d1, ml_d2, ml_d3 = st.columns(3)
                with ml_d1:
                    st.metric("Model Accuracy", f"{ml_result.model_accuracy:.1%}")
                with ml_d2:
                    st.metric("AUC Score", f"{ml_result.model_auc:.3f}")
                with ml_d3:
                    agree = "✅ Agrees" if ml_result.agreement_with_rules else "⚠️ Diverges"
                    st.metric("ML vs Rules", agree)

                st.caption(
                    f"Trained on {ml_result.samples_trained:,} samples using "
                    f"{ml_result.features_used} features. This is a supplementary "
                    f"probability estimate — not a standalone signal."
                )

    # ── Tab: Bull / Bear ──
    with tab_cases:
        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown(explainer.bull_case(df, signal, risk))
        with col_b:
            st.markdown(explainer.bear_case(df, signal, risk))

        st.markdown("---")
        st.markdown(explainer.what_would_change(signal, risk))
        st.markdown("---")
        st.markdown(explainer.key_levels(df, risk))
