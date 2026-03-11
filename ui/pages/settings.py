"""
QuantVision — Settings & Methodology Page
============================================
Explains the methodology, signal framework, and lets advanced users
customise weights.
"""

from __future__ import annotations

import streamlit as st
from config import DEFAULT_WEIGHTS, DISCLAIMER


def render_settings():
    st.markdown("# ⚙️ Settings & Methodology")

    tab_method, tab_weights, tab_about = st.tabs([
        "📖 Methodology", "⚖️ Custom Weights", "ℹ️ About"
    ])

    # ── Methodology ──
    with tab_method:
        st.markdown("""
### How QuantVision Works

QuantVision is a **multi-factor, regime-aware** technical analysis engine
that combines seven independent sub-scores into a single composite signal.

#### Signal Sub-Components

| Factor | Description | Default Weight |
|--------|-------------|----------------|
| **Trend** | MA alignment, MACD direction, ADX strength | 25% |
| **Momentum** | RSI, Stochastic, ROC — regime-adjusted interpretation | 20% |
| **Candlestick** | Pattern detection weighted by context (trend, S/R, volume) | 15% |
| **Volume** | Relative volume, OBV divergence analysis | 10% |
| **Volatility** | Bollinger position, BB squeeze detection | 10% |
| **Support/Resistance** | Proximity to pivot-based S/R levels | 10% |
| **Multi-Timeframe** | Higher-timeframe trend confirmation | 10% |

#### Regime Detection

The engine classifies the market into one of six regimes using ADX,
SMA slope, and ATR percentile:

- **Strong Uptrend / Strong Downtrend** — directional, ADX > 25
- **Uptrend / Downtrend** — moderate trend, ADX > 15
- **Sideways** — no clear trend, range conditions
- **High Volatility** — elevated ATR without clear direction

Sub-score weights **automatically shift by regime**. For example, trend
weight increases in strong trends, while oscillator weight increases in
ranges.

#### Confidence Model

Confidence reflects **how strongly the sub-scores agree**. High
confidence means the trend, momentum, volume, and other factors align
in the same direction. Low confidence means mixed signals.

#### Risk Management

The risk plan uses a hybrid of ATR-based and swing-based stop-loss
placement. The tighter of the two is recommended. Position sizing
follows a fixed-percentage-risk model.

#### What This Is NOT

- This is **not** financial advice.
- This is **not** a guarantee of future performance.
- This tool should be used as **one input** in a broader research process.
""")

    # ── Custom Weights ──
    with tab_weights:
        st.markdown("### Customise Signal Weights (Advanced)")
        st.caption("Adjust the relative importance of each sub-score. Weights will be normalised to sum to 100%.")

        w = DEFAULT_WEIGHTS.as_dict()
        new_weights = {}
        for key, default_val in w.items():
            label = key.replace("_", " ").title()
            new_weights[key] = st.slider(
                label, 0.0, 1.0, default_val, 0.05, key=f"w_{key}",
            )

        total = sum(new_weights.values())
        if total > 0:
            normalised = {k: v / total for k, v in new_weights.items()}
        else:
            normalised = w

        st.markdown("**Normalised Weights:**")
        for k, v in normalised.items():
            st.markdown(f"- {k.replace('_', ' ').title()}: {v:.1%}")

        if st.button("Apply Custom Weights"):
            st.session_state["custom_weights"] = normalised
            st.success("✅ Custom weights applied. Re-run the Dashboard to see the effect.")

    # ── About ──
    with tab_about:
        st.markdown("""
### About QuantVision

**Version:** 1.0.0  
**Built with:** Python, Streamlit, Plotly, yfinance, pandas-ta, scikit-learn

QuantVision is an educational and analytical tool designed for learning
about technical analysis and quantitative trading signals.

#### Data Sources
- Market data via [yfinance](https://github.com/ranaroussi/yfinance)
- Indicators computed using custom implementations

#### Future Roadmap
- 📰 News & sentiment integration
- 📊 Fundamental data layer (P/E, EPS growth, etc.)
- 🤖 LLM-powered explanation assistant
- 🔔 Real-time alerts & monitoring
- 📱 Mobile-responsive design
- 🔗 Broker integration for paper trading
- 💱 Crypto, ETF, and Forex support

---
""")
        st.markdown(DISCLAIMER)
