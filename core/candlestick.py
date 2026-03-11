"""
QuantVision — Candlestick Pattern Analyzer
============================================
Detects 12+ candlestick patterns and scores them contextually based on
trend direction, proximity to support/resistance, and volume conditions.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

import numpy as np
import pandas as pd


@dataclass
class CandlePattern:
    """One detected candlestick pattern."""
    name: str
    index: int                # row position in the DataFrame
    direction: str            # 'bullish' | 'bearish' | 'neutral'
    raw_strength: float       # base score 0-1
    contextual_strength: float  # adjusted for trend, S/R, volume
    description: str


class CandlestickAnalyzer:
    """Detect and contextually score candlestick patterns."""

    # Canonical body/wick ratios
    DOJI_THRESHOLD = 0.05      # body < 5% of range
    SMALL_BODY = 0.30
    LONG_WICK_RATIO = 2.0      # wick at least 2× body

    def analyze(self, df: pd.DataFrame) -> List[CandlePattern]:
        """Return all patterns detected in the last 20 bars."""
        patterns: List[CandlePattern] = []
        if len(df) < 5:
            return patterns

        lookback = min(20, len(df) - 2)
        for i in range(len(df) - lookback, len(df)):
            patterns.extend(self._detect_single(df, i))
            patterns.extend(self._detect_double(df, i))
            patterns.extend(self._detect_triple(df, i))

        # Contextual adjustment
        patterns = [self._apply_context(p, df) for p in patterns]
        return patterns

    # ────────────────────────────────────────────────────────────────
    #  Helper geometry
    # ────────────────────────────────────────────────────────────────
    @staticmethod
    def _body(row) -> float:
        return abs(row["Close"] - row["Open"])

    @staticmethod
    def _range(row) -> float:
        return row["High"] - row["Low"] + 1e-10

    @staticmethod
    def _upper_wick(row) -> float:
        return row["High"] - max(row["Close"], row["Open"])

    @staticmethod
    def _lower_wick(row) -> float:
        return min(row["Close"], row["Open"]) - row["Low"]

    @staticmethod
    def _is_bullish(row) -> bool:
        return row["Close"] > row["Open"]

    @staticmethod
    def _is_bearish(row) -> bool:
        return row["Close"] < row["Open"]

    def _body_ratio(self, row) -> float:
        return self._body(row) / self._range(row)

    # ────────────────────────────────────────────────────────────────
    #  Single-candle patterns
    # ────────────────────────────────────────────────────────────────
    def _detect_single(self, df: pd.DataFrame, i: int) -> List[CandlePattern]:
        pats: List[CandlePattern] = []
        row = df.iloc[i]
        body = self._body(row)
        rng = self._range(row)
        br = body / rng
        uw = self._upper_wick(row)
        lw = self._lower_wick(row)

        # Doji
        if br < self.DOJI_THRESHOLD:
            pats.append(CandlePattern("Doji", i, "neutral", 0.3, 0.3,
                                      "Indecision — open ≈ close"))

        # Hammer (bullish) — small body at top, long lower wick
        if br < self.SMALL_BODY and lw > self.LONG_WICK_RATIO * body and uw < body:
            pats.append(CandlePattern("Hammer", i, "bullish", 0.6, 0.6,
                                      "Potential bullish reversal — buyers stepped in"))

        # Hanging Man (bearish) — same shape as hammer but in uptrend
        if br < self.SMALL_BODY and lw > self.LONG_WICK_RATIO * body and uw < body:
            pats.append(CandlePattern("Hanging Man", i, "bearish", 0.5, 0.5,
                                      "Warning sign in uptrend — selling pressure appeared"))

        # Shooting Star (bearish) — small body at bottom, long upper wick
        if br < self.SMALL_BODY and uw > self.LONG_WICK_RATIO * body and lw < body:
            pats.append(CandlePattern("Shooting Star", i, "bearish", 0.6, 0.6,
                                      "Bearish reversal signal — rejected higher prices"))

        # Marubozu — almost no wicks
        if br > 0.90:
            direction = "bullish" if self._is_bullish(row) else "bearish"
            pats.append(CandlePattern("Marubozu", i, direction, 0.7, 0.7,
                                      f"Strong {direction} conviction — full-body candle"))

        # Spinning Top — small body, both wicks present
        if self.DOJI_THRESHOLD < br < self.SMALL_BODY and uw > body * 0.5 and lw > body * 0.5:
            pats.append(CandlePattern("Spinning Top", i, "neutral", 0.2, 0.2,
                                      "Indecision with moderate range"))

        return pats

    # ────────────────────────────────────────────────────────────────
    #  Two-candle patterns
    # ────────────────────────────────────────────────────────────────
    def _detect_double(self, df: pd.DataFrame, i: int) -> List[CandlePattern]:
        pats: List[CandlePattern] = []
        if i < 1:
            return pats
        prev = df.iloc[i - 1]
        curr = df.iloc[i]

        # Bullish Engulfing
        if (self._is_bearish(prev) and self._is_bullish(curr)
                and curr["Open"] <= prev["Close"]
                and curr["Close"] >= prev["Open"]
                and self._body(curr) > self._body(prev)):
            pats.append(CandlePattern("Bullish Engulfing", i, "bullish", 0.75, 0.75,
                                      "Buyers overwhelmed prior selling candle"))

        # Bearish Engulfing
        if (self._is_bullish(prev) and self._is_bearish(curr)
                and curr["Open"] >= prev["Close"]
                and curr["Close"] <= prev["Open"]
                and self._body(curr) > self._body(prev)):
            pats.append(CandlePattern("Bearish Engulfing", i, "bearish", 0.75, 0.75,
                                      "Sellers overwhelmed prior buying candle"))

        # Bullish Harami
        if (self._is_bearish(prev) and self._is_bullish(curr)
                and curr["Open"] >= prev["Close"]
                and curr["Close"] <= prev["Open"]
                and self._body(curr) < self._body(prev) * 0.6):
            pats.append(CandlePattern("Bullish Harami", i, "bullish", 0.5, 0.5,
                                      "Selling momentum may be waning"))

        # Bearish Harami
        if (self._is_bullish(prev) and self._is_bearish(curr)
                and curr["Open"] <= prev["Close"]
                and curr["Close"] >= prev["Open"]
                and self._body(curr) < self._body(prev) * 0.6):
            pats.append(CandlePattern("Bearish Harami", i, "bearish", 0.5, 0.5,
                                      "Buying momentum may be fading"))

        # Tweezer Bottom
        if (abs(prev["Low"] - curr["Low"]) / self._range(prev) < 0.02
                and self._is_bearish(prev) and self._is_bullish(curr)):
            pats.append(CandlePattern("Tweezer Bottom", i, "bullish", 0.6, 0.6,
                                      "Double test of support level — potential reversal"))

        # Tweezer Top
        if (abs(prev["High"] - curr["High"]) / self._range(prev) < 0.02
                and self._is_bullish(prev) and self._is_bearish(curr)):
            pats.append(CandlePattern("Tweezer Top", i, "bearish", 0.6, 0.6,
                                      "Double rejection at resistance — potential reversal"))

        return pats

    # ────────────────────────────────────────────────────────────────
    #  Three-candle patterns
    # ────────────────────────────────────────────────────────────────
    def _detect_triple(self, df: pd.DataFrame, i: int) -> List[CandlePattern]:
        pats: List[CandlePattern] = []
        if i < 2:
            return pats
        p2 = df.iloc[i - 2]
        p1 = df.iloc[i - 1]
        curr = df.iloc[i]

        # Morning Star (bullish)
        if (self._is_bearish(p2) and self._body_ratio(p1) < self.SMALL_BODY
                and self._is_bullish(curr)
                and curr["Close"] > (p2["Open"] + p2["Close"]) / 2):
            pats.append(CandlePattern("Morning Star", i, "bullish", 0.8, 0.8,
                                      "Classic three-candle bullish reversal"))

        # Evening Star (bearish)
        if (self._is_bullish(p2) and self._body_ratio(p1) < self.SMALL_BODY
                and self._is_bearish(curr)
                and curr["Close"] < (p2["Open"] + p2["Close"]) / 2):
            pats.append(CandlePattern("Evening Star", i, "bearish", 0.8, 0.8,
                                      "Classic three-candle bearish reversal"))

        return pats

    # ────────────────────────────────────────────────────────────────
    #  Contextual Adjustment
    # ────────────────────────────────────────────────────────────────
    def _apply_context(self, pat: CandlePattern, df: pd.DataFrame) -> CandlePattern:
        """Adjust strength based on trend, S/R proximity, and volume."""
        i = pat.index
        row = df.iloc[i]
        multiplier = 1.0

        # --- Trend context ---
        if "SMA_20" in df.columns and not np.isnan(df["SMA_20"].iloc[i]):
            above_sma = row["Close"] > df["SMA_20"].iloc[i]
            if pat.direction == "bullish" and not above_sma:
                # Bullish pattern below SMA = potential reversal (high value)
                multiplier *= 1.2
            elif pat.direction == "bearish" and above_sma:
                multiplier *= 1.2
            elif pat.direction == "bullish" and above_sma:
                # Continuation — moderate
                multiplier *= 1.0
            else:
                multiplier *= 0.8

        # --- Support / Resistance proximity ---
        if "Support" in df.columns and "Resistance" in df.columns:
            support = df["Support"].iloc[-1]
            resistance = df["Resistance"].iloc[-1]
            price = row["Close"]
            rng = resistance - support if resistance > support else 1

            dist_to_support = (price - support) / rng
            dist_to_resistance = (resistance - price) / rng

            if pat.direction == "bullish" and dist_to_support < 0.15:
                multiplier *= 1.3  # Bullish near support → strong
            elif pat.direction == "bearish" and dist_to_resistance < 0.15:
                multiplier *= 1.3  # Bearish near resistance → strong
            elif pat.direction == "bullish" and dist_to_resistance < 0.1:
                multiplier *= 0.6  # Bullish right at resistance → weaker
            elif pat.direction == "bearish" and dist_to_support < 0.1:
                multiplier *= 0.6

        # --- Volume context ---
        if "Rel_Vol" in df.columns and not np.isnan(df["Rel_Vol"].iloc[i]):
            rv = df["Rel_Vol"].iloc[i]
            if rv > 1.5:
                multiplier *= 1.2
            elif rv < 0.5:
                multiplier *= 0.7

        pat.contextual_strength = round(min(pat.raw_strength * multiplier, 1.0), 3)
        return pat
