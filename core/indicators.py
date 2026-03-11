"""
QuantVision — Technical Indicator Engine
==========================================
Computes a professional suite of technical indicators and attaches them
as columns to a DataFrame.  Uses pandas-ta where available, with manual
fallbacks for anything not covered.
"""

from __future__ import annotations

from typing import List, Optional, Tuple

import numpy as np
import pandas as pd

from config import INDICATOR_PARAMS as P


class IndicatorEngine:
    """Compute all technical indicators on an OHLCV DataFrame."""

    def __init__(self, params=None):
        self.p = params or P

    # ================================================================
    #  Public API
    # ================================================================
    def compute_all(self, df: pd.DataFrame) -> pd.DataFrame:
        """Compute every indicator and return the enriched DataFrame."""
        df = df.copy()
        df = self._trend(df)
        df = self._momentum(df)
        df = self._volatility(df)
        df = self._volume(df)
        df = self._structure(df)
        return df

    # ================================================================
    #  Trend Indicators
    # ================================================================
    def _trend(self, df: pd.DataFrame) -> pd.DataFrame:
        # SMAs
        for p in self.p.sma_periods:
            if len(df) >= p:
                df[f"SMA_{p}"] = df["Close"].rolling(p).mean()

        # EMAs
        for p in self.p.ema_periods:
            df[f"EMA_{p}"] = df["Close"].ewm(span=p, adjust=False).mean()

        # MACD
        ema_fast = df["Close"].ewm(span=self.p.macd_fast, adjust=False).mean()
        ema_slow = df["Close"].ewm(span=self.p.macd_slow, adjust=False).mean()
        df["MACD"] = ema_fast - ema_slow
        df["MACD_Signal"] = df["MACD"].ewm(span=self.p.macd_signal, adjust=False).mean()
        df["MACD_Hist"] = df["MACD"] - df["MACD_Signal"]

        # ADX
        df = self._adx(df)

        # VWAP (only meaningful for intraday)
        if hasattr(df.index, "date"):
            df = self._vwap(df)

        return df

    def _adx(self, df: pd.DataFrame) -> pd.DataFrame:
        period = self.p.adx_period
        high, low, close = df["High"], df["Low"], df["Close"]
        plus_dm = high.diff().clip(lower=0)
        minus_dm = (-low.diff()).clip(lower=0)
        # When +DM < -DM, zero it out and vice versa
        plus_dm[plus_dm < minus_dm] = 0
        minus_dm[minus_dm < plus_dm] = 0

        tr = pd.concat([
            high - low,
            (high - close.shift()).abs(),
            (low - close.shift()).abs(),
        ], axis=1).max(axis=1)

        atr = tr.ewm(span=period, adjust=False).mean()
        plus_di = 100 * (plus_dm.ewm(span=period, adjust=False).mean() / atr)
        minus_di = 100 * (minus_dm.ewm(span=period, adjust=False).mean() / atr)
        dx = 100 * ((plus_di - minus_di).abs() / (plus_di + minus_di + 1e-10))
        df["ADX"] = dx.ewm(span=period, adjust=False).mean()
        df["Plus_DI"] = plus_di
        df["Minus_DI"] = minus_di
        return df

    def _vwap(self, df: pd.DataFrame) -> pd.DataFrame:
        """Intraday VWAP — resets each day."""
        try:
            dates = df.index.date
            tp = (df["High"] + df["Low"] + df["Close"]) / 3
            cumtp = (tp * df["Volume"]).groupby(dates).cumsum()
            cumvol = df["Volume"].groupby(dates).cumsum()
            df["VWAP"] = cumtp / (cumvol + 1e-10)
        except Exception:
            pass
        return df

    # ================================================================
    #  Momentum Indicators
    # ================================================================
    def _momentum(self, df: pd.DataFrame) -> pd.DataFrame:
        # RSI
        df["RSI"] = self._rsi(df["Close"], self.p.rsi_period)

        # Stochastic Oscillator
        df = self._stochastic(df)

        # ROC
        df["ROC"] = df["Close"].pct_change(self.p.roc_period) * 100

        return df

    @staticmethod
    def _rsi(series: pd.Series, period: int) -> pd.Series:
        delta = series.diff()
        gain = delta.clip(lower=0)
        loss = -delta.clip(upper=0)
        avg_gain = gain.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
        avg_loss = loss.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
        rs = avg_gain / (avg_loss + 1e-10)
        return 100 - (100 / (1 + rs))

    def _stochastic(self, df: pd.DataFrame) -> pd.DataFrame:
        k_period = self.p.stoch_k
        d_period = self.p.stoch_d
        low_min = df["Low"].rolling(k_period).min()
        high_max = df["High"].rolling(k_period).max()
        df["Stoch_K"] = 100 * (df["Close"] - low_min) / (high_max - low_min + 1e-10)
        df["Stoch_D"] = df["Stoch_K"].rolling(d_period).mean()
        return df

    # ================================================================
    #  Volatility Indicators
    # ================================================================
    def _volatility(self, df: pd.DataFrame) -> pd.DataFrame:
        # ATR
        tr = pd.concat([
            df["High"] - df["Low"],
            (df["High"] - df["Close"].shift()).abs(),
            (df["Low"] - df["Close"].shift()).abs(),
        ], axis=1).max(axis=1)
        df["ATR"] = tr.ewm(span=self.p.atr_period, adjust=False).mean()

        # Bollinger Bands
        sma = df["Close"].rolling(self.p.bb_period).mean()
        std = df["Close"].rolling(self.p.bb_period).std()
        df["BB_Upper"] = sma + self.p.bb_std * std
        df["BB_Middle"] = sma
        df["BB_Lower"] = sma - self.p.bb_std * std
        df["BB_Width"] = (df["BB_Upper"] - df["BB_Lower"]) / (df["BB_Middle"] + 1e-10)
        df["BB_Pct"] = (df["Close"] - df["BB_Lower"]) / (df["BB_Upper"] - df["BB_Lower"] + 1e-10)

        # Keltner Channels
        ema_k = df["Close"].ewm(span=self.p.keltner_period, adjust=False).mean()
        df["Keltner_Upper"] = ema_k + self.p.keltner_atr_mult * df["ATR"]
        df["Keltner_Lower"] = ema_k - self.p.keltner_atr_mult * df["ATR"]

        return df

    # ================================================================
    #  Volume Indicators
    # ================================================================
    def _volume(self, df: pd.DataFrame) -> pd.DataFrame:
        # OBV
        direction = np.sign(df["Close"].diff())
        df["OBV"] = (direction * df["Volume"]).cumsum()

        # Volume MA
        df["Vol_MA"] = df["Volume"].rolling(self.p.volume_ma).mean()

        # Relative Volume
        df["Rel_Vol"] = df["Volume"] / (df["Vol_MA"] + 1e-10)

        return df

    # ================================================================
    #  Structure — Support / Resistance / Pivots
    # ================================================================
    def _structure(self, df: pd.DataFrame) -> pd.DataFrame:
        window = self.p.pivot_window
        df["Pivot_High"] = np.nan
        df["Pivot_Low"] = np.nan

        if len(df) < 2 * window + 1:
            df["Support"] = df["Low"].min()
            df["Resistance"] = df["High"].max()
            return df

        highs = df["High"].values
        lows = df["Low"].values

        for i in range(window, len(df) - window):
            if highs[i] == max(highs[i - window: i + window + 1]):
                df.iloc[i, df.columns.get_loc("Pivot_High")] = highs[i]
            if lows[i] == min(lows[i - window: i + window + 1]):
                df.iloc[i, df.columns.get_loc("Pivot_Low")] = lows[i]

        # Support & resistance as the most recent pivot levels
        pivot_highs = df["Pivot_High"].dropna()
        pivot_lows = df["Pivot_Low"].dropna()

        current = df["Close"].iloc[-1]

        # Resistance: nearest pivot high above current price
        above = pivot_highs[pivot_highs > current]
        df["Resistance"] = above.iloc[-1] if len(above) > 0 else df["High"].max()

        # Support: nearest pivot low below current price
        below = pivot_lows[pivot_lows < current]
        df["Support"] = below.iloc[-1] if len(below) > 0 else df["Low"].min()

        return df

    # ================================================================
    #  Fibonacci Retracement (utility)
    # ================================================================
    @staticmethod
    def fibonacci_levels(high: float, low: float) -> dict:
        diff = high - low
        return {
            "0.0%": high,
            "23.6%": high - 0.236 * diff,
            "38.2%": high - 0.382 * diff,
            "50.0%": high - 0.500 * diff,
            "61.8%": high - 0.618 * diff,
            "78.6%": high - 0.786 * diff,
            "100.0%": low,
        }
