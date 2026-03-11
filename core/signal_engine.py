"""
QuantVision — Weighted Signal Engine
======================================
Combines seven sub-scores (trend, momentum, candlestick, volume,
volatility, support/resistance, multi-timeframe) into a composite
signal with a confidence rating.  Adapts weights by market regime.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from config import (
    BALANCED_THRESHOLDS,
    CONSERVATIVE_THRESHOLDS,
    AGGRESSIVE_THRESHOLDS,
    DEFAULT_WEIGHTS,
    REGIME_WEIGHT_OVERRIDES,
    SignalThresholds,
    SignalWeights,
)
from core.candlestick import CandlePattern
from core.regime import RegimeResult


# ── Result Dataclasses ──────────────────────────────────────────────
@dataclass
class SubScores:
    trend: float = 50.0
    momentum: float = 50.0
    candlestick: float = 50.0
    volume: float = 50.0
    volatility: float = 50.0
    support_resistance: float = 50.0
    multi_timeframe: float = 50.0

    def as_dict(self) -> Dict[str, float]:
        return {k: round(v, 1) for k, v in self.__dict__.items()}


@dataclass
class SignalResult:
    composite_score: float        # 0-100
    signal: str                   # "Strong Buy" / "Buy" / "Neutral" / "Sell" / "Strong Sell"
    confidence: float             # 0-100
    sub_scores: SubScores
    weights_used: Dict[str, float]
    regime: str
    reasons: List[str] = field(default_factory=list)


class SignalEngine:
    """Compute a multi-factor composite signal from enriched DataFrame."""

    def __init__(self, mode: str = "balanced"):
        self.mode = mode
        self.thresholds = {
            "conservative": CONSERVATIVE_THRESHOLDS,
            "balanced": BALANCED_THRESHOLDS,
            "aggressive": AGGRESSIVE_THRESHOLDS,
        }.get(mode, BALANCED_THRESHOLDS)

    # ================================================================
    #  Main entry point
    # ================================================================
    def compute(
        self,
        df: pd.DataFrame,
        regime: RegimeResult,
        patterns: List[CandlePattern],
        mtf_alignment: float = 0.0,
        custom_weights: Optional[Dict[str, float]] = None,
    ) -> SignalResult:
        """Return composite signal from the indicator-enriched DataFrame."""
        weights = self._resolve_weights(regime.label, custom_weights)
        sub = SubScores()
        reasons: List[str] = []

        last = df.iloc[-1]

        # ── 1. Trend Score ──
        sub.trend, trend_reasons = self._score_trend(df, last)
        reasons.extend(trend_reasons)

        # ── 2. Momentum Score ──
        sub.momentum, mom_reasons = self._score_momentum(df, last, regime)
        reasons.extend(mom_reasons)

        # ── 3. Candlestick Score ──
        sub.candlestick, cs_reasons = self._score_candles(patterns)
        reasons.extend(cs_reasons)

        # ── 4. Volume Score ──
        sub.volume, vol_reasons = self._score_volume(df, last)
        reasons.extend(vol_reasons)

        # ── 5. Volatility Score ──
        sub.volatility, vola_reasons = self._score_volatility(df, last)
        reasons.extend(vola_reasons)

        # ── 6. Support / Resistance Score ──
        sub.support_resistance, sr_reasons = self._score_sr(df, last)
        reasons.extend(sr_reasons)

        # ── 7. Multi-Timeframe Score ──
        sub.multi_timeframe = 50.0 + mtf_alignment * 25.0
        if mtf_alignment > 0:
            reasons.append("Higher timeframe confirms the primary trend direction")
        elif mtf_alignment < 0:
            reasons.append("⚠️ Higher timeframe conflicts with primary trend")

        # ── Composite ──
        composite = sum(
            getattr(sub, k) * w for k, w in weights.items()
        )
        composite = np.clip(composite, 0, 100)

        signal = self._label(composite)
        confidence = self._confidence(composite, sub, regime)

        return SignalResult(
            composite_score=round(composite, 1),
            signal=signal,
            confidence=round(confidence, 1),
            sub_scores=sub,
            weights_used=weights,
            regime=regime.label,
            reasons=reasons,
        )

    # ================================================================
    #  Sub-score calculators
    # ================================================================

    def _score_trend(self, df, last) -> tuple:
        score = 50.0
        reasons = []
        close = last["Close"]

        # MA alignment
        ma_positions = 0
        ma_total = 0
        for col in ["SMA_20", "SMA_50", "SMA_200", "EMA_9", "EMA_21"]:
            if col in df.columns and not np.isnan(last.get(col, np.nan)):
                ma_total += 1
                if close > last[col]:
                    ma_positions += 1

        if ma_total > 0:
            pct_above = ma_positions / ma_total
            score = 20 + 60 * pct_above  # range 20-80
            if pct_above > 0.8:
                reasons.append(f"Price above {ma_positions}/{ma_total} moving averages — bullish alignment")
            elif pct_above < 0.2:
                reasons.append(f"Price below {ma_total - ma_positions}/{ma_total} moving averages — bearish alignment")

        # MACD direction
        if "MACD_Hist" in df.columns and not np.isnan(last.get("MACD_Hist", np.nan)):
            hist = last["MACD_Hist"]
            prev_hist = df["MACD_Hist"].iloc[-2] if len(df) > 1 else 0
            if hist > 0 and hist > prev_hist:
                score += 10
                reasons.append("MACD histogram positive and expanding")
            elif hist > 0:
                score += 5
            elif hist < 0 and hist < prev_hist:
                score -= 10
                reasons.append("MACD histogram negative and declining")
            elif hist < 0:
                score -= 5

        # ADX strength
        if "ADX" in df.columns and not np.isnan(last.get("ADX", np.nan)):
            adx = last["ADX"]
            if adx > 30:
                score += 5
            elif adx < 15:
                score -= 5

        return np.clip(score, 0, 100), reasons

    def _score_momentum(self, df, last, regime) -> tuple:
        score = 50.0
        reasons = []

        # RSI
        if "RSI" in df.columns and not np.isnan(last.get("RSI", np.nan)):
            rsi = last["RSI"]
            if regime.label in ("STRONG_UPTREND", "UPTREND"):
                # In uptrends, RSI 40-70 is healthy; >80 is overextended
                if 40 < rsi < 70:
                    score += 15
                    reasons.append(f"RSI at {rsi:.0f} — healthy momentum in uptrend")
                elif rsi >= 80:
                    score -= 10
                    reasons.append(f"RSI at {rsi:.0f} — overbought warning even in uptrend")
                elif rsi < 40:
                    score -= 5
            elif regime.label in ("STRONG_DOWNTREND", "DOWNTREND"):
                if 30 < rsi < 60:
                    score -= 10
                elif rsi < 25:
                    score += 5
                    reasons.append(f"RSI at {rsi:.0f} — deeply oversold, bounce possible")
            else:  # sideways / volatile
                if rsi > 70:
                    score -= 15
                    reasons.append(f"RSI at {rsi:.0f} — overbought in range → mean-reversion sell bias")
                elif rsi < 30:
                    score += 15
                    reasons.append(f"RSI at {rsi:.0f} — oversold in range → mean-reversion buy bias")
                else:
                    score += 0

        # Stochastic
        if "Stoch_K" in df.columns and not np.isnan(last.get("Stoch_K", np.nan)):
            k = last["Stoch_K"]
            d = last.get("Stoch_D", k)
            if k > 80 and k < d:
                score -= 5
            elif k < 20 and k > d:
                score += 5

        # ROC
        if "ROC" in df.columns and not np.isnan(last.get("ROC", np.nan)):
            roc = last["ROC"]
            if roc > 5:
                score += 5
            elif roc < -5:
                score -= 5

        return np.clip(score, 0, 100), reasons

    def _score_candles(self, patterns: List[CandlePattern]) -> tuple:
        if not patterns:
            return 50.0, []
        score = 50.0
        reasons = []
        for p in patterns[-5:]:  # last 5 patterns
            if p.direction == "bullish":
                score += p.contextual_strength * 15
            elif p.direction == "bearish":
                score -= p.contextual_strength * 15
            reasons.append(f"Detected {p.name} ({p.direction}, strength {p.contextual_strength:.2f})")
        return np.clip(score, 0, 100), reasons

    def _score_volume(self, df, last) -> tuple:
        score = 50.0
        reasons = []

        if "Rel_Vol" in df.columns and not np.isnan(last.get("Rel_Vol", np.nan)):
            rv = last["Rel_Vol"]
            if rv > 2.0:
                score += 15
                reasons.append(f"Volume {rv:.1f}× above average — strong participation")
            elif rv > 1.3:
                score += 8
            elif rv < 0.5:
                score -= 10
                reasons.append(f"Volume {rv:.1f}× below average — weak conviction")

        # OBV trend (rising or falling)
        if "OBV" in df.columns and len(df) > 10:
            obv_now = df["OBV"].iloc[-1]
            obv_prev = df["OBV"].iloc[-10]
            close_chg = (df["Close"].iloc[-1] - df["Close"].iloc[-10]) / (df["Close"].iloc[-10] + 1e-10)
            obv_chg = (obv_now - obv_prev)
            if close_chg > 0 and obv_chg > 0:
                score += 5
            elif close_chg > 0 and obv_chg < 0:
                score -= 5
                reasons.append("Price rising but OBV declining — bearish divergence")
            elif close_chg < 0 and obv_chg > 0:
                score += 5
                reasons.append("Price falling but OBV rising — bullish divergence")

        return np.clip(score, 0, 100), reasons

    def _score_volatility(self, df, last) -> tuple:
        score = 50.0
        reasons = []

        if "BB_Pct" in df.columns and not np.isnan(last.get("BB_Pct", np.nan)):
            bb_pct = last["BB_Pct"]
            if bb_pct > 1.0:
                score -= 10
                reasons.append("Price above upper Bollinger Band — extended")
            elif bb_pct < 0.0:
                score += 10
                reasons.append("Price below lower Bollinger Band — potentially oversold")
            elif 0.4 < bb_pct < 0.6:
                score += 0  # neutral

        if "BB_Width" in df.columns and len(df) > 20:
            bw = df["BB_Width"].iloc[-1]
            bw_mean = df["BB_Width"].rolling(20).mean().iloc[-1]
            if bw < bw_mean * 0.7:
                reasons.append("Bollinger Bands squeezing — big move may be imminent")

        return np.clip(score, 0, 100), reasons

    def _score_sr(self, df, last) -> tuple:
        score = 50.0
        reasons = []
        close = last["Close"]

        if "Support" in df.columns and "Resistance" in df.columns:
            support = df["Support"].iloc[-1]
            resistance = df["Resistance"].iloc[-1]
            rng = resistance - support if resistance > support else close * 0.01

            dist_support = (close - support) / rng
            dist_resistance = (resistance - close) / rng

            if dist_support < 0.1:
                score += 15
                reasons.append(f"Price near support at ${support:.2f} — potential bounce zone")
            elif dist_resistance < 0.1:
                score -= 15
                reasons.append(f"Price near resistance at ${resistance:.2f} — headwind zone")
            elif dist_support < 0.25:
                score += 5
            elif dist_resistance < 0.25:
                score -= 5

        return np.clip(score, 0, 100), reasons

    # ================================================================
    #  Weight resolution
    # ================================================================
    def _resolve_weights(
        self, regime_label: str, custom: Optional[Dict[str, float]]
    ) -> Dict[str, float]:
        if custom:
            total = sum(custom.values())
            return {k: v / total for k, v in custom.items()}
        overrides = REGIME_WEIGHT_OVERRIDES.get(regime_label)
        if overrides:
            return overrides
        return DEFAULT_WEIGHTS.as_dict()

    # ================================================================
    #  Signal labelling
    # ================================================================
    def _label(self, score: float) -> str:
        t = self.thresholds
        if score >= t.strong_buy:
            return "Strong Buy"
        elif score >= t.buy:
            return "Buy"
        elif score >= t.neutral_lower:
            return "Neutral"
        elif score >= t.sell:
            return "Sell"
        else:
            return "Strong Sell"

    # ================================================================
    #  Confidence estimation
    # ================================================================
    @staticmethod
    def _confidence(composite: float, sub: SubScores, regime: RegimeResult) -> float:
        """
        Confidence is HIGH when sub-scores agree and the regime is clear.
        Confidence is LOW when sub-scores diverge or regime is ambiguous.
        """
        vals = list(sub.as_dict().values())
        std = np.std(vals)

        # Base: distance from 50 (neutral) — farther = more conviction
        distance = abs(composite - 50)
        base_conf = min(distance * 1.8, 70)

        # Penalty for disagreement among sub-scores
        disagreement_penalty = min(std * 0.5, 30)

        # Bonus for clear regime
        regime_bonus = regime.strength * 15

        confidence = base_conf - disagreement_penalty + regime_bonus
        return np.clip(confidence, 5, 95)
