"""
QuantVision — Multi-Timeframe Analysis
========================================
Fetches a higher timeframe's data and indicators, then returns an
alignment score that the signal engine incorporates.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd

from config import HIGHER_TF_MAP
from core.data_provider import get_provider
from core.indicators import IndicatorEngine
from core.regime import RegimeDetector


@dataclass
class MTFResult:
    higher_interval: str
    trend_direction: str    # "up" | "down" | "flat"
    alignment_score: float  # -1 to +1
    description: str


class MultiTimeframeAnalyzer:
    """Compare selected timeframe against the next-higher timeframe."""

    def __init__(self):
        self.indicator_engine = IndicatorEngine()
        self.regime_detector = RegimeDetector()

    def analyze(
        self,
        ticker: str,
        primary_interval: str,
        primary_regime_direction: str,
    ) -> Optional[MTFResult]:
        """Fetch higher-TF data and compare trend direction."""
        htf = HIGHER_TF_MAP.get(primary_interval)
        if htf is None:
            return None

        provider = get_provider()

        # Decide how much data to pull for the higher TF
        htf_period = self._htf_period(htf)
        try:
            df = provider.fetch_ohlcv(ticker, htf_period, htf)
        except Exception:
            return None

        if df.empty or len(df) < 20:
            return None

        df = self.indicator_engine.compute_all(df)
        regime = self.regime_detector.detect(df)

        # Alignment: do they agree?
        if regime.trend_direction == primary_regime_direction:
            score = 1.0
            desc = (f"Higher timeframe ({htf}) confirms "
                    f"{primary_regime_direction} bias — aligned")
        elif regime.trend_direction == "flat" or primary_regime_direction == "flat":
            score = 0.0
            desc = (f"Higher timeframe ({htf}) is {regime.trend_direction} — "
                    f"neutral alignment")
        else:
            score = -1.0
            desc = (f"Higher timeframe ({htf}) is {regime.trend_direction} "
                    f"while primary is {primary_regime_direction} — CONFLICTING")

        return MTFResult(
            higher_interval=htf,
            trend_direction=regime.trend_direction,
            alignment_score=score,
            description=desc,
        )

    @staticmethod
    def _htf_period(interval: str) -> str:
        mapping = {
            "5m": "5d",
            "1h": "3mo",
            "1d": "2y",
            "1wk": "5y",
            "1mo": "max",
        }
        return mapping.get(interval, "1y")
