"""
QuantVision — Data Provider
============================
Fetches OHLCV market data via yfinance with caching, validation, and
data-cleaning. Designed with an abstract interface so the provider can
be swapped to Alpha Vantage, Polygon, etc. in the future.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Dict, Optional, Tuple

import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf

from config import INTERVAL_MAX_PERIOD

logger = logging.getLogger(__name__)


# ── Abstract Base ───────────────────────────────────────────────────
class BaseDataProvider(ABC):
    """Interface any data provider must implement."""

    @abstractmethod
    def fetch_ohlcv(
        self, ticker: str, period: str, interval: str
    ) -> pd.DataFrame:
        ...

    @abstractmethod
    def get_ticker_info(self, ticker: str) -> Dict:
        ...

    @abstractmethod
    def validate_ticker(self, ticker: str) -> Tuple[bool, str]:
        ...


# ── yfinance Implementation ────────────────────────────────────────
class YFinanceProvider(BaseDataProvider):
    """Production data provider backed by yfinance."""

    # ----------------------------------------------------------------
    #  Ticker validation
    # ----------------------------------------------------------------
    def validate_ticker(self, ticker: str) -> Tuple[bool, str]:
        """Return (is_valid, message)."""
        try:
            t = yf.Ticker(ticker)
            info = t.info
            if not info or info.get("regularMarketPrice") is None:
                # fallback: try fast_info
                fast = t.fast_info
                if hasattr(fast, "last_price") and fast.last_price is not None:
                    return True, f"✅ {ticker.upper()} validated"
                return False, f"❌ Ticker '{ticker.upper()}' not found or delisted."
            return True, f"✅ {ticker.upper()} validated"
        except Exception as e:
            return False, f"❌ Error validating '{ticker.upper()}': {e}"

    # ----------------------------------------------------------------
    #  Ticker metadata
    # ----------------------------------------------------------------
    def get_ticker_info(self, ticker: str) -> Dict:
        """Return dict of useful metadata (price, name, sector …)."""
        try:
            t = yf.Ticker(ticker)
            info = t.info or {}
            fast = t.fast_info
            return {
                "name": info.get("shortName", ticker.upper()),
                "sector": info.get("sector", "N/A"),
                "industry": info.get("industry", "N/A"),
                "market_cap": info.get("marketCap"),
                "pe_ratio": info.get("trailingPE"),
                "eps": info.get("trailingEps"),
                "dividend_yield": info.get("dividendYield"),
                "52w_high": info.get("fiftyTwoWeekHigh"),
                "52w_low": info.get("fiftyTwoWeekLow"),
                "avg_volume": info.get("averageVolume"),
                "current_price": getattr(fast, "last_price", None),
                "previous_close": info.get("previousClose"),
                "currency": info.get("currency", "USD"),
                "exchange": info.get("exchange", ""),
                "earnings_date": info.get("earningsTimestamp"),
            }
        except Exception:
            return {"name": ticker.upper()}

    # ----------------------------------------------------------------
    #  OHLCV fetch (cached by Streamlit)
    # ----------------------------------------------------------------
    def fetch_ohlcv(
        self, ticker: str, period: str, interval: str
    ) -> pd.DataFrame:
        """Download OHLCV and return a cleaned DataFrame."""
        return _fetch_cached(ticker, period, interval)


@st.cache_data(ttl=300, show_spinner=False)
def _fetch_cached(ticker: str, period: str, interval: str) -> pd.DataFrame:
    """Cached wrapper so repeated calls don't re-download."""
    t = yf.Ticker(ticker)
    df = t.history(period=period, interval=interval, auto_adjust=True)
    if df.empty:
        return df
    return _clean_ohlcv(df)


def _clean_ohlcv(df: pd.DataFrame) -> pd.DataFrame:
    """Clean raw OHLCV data."""
    # Standardise column names
    df.columns = [c.capitalize() for c in df.columns]
    required = {"Open", "High", "Low", "Close", "Volume"}
    if not required.issubset(set(df.columns)):
        missing = required - set(df.columns)
        raise ValueError(f"Missing columns: {missing}")

    # Drop exact duplicate timestamps
    df = df[~df.index.duplicated(keep="first")]

    # Sort chronologically
    df = df.sort_index()

    # Forward-fill small gaps (max 3 rows, e.g. short trading halts)
    df[["Open", "High", "Low", "Close"]] = (
        df[["Open", "High", "Low", "Close"]].ffill(limit=3)
    )

    # Drop any remaining rows with NaN OHLC
    df = df.dropna(subset=["Open", "High", "Low", "Close"])

    # Volume: fill NaN with 0
    df["Volume"] = df["Volume"].fillna(0).astype(float)

    # Outlier clamp — remove rows where close deviates > 50% from
    # rolling median (likely bad data)
    if len(df) > 20:
        rolling_med = df["Close"].rolling(20, min_periods=5).median()
        pct_dev = ((df["Close"] - rolling_med) / rolling_med).abs()
        df = df[pct_dev < 0.5]

    return df


# ── Convenience singleton ──────────────────────────────────────────
_provider: Optional[BaseDataProvider] = None


def get_provider() -> BaseDataProvider:
    global _provider
    if _provider is None:
        _provider = YFinanceProvider()
    return _provider
