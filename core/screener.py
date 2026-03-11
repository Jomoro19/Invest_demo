"""
QuantVision — Stock Screener
===============================
Scan a list of tickers against the signal engine and return a ranked
DataFrame of opportunities with signal, confidence, and setup category.
"""

from __future__ import annotations

from typing import List, Optional

import pandas as pd
import streamlit as st

from core.data_provider import get_provider
from core.indicators import IndicatorEngine
from core.candlestick import CandlestickAnalyzer
from core.regime import RegimeDetector
from core.signal_engine import SignalEngine


class Screener:
    """Batch-scan tickers and rank by signal quality."""

    CATEGORIES = {
        "bullish_reversal": "Bullish Reversal",
        "breakout": "Breakout",
        "momentum": "Strong Momentum",
        "oversold_bounce": "Oversold Bounce",
        "bearish_breakdown": "Bearish Breakdown",
        "high_volume": "High Volume Anomaly",
    }

    def __init__(self, mode: str = "balanced"):
        self.provider = get_provider()
        self.indicator_engine = IndicatorEngine()
        self.candle_analyzer = CandlestickAnalyzer()
        self.regime_detector = RegimeDetector()
        self.signal_engine = SignalEngine(mode=mode)

    def scan(
        self,
        tickers: List[str],
        period: str = "6mo",
        interval: str = "1d",
        progress_callback=None,
    ) -> pd.DataFrame:
        """Scan tickers and return a DataFrame ranked by composite score."""
        rows = []
        for idx, ticker in enumerate(tickers):
            if progress_callback:
                progress_callback(idx / len(tickers), f"Scanning {ticker}…")
            try:
                result = self._analyze_one(ticker, period, interval)
                if result:
                    rows.append(result)
            except Exception:
                continue

        if not rows:
            return pd.DataFrame()

        df = pd.DataFrame(rows)
        df = df.sort_values("Score", ascending=False).reset_index(drop=True)
        return df

    def _analyze_one(self, ticker: str, period: str, interval: str) -> Optional[dict]:
        df = self.provider.fetch_ohlcv(ticker, period, interval)
        if df.empty or len(df) < 30:
            return None

        df = self.indicator_engine.compute_all(df)
        patterns = self.candle_analyzer.analyze(df)
        regime = self.regime_detector.detect(df)
        sig = self.signal_engine.compute(df, regime, patterns)

        last = df.iloc[-1]
        close = last["Close"]
        category = self._categorize(df, sig, patterns, regime)

        return {
            "Ticker": ticker.upper(),
            "Price": round(close, 2),
            "Signal": sig.signal,
            "Score": sig.composite_score,
            "Confidence": sig.confidence,
            "Regime": regime.label.replace("_", " ").title(),
            "Category": category,
            "RSI": round(last.get("RSI", 0), 1) if "RSI" in df.columns else None,
            "Rel Vol": round(last.get("Rel_Vol", 0), 1) if "Rel_Vol" in df.columns else None,
            "Summary": sig.reasons[0] if sig.reasons else "",
        }

    def _categorize(self, df, sig, patterns, regime) -> str:
        last = df.iloc[-1]

        # Oversold bounce
        rsi = last.get("RSI", 50)
        if rsi < 30 and sig.signal in ("Buy", "Strong Buy"):
            return self.CATEGORIES["oversold_bounce"]

        # Bullish reversal
        bullish_pats = [p for p in patterns if p.direction == "bullish" and p.contextual_strength > 0.5]
        if bullish_pats and regime.trend_direction == "down":
            return self.CATEGORIES["bullish_reversal"]

        # Bearish breakdown
        if sig.signal in ("Sell", "Strong Sell") and regime.trend_direction == "down":
            return self.CATEGORIES["bearish_breakdown"]

        # High volume anomaly
        rel_vol = last.get("Rel_Vol", 1)
        if rel_vol > 2.5:
            return self.CATEGORIES["high_volume"]

        # Breakout
        if "Resistance" in df.columns:
            res = df["Resistance"].iloc[-1]
            if last["Close"] > res * 0.99 and sig.signal in ("Buy", "Strong Buy"):
                return self.CATEGORIES["breakout"]

        # Default to momentum
        if sig.signal in ("Buy", "Strong Buy"):
            return self.CATEGORIES["momentum"]

        return "—"
