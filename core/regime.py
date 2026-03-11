"""
QuantVision — Market Regime Detector
======================================
Classifies the current market environment into one of six regimes so
the signal engine can adjust its factor weights dynamically.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from config import REGIME_PARAMS as RP


@dataclass
class RegimeResult:
    label: str          # e.g. "STRONG_UPTREND"
    description: str    # human-readable
    trend_direction: str  # "up" | "down" | "flat"
    strength: float     # 0-1


class RegimeDetector:
    """Detect market regime from indicator-enriched DataFrame."""

    REGIMES = {
        "STRONG_UPTREND":   ("Strong Uptrend",    "up"),
        "UPTREND":          ("Uptrend",            "up"),
        "SIDEWAYS":         ("Sideways / Ranging", "flat"),
        "DOWNTREND":        ("Downtrend",          "down"),
        "STRONG_DOWNTREND": ("Strong Downtrend",   "down"),
        "HIGH_VOLATILITY":  ("High Volatility",    "flat"),
    }

    def detect(self, df: pd.DataFrame) -> RegimeResult:
        """Classify the current regime based on ADX, SMA slope, ATR."""
        if len(df) < 30:
            return RegimeResult("SIDEWAYS", "Insufficient data for regime detection", "flat", 0.5)

        last = df.iloc[-1]
        adx = last.get("ADX", 15)
        close = last["Close"]

        # SMA slope (20-bar) — normalised by price
        if "SMA_20" in df.columns:
            sma20_now = df["SMA_20"].iloc[-1]
            sma20_prev = df["SMA_20"].iloc[-6] if len(df) > 6 else sma20_now
            sma_slope = (sma20_now - sma20_prev) / (sma20_prev + 1e-10)
        else:
            sma_slope = 0

        # ATR percentile (volatility context)
        atr_pct = 50.0
        if "ATR" in df.columns:
            atr_series = df["ATR"].dropna()
            if len(atr_series) > 10:
                current_atr = atr_series.iloc[-1]
                atr_pct = (atr_series < current_atr).mean() * 100

        # MA alignment
        ma_alignment = self._ma_alignment(df)

        # ── Classification logic ──
        if atr_pct >= RP.atr_pct_high and adx < RP.adx_strong:
            return RegimeResult("HIGH_VOLATILITY",
                                "Vol is elevated with no strong directional trend",
                                "flat", 0.6)

        if adx >= RP.adx_strong:
            if sma_slope > RP.sma_slope_threshold and ma_alignment > 0:
                return RegimeResult("STRONG_UPTREND",
                                    "Strong bullish trend with clear directional momentum",
                                    "up", min(adx / 50, 1.0))
            elif sma_slope < -RP.sma_slope_threshold and ma_alignment < 0:
                return RegimeResult("STRONG_DOWNTREND",
                                    "Strong bearish trend with clear directional momentum",
                                    "down", min(adx / 50, 1.0))

        if adx >= RP.adx_weak:
            if sma_slope > 0 and ma_alignment >= 0:
                return RegimeResult("UPTREND",
                                    "Moderate bullish trend in place",
                                    "up", 0.6)
            elif sma_slope < 0 and ma_alignment <= 0:
                return RegimeResult("DOWNTREND",
                                    "Moderate bearish trend in place",
                                    "down", 0.6)

        return RegimeResult("SIDEWAYS",
                            "No clear trend — range-bound or choppy conditions",
                            "flat", 0.4)

    # ────────────────────────────────────────────────────────────────
    @staticmethod
    def _ma_alignment(df: pd.DataFrame) -> int:
        """Return +1 if bullish MA stack, -1 if bearish, 0 if mixed."""
        cols = [c for c in ["EMA_9", "EMA_21", "SMA_50", "SMA_200"]
                if c in df.columns and not np.isnan(df[c].iloc[-1])]
        if len(cols) < 2:
            return 0
        vals = [df[c].iloc[-1] for c in cols]
        if all(vals[i] >= vals[i + 1] for i in range(len(vals) - 1)):
            return 1
        if all(vals[i] <= vals[i + 1] for i in range(len(vals) - 1)):
            return -1
        return 0
