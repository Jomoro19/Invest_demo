"""
QuantVision — Explainability Layer
====================================
Generates plain-English summaries, bull/bear cases, and key-level
callouts for every signal. Supports Beginner and Advanced detail levels.
"""

from __future__ import annotations

from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from core.candlestick import CandlePattern
from core.regime import RegimeResult
from core.risk_manager import RiskPlan
from core.signal_engine import SignalResult


class Explainer:
    """Turn raw signal data into human-readable analysis."""

    def __init__(self, mode: str = "beginner"):
        """mode: 'beginner' or 'advanced'"""
        self.mode = mode

    # ================================================================
    #  Main summary
    # ================================================================
    def summary(
        self,
        ticker: str,
        df: pd.DataFrame,
        signal: SignalResult,
        regime: RegimeResult,
        risk: RiskPlan,
        patterns: List[CandlePattern],
    ) -> str:
        """Return a multi-paragraph plain-English explanation."""
        last = df.iloc[-1]
        close = last["Close"]
        lines: List[str] = []

        # Opening sentence
        lines.append(
            f"**{ticker.upper()}** is currently rated **{signal.signal}** "
            f"with a composite score of **{signal.composite_score:.0f}/100** "
            f"and a confidence level of **{signal.confidence:.0f}%**."
        )

        # Regime
        lines.append(
            f"\n**Market Regime:** {regime.description} "
            f"(trend direction: {regime.trend_direction})."
        )

        # Key reasons (top 5)
        if signal.reasons:
            top = signal.reasons[:5] if self.mode == "beginner" else signal.reasons
            lines.append("\n**Key Factors:**")
            for r in top:
                lines.append(f"- {r}")

        # Candlestick callout
        recent_pats = [p for p in patterns if p.index >= len(df) - 3]
        if recent_pats:
            lines.append("\n**Recent Candlestick Patterns:**")
            for p in recent_pats:
                lines.append(f"- {p.name} ({p.direction}) — {p.description}")

        # Risk plan snippet
        lines.append(
            f"\n**Trade Plan:** Entry near ${risk.entry_price:.2f}, "
            f"stop at ${risk.stop_loss_recommended:.2f}, "
            f"TP1 at ${risk.take_profit_1:.2f}, "
            f"TP2 at ${risk.take_profit_2:.2f} "
            f"(R:R = {risk.risk_reward_ratio:.1f}:1)."
        )

        if self.mode == "advanced":
            # Sub-score breakdown
            lines.append("\n**Sub-Score Breakdown:**")
            for k, v in signal.sub_scores.as_dict().items():
                w = signal.weights_used.get(k, 0)
                lines.append(f"- {k.replace('_', ' ').title()}: {v:.0f}/100 (weight {w:.0%})")

        return "\n".join(lines)

    # ================================================================
    #  Bull / Bear cases
    # ================================================================
    def bull_case(
        self, df: pd.DataFrame, signal: SignalResult, risk: RiskPlan
    ) -> str:
        close = df["Close"].iloc[-1]
        parts = ["**Bull Case:**"]
        if signal.sub_scores.trend > 60:
            parts.append("- Trend alignment supports further upside")
        if signal.sub_scores.momentum > 60:
            parts.append("- Momentum indicators are constructive")
        if signal.sub_scores.volume > 60:
            parts.append("- Volume confirms buying interest")
        if signal.sub_scores.support_resistance > 60:
            parts.append("- Price is near support; favorable risk/reward zone")
        if signal.sub_scores.multi_timeframe > 60:
            parts.append("- Higher timeframe trend confirms bullish bias")
        parts.append(f"- Upside target: ${risk.take_profit_1:.2f} — ${risk.take_profit_2:.2f}")
        if len(parts) == 1:
            parts.append("- Limited bullish evidence at this time")
        return "\n".join(parts)

    def bear_case(
        self, df: pd.DataFrame, signal: SignalResult, risk: RiskPlan
    ) -> str:
        close = df["Close"].iloc[-1]
        parts = ["**Bear Case:**"]
        if signal.sub_scores.trend < 40:
            parts.append("- Trend alignment is bearish or weakening")
        if signal.sub_scores.momentum < 40:
            parts.append("- Momentum indicators are deteriorating")
        if signal.sub_scores.volume < 40:
            parts.append("- Volume is declining or not confirming moves")
        if signal.sub_scores.support_resistance < 40:
            parts.append("- Price faces overhead resistance")
        if signal.sub_scores.multi_timeframe < 40:
            parts.append("- Higher timeframe trend conflicts with primary signal")
        parts.append(f"- Downside risk to ${risk.stop_loss_recommended:.2f}")
        if len(parts) == 1:
            parts.append("- Limited bearish evidence at this time")
        return "\n".join(parts)

    # ================================================================
    #  What would change the signal
    # ================================================================
    def what_would_change(self, signal: SignalResult, risk: RiskPlan) -> str:
        lines = ["**What Would Change This Signal:**"]
        if signal.signal in ("Strong Buy", "Buy"):
            lines.append(f"- A close below ${risk.stop_loss_recommended:.2f} would invalidate the buy thesis")
            lines.append("- A MACD bearish crossover would weaken momentum support")
            lines.append("- A volume dry-up on the next push higher would reduce conviction")
        elif signal.signal in ("Strong Sell", "Sell"):
            lines.append(f"- A close above ${risk.stop_loss_recommended:.2f} would invalidate the sell thesis")
            lines.append("- A bullish divergence on RSI would suggest a bottom may be forming")
            lines.append("- A spike in buying volume could indicate institutional accumulation")
        else:
            lines.append("- A breakout above resistance with volume would tilt toward Buy")
            lines.append("- A breakdown below support would tilt toward Sell")
            lines.append("- Currently, the signal is mixed — wait for clearer confirmation")
        return "\n".join(lines)

    # ================================================================
    #  Key levels
    # ================================================================
    def key_levels(self, df: pd.DataFrame, risk: RiskPlan) -> str:
        lines = ["**Key Levels to Watch:**"]
        if "Support" in df.columns:
            lines.append(f"- Support: ${df['Support'].iloc[-1]:.2f}")
        if "Resistance" in df.columns:
            lines.append(f"- Resistance: ${df['Resistance'].iloc[-1]:.2f}")
        lines.append(f"- Stop-Loss: ${risk.stop_loss_recommended:.2f}")
        lines.append(f"- Take-Profit 1: ${risk.take_profit_1:.2f}")
        lines.append(f"- Take-Profit 2: ${risk.take_profit_2:.2f}")
        for col in ["SMA_50", "SMA_200"]:
            if col in df.columns and not np.isnan(df[col].iloc[-1]):
                lines.append(f"- {col.replace('_', ' ')}: ${df[col].iloc[-1]:.2f}")
        return "\n".join(lines)
