"""
QuantVision — Central Configuration
====================================
All indicator parameters, signal weights, period/interval maps,
color themes, and regime thresholds live here so every module
reads from one source of truth.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Tuple

# ── Period / Interval Maps ──────────────────────────────────────────
PERIOD_OPTIONS: Dict[str, str] = {
    "1 Day": "1d",
    "5 Days": "5d",
    "1 Month": "1mo",
    "3 Months": "3mo",
    "6 Months": "6mo",
    "1 Year": "1y",
    "2 Years": "2y",
    "5 Years": "5y",
}

INTERVAL_OPTIONS: Dict[str, str] = {
    "1 Minute": "1m",
    "5 Minutes": "5m",
    "15 Minutes": "15m",
    "1 Hour": "1h",
    "1 Day": "1d",
    "1 Week": "1wk",
}

# Maps an interval to its higher-timeframe counterpart for multi-TF analysis
HIGHER_TF_MAP: Dict[str, str] = {
    "1m": "5m",
    "5m": "1h",
    "15m": "1h",
    "1h": "1d",
    "1d": "1wk",
    "1wk": "1mo",
}

# Maximum valid period for a given interval (yfinance constraints)
INTERVAL_MAX_PERIOD: Dict[str, str] = {
    "1m": "7d",
    "5m": "60d",
    "15m": "60d",
    "1h": "730d",
    "1d": "max",
    "1wk": "max",
}


# ── Indicator Parameters ────────────────────────────────────────────
@dataclass
class IndicatorParams:
    sma_periods: List[int] = field(default_factory=lambda: [20, 50, 200])
    ema_periods: List[int] = field(default_factory=lambda: [9, 21])
    macd_fast: int = 12
    macd_slow: int = 26
    macd_signal: int = 9
    rsi_period: int = 14
    stoch_k: int = 14
    stoch_d: int = 3
    stoch_smooth: int = 3
    roc_period: int = 12
    atr_period: int = 14
    bb_period: int = 20
    bb_std: float = 2.0
    adx_period: int = 14
    obv_ma: int = 20
    volume_ma: int = 20
    pivot_window: int = 5
    keltner_period: int = 20
    keltner_atr_mult: float = 1.5


INDICATOR_PARAMS = IndicatorParams()


# ── Signal Engine Weights (Balanced Mode) ───────────────────────────
@dataclass
class SignalWeights:
    trend: float = 0.25
    momentum: float = 0.20
    candlestick: float = 0.15
    volume: float = 0.10
    volatility: float = 0.10
    support_resistance: float = 0.10
    multi_timeframe: float = 0.10

    def as_dict(self) -> Dict[str, float]:
        return {
            "trend": self.trend,
            "momentum": self.momentum,
            "candlestick": self.candlestick,
            "volume": self.volume,
            "volatility": self.volatility,
            "support_resistance": self.support_resistance,
            "multi_timeframe": self.multi_timeframe,
        }


DEFAULT_WEIGHTS = SignalWeights()

# Regime-adaptive weight overrides
REGIME_WEIGHT_OVERRIDES: Dict[str, Dict[str, float]] = {
    "STRONG_UPTREND": {"trend": 0.30, "momentum": 0.20, "candlestick": 0.10,
                       "volume": 0.10, "volatility": 0.05, "support_resistance": 0.10,
                       "multi_timeframe": 0.15},
    "STRONG_DOWNTREND": {"trend": 0.30, "momentum": 0.20, "candlestick": 0.10,
                         "volume": 0.10, "volatility": 0.05, "support_resistance": 0.10,
                         "multi_timeframe": 0.15},
    "SIDEWAYS": {"trend": 0.10, "momentum": 0.25, "candlestick": 0.20,
                 "volume": 0.10, "volatility": 0.10, "support_resistance": 0.15,
                 "multi_timeframe": 0.10},
    "HIGH_VOLATILITY": {"trend": 0.15, "momentum": 0.15, "candlestick": 0.10,
                        "volume": 0.15, "volatility": 0.20, "support_resistance": 0.10,
                        "multi_timeframe": 0.15},
}


# ── Signal Thresholds ───────────────────────────────────────────────
@dataclass
class SignalThresholds:
    strong_buy: float = 75.0
    buy: float = 60.0
    neutral_upper: float = 55.0
    neutral_lower: float = 45.0
    sell: float = 40.0
    strong_sell: float = 25.0


BALANCED_THRESHOLDS = SignalThresholds()
CONSERVATIVE_THRESHOLDS = SignalThresholds(
    strong_buy=82, buy=68, neutral_upper=58, neutral_lower=42, sell=35, strong_sell=20
)
AGGRESSIVE_THRESHOLDS = SignalThresholds(
    strong_buy=68, buy=55, neutral_upper=52, neutral_lower=48, sell=45, strong_sell=30
)


# ── Regime Thresholds ───────────────────────────────────────────────
@dataclass
class RegimeThresholds:
    adx_strong: float = 25.0
    adx_weak: float = 15.0
    atr_pct_high: float = 80.0   # percentile
    sma_slope_threshold: float = 0.001


REGIME_PARAMS = RegimeThresholds()


# ── Color Theme ─────────────────────────────────────────────────────
class Colors:
    BG_PRIMARY = "#0e1117"
    BG_SECONDARY = "#1a1e2e"
    BG_CARD = "#1e2235"
    ACCENT_BLUE = "#4fc3f7"
    ACCENT_PURPLE = "#b388ff"
    ACCENT_GREEN = "#00e676"
    ACCENT_RED = "#ff5252"
    ACCENT_AMBER = "#ffd740"
    TEXT_PRIMARY = "#e0e0e0"
    TEXT_SECONDARY = "#9e9e9e"
    BULLISH = "#00e676"
    BEARISH = "#ff5252"
    NEUTRAL = "#ffd740"
    CANDLE_UP = "#26a69a"
    CANDLE_DOWN = "#ef5350"
    VOLUME_UP = "rgba(38,166,154,0.4)"
    VOLUME_DOWN = "rgba(239,83,80,0.4)"
    MA_COLORS = {20: "#ffd740", 50: "#4fc3f7", 200: "#b388ff", 9: "#ff8a65", 21: "#80cbc4"}
    GRID = "rgba(255,255,255,0.05)"


# ── Screener Presets ────────────────────────────────────────────────
SP500_TOP30 = [
    "AAPL", "MSFT", "AMZN", "NVDA", "GOOGL", "META", "BRK-B", "LLY",
    "AVGO", "JPM", "TSLA", "UNH", "V", "XOM", "MA", "PG", "HD",
    "COST", "JNJ", "MRK", "ABBV", "CRM", "AMD", "BAC", "NFLX",
    "ADBE", "KO", "PEP", "TMO", "WMT",
]

SECTOR_ETFS = ["XLK", "XLF", "XLV", "XLE", "XLI", "XLY", "XLP", "XLU", "XLB", "XLRE", "XLC"]


# ── Disclaimer ──────────────────────────────────────────────────────
DISCLAIMER = (
    "⚠️ **Disclaimer**: QuantVision is an educational and analytical tool. "
    "It does **not** constitute financial advice. All signals, scores, and "
    "recommendations are generated by mathematical models and should be "
    "treated as one input among many in your investment process. Past "
    "performance does not guarantee future results. Always do your own "
    "research and consult a licensed financial advisor before making "
    "investment decisions."
)
