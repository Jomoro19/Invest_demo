"""
QuantVision — Dashboard Page
===============================
Quick overview: ticker, price, signal, confidence, regime, chart, and
summary explanation. Now with ML probability, news sentiment, and export.
"""

from __future__ import annotations

import streamlit as st
import numpy as np

from config import PERIOD_OPTIONS, INTERVAL_OPTIONS, Colors as C, DISCLAIMER
from core.data_provider import get_provider
from core.indicators import IndicatorEngine
from core.candlestick import CandlestickAnalyzer
from core.regime import RegimeDetector
from core.signal_engine import SignalEngine
from core.multi_timeframe import MultiTimeframeAnalyzer
from core.risk_manager import RiskManager
from core.explainer import Explainer
from core.ml_engine import MLEngine
from core.news_sentiment import fetch_news_sentiment
from core.exporter import export_csv, export_report
from ui.theme import signal_badge, confidence_bar
from ui.charts import build_main_chart, build_volume_chart


def render_dashboard():
    st.markdown("# 🏠 Dashboard")

    ticker = st.session_state.get("ticker", "AAPL")
    period_key = st.session_state.get("period", "6 Months")
    interval_key = st.session_state.get("interval", "1 Day")
    period = PERIOD_OPTIONS[period_key]
    interval = INTERVAL_OPTIONS[interval_key]
    mode = st.session_state.get("mode", "balanced")
    user_mode = st.session_state.get("user_mode", "Beginner").lower()

    if not st.session_state.get("analyzed"):
        st.info("👈 Enter a ticker and click **Analyze** to begin.")
        return

    with st.spinner(f"Fetching data for {ticker}…"):
        provider = get_provider()
        valid, msg = provider.validate_ticker(ticker)
        if not valid:
            st.error(msg)
            return
        df = provider.fetch_ohlcv(ticker, period, interval)
        if df.empty:
            st.error(f"No data returned for {ticker}. Try a different period or interval.")
            return
        info = provider.get_ticker_info(ticker)

    # ── Compute everything ──
    ind_engine = IndicatorEngine()
    df = ind_engine.compute_all(df)

    candle_analyzer = CandlestickAnalyzer()
    patterns = candle_analyzer.analyze(df)

    regime_detector = RegimeDetector()
    regime = regime_detector.detect(df)

    mtf = MultiTimeframeAnalyzer()
    mtf_result = mtf.analyze(ticker, interval, regime.trend_direction)
    mtf_alignment = mtf_result.alignment_score if mtf_result else 0.0

    signal_engine = SignalEngine(mode=mode)
    signal = signal_engine.compute(df, regime, patterns, mtf_alignment)

    risk_mgr = RiskManager(
        account_size=st.session_state.get("account_size", 100_000),
        risk_pct=st.session_state.get("risk_pct", 1.0),
    )
    risk = risk_mgr.plan(df, signal.signal)

    # ── ML Probability ──
    ml_result = None
    try:
        ml_engine = MLEngine()
        ml_result = ml_engine.predict(df, signal.signal)
    except Exception:
        pass

    explainer = Explainer(mode=user_mode)

    # Store in session for other pages
    st.session_state["_df"] = df
    st.session_state["_signal"] = signal
    st.session_state["_regime"] = regime
    st.session_state["_patterns"] = patterns
    st.session_state["_risk"] = risk
    st.session_state["_info"] = info
    st.session_state["_mtf"] = mtf_result
    st.session_state["_ml_result"] = ml_result

    # ── Header metrics ──
    last = df.iloc[-1]
    close = last["Close"]
    prev_close = info.get("previous_close") or df["Close"].iloc[-2] if len(df) > 1 else close
    daily_chg = ((close - prev_close) / prev_close) * 100
    chg_color = C.BULLISH if daily_chg >= 0 else C.BEARISH

    name = info.get("name", ticker)
    st.markdown(f"### {name} ({ticker})")

    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.metric("Price", f"${close:.2f}", f"{daily_chg:+.2f}%")
    with col2:
        st.markdown(f"**Signal**")
        st.markdown(signal_badge(signal.signal), unsafe_allow_html=True)
    with col3:
        st.metric("Composite Score", f"{signal.composite_score:.0f}/100")
    with col4:
        st.metric("Confidence", f"{signal.confidence:.0f}%")
        color = C.BULLISH if signal.confidence > 60 else (C.NEUTRAL if signal.confidence > 35 else C.BEARISH)
        st.markdown(confidence_bar(signal.confidence, color), unsafe_allow_html=True)
    with col5:
        st.metric("Regime", regime.label.replace("_", " ").title())

    # ── ML Probability Row ──
    if ml_result:
        st.markdown("---")
        ml1, ml2, ml3, ml4 = st.columns(4)
        with ml1:
            prob_color = C.BULLISH if ml_result.probability_up > 0.55 else (
                C.BEARISH if ml_result.probability_up < 0.45 else C.NEUTRAL)
            st.metric("ML P(Up)", f"{ml_result.probability_up:.1%}")
            st.markdown(confidence_bar(ml_result.probability_up * 100, prob_color),
                        unsafe_allow_html=True)
        with ml2:
            st.metric("ML P(Down)", f"{ml_result.probability_down:.1%}")
        with ml3:
            st.metric("Model Accuracy", f"{ml_result.model_accuracy:.1%}")
            st.caption(f"AUC: {ml_result.model_auc:.3f}")
        with ml4:
            agree_icon = "✅" if ml_result.agreement_with_rules else "⚠️"
            st.metric("ML-Rules Agreement", agree_icon)
            st.caption(
                "ML confirms rule signal" if ml_result.agreement_with_rules
                else "ML diverges from rules"
            )

    # ── Chart ──
    st.plotly_chart(
        build_main_chart(df, patterns=patterns, risk=risk,
                         title=f"{ticker} — {interval_key} Candles"),
        use_container_width=True, key="dash_main_chart",
    )

    # ── Volume ──
    st.plotly_chart(build_volume_chart(df), use_container_width=True, key="dash_vol_chart")

    # ── Summary ──
    st.markdown("---")
    summary = explainer.summary(ticker, df, signal, regime, risk, patterns)
    st.markdown(summary)

    # ── Key Levels ──
    with st.expander("📍 Key Levels to Watch"):
        st.markdown(explainer.key_levels(df, risk))

    # ── Multi-Timeframe ──
    if mtf_result:
        with st.expander("🔄 Multi-Timeframe Analysis"):
            st.markdown(mtf_result.description)

    # ── News Sentiment ──
    with st.expander("📰 News Sentiment"):
        news = fetch_news_sentiment(ticker)
        if news and news.headlines:
            # Overall sentiment
            sent_color = (C.BULLISH if news.overall_label == "Bullish"
                          else C.BEARISH if news.overall_label == "Bearish"
                          else C.NEUTRAL)
            st.markdown(
                f'<div style="font-size:1.1rem;margin-bottom:12px;">'
                f'Overall Sentiment: <span style="color:{sent_color};font-weight:700;">'
                f'{news.overall_label}</span> '
                f'<span style="color:{C.TEXT_SECONDARY};">({news.overall_score:+.2f})</span>'
                f'</div>',
                unsafe_allow_html=True,
            )
            for item in news.headlines:
                ic = (C.BULLISH if item.sentiment_label == "Bullish"
                      else C.BEARISH if item.sentiment_label == "Bearish"
                      else C.TEXT_SECONDARY)
                st.markdown(
                    f'<div style="margin-bottom:6px;">'
                    f'<span style="color:{ic};font-weight:600;">●</span> '
                    f'{item.title} '
                    f'<span style="color:{C.TEXT_SECONDARY};font-size:0.8rem;">'
                    f'— {item.publisher}</span></div>',
                    unsafe_allow_html=True,
                )
        else:
            st.info("No recent news available for this ticker.")

    # ── Export ──
    st.markdown("---")
    st.markdown("### 📥 Export")
    exp1, exp2 = st.columns(2)
    with exp1:
        csv_data = export_csv(df, ticker)
        st.download_button(
            "📊 Download CSV Data",
            data=csv_data,
            file_name=f"{ticker}_quantvision_data.csv",
            mime="text/csv",
            use_container_width=True,
            key="dash_csv_dl",
        )
    with exp2:
        report = export_report(ticker, signal, regime, risk, info, ml_result)
        st.download_button(
            "📝 Download Analysis Report",
            data=report,
            file_name=f"{ticker}_quantvision_report.txt",
            mime="text/plain",
            use_container_width=True,
            key="dash_report_dl",
        )
