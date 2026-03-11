"""
QuantVision — Backtesting Engine
==================================
Walk-forward simulation of the signal engine on historical data.
No look-ahead bias: signals are generated bar-by-bar using only
past data available at each point.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

import numpy as np
import pandas as pd

from core.indicators import IndicatorEngine
from core.candlestick import CandlestickAnalyzer
from core.regime import RegimeDetector
from core.signal_engine import SignalEngine


@dataclass
class Trade:
    entry_idx: int
    entry_price: float
    exit_idx: int
    exit_price: float
    direction: str        # "long" or "short"
    return_pct: float
    bars_held: int

    @property
    def is_win(self) -> bool:
        return self.return_pct > 0


@dataclass
class BacktestResult:
    total_return_pct: float
    buy_hold_return_pct: float
    win_rate: float
    avg_gain_pct: float
    avg_loss_pct: float
    max_drawdown_pct: float
    sharpe_ratio: float
    profit_factor: float
    num_trades: int
    trades: List[Trade]
    equity_curve: pd.Series
    buy_hold_curve: pd.Series


class Backtester:
    """Walk-forward backtest using the signal engine."""

    def __init__(
        self,
        mode: str = "balanced",
        min_bars: int = 60,
        hold_bars: int = 5,
    ):
        self.signal_engine = SignalEngine(mode=mode)
        self.indicator_engine = IndicatorEngine()
        self.candle_analyzer = CandlestickAnalyzer()
        self.regime_detector = RegimeDetector()
        self.min_bars = min_bars
        self.hold_bars = hold_bars

    def run(self, df: pd.DataFrame) -> Optional[BacktestResult]:
        """Run walk-forward backtest. Returns None if insufficient data."""
        if len(df) < self.min_bars + self.hold_bars + 10:
            return None

        # Pre-compute indicators once
        df_ind = self.indicator_engine.compute_all(df.copy())

        trades: List[Trade] = []
        equity = [1.0]
        position = None  # (entry_idx, entry_price, direction)

        for i in range(self.min_bars, len(df_ind) - 1):
            # Use only data up to bar i (no look-ahead)
            window = df_ind.iloc[:i + 1]

            # Check if we need to exit current position
            if position is not None:
                entry_idx, entry_price, direction = position
                bars_held = i - entry_idx

                # Exit conditions: hold_bars reached or opposite signal
                should_exit = bars_held >= self.hold_bars

                if not should_exit:
                    # Check for opposite signal
                    regime = self.regime_detector.detect(window)
                    patterns = self.candle_analyzer.analyze(window)
                    sig = self.signal_engine.compute(window, regime, patterns)
                    if direction == "long" and sig.signal in ("Sell", "Strong Sell"):
                        should_exit = True
                    elif direction == "short" and sig.signal in ("Buy", "Strong Buy"):
                        should_exit = True

                if should_exit:
                    exit_price = df_ind["Close"].iloc[i]
                    if direction == "long":
                        ret = (exit_price - entry_price) / entry_price
                    else:
                        ret = (entry_price - exit_price) / entry_price

                    trades.append(Trade(
                        entry_idx=entry_idx,
                        entry_price=entry_price,
                        exit_idx=i,
                        exit_price=exit_price,
                        direction=direction,
                        return_pct=round(ret * 100, 2),
                        bars_held=bars_held,
                    ))
                    equity.append(equity[-1] * (1 + ret))
                    position = None
                    continue
                else:
                    equity.append(equity[-1])
                    continue

            # No position — generate signal
            regime = self.regime_detector.detect(window)
            patterns = self.candle_analyzer.analyze(window)
            sig = self.signal_engine.compute(window, regime, patterns)

            if sig.signal in ("Buy", "Strong Buy") and sig.confidence >= 30:
                position = (i, df_ind["Close"].iloc[i], "long")
            elif sig.signal in ("Sell", "Strong Sell") and sig.confidence >= 30:
                position = (i, df_ind["Close"].iloc[i], "short")

            equity.append(equity[-1])

        # Close any open position at the end
        if position is not None:
            entry_idx, entry_price, direction = position
            exit_price = df_ind["Close"].iloc[-1]
            if direction == "long":
                ret = (exit_price - entry_price) / entry_price
            else:
                ret = (entry_price - exit_price) / entry_price
            trades.append(Trade(
                entry_idx=entry_idx, entry_price=entry_price,
                exit_idx=len(df_ind) - 1, exit_price=exit_price,
                direction=direction, return_pct=round(ret * 100, 2),
                bars_held=len(df_ind) - 1 - entry_idx,
            ))
            equity.append(equity[-1] * (1 + ret))

        # Build equity series
        eq_series = pd.Series(equity, name="Strategy")

        # Buy-and-hold
        bh_start = df_ind["Close"].iloc[self.min_bars]
        bh_curve = df_ind["Close"].iloc[self.min_bars:].values / bh_start
        bh_series = pd.Series(
            np.pad(bh_curve, (0, max(0, len(eq_series) - len(bh_curve))),
                   mode='edge'),
            name="Buy & Hold",
        )

        return self._compile_stats(trades, eq_series, bh_series)

    # ────────────────────────────────────────────────────────────────
    def _compile_stats(
        self, trades: List[Trade], equity: pd.Series, bh: pd.Series
    ) -> BacktestResult:
        num = len(trades)
        if num == 0:
            return BacktestResult(
                total_return_pct=0, buy_hold_return_pct=round((bh.iloc[-1] - 1) * 100, 2),
                win_rate=0, avg_gain_pct=0, avg_loss_pct=0,
                max_drawdown_pct=0, sharpe_ratio=0, profit_factor=0,
                num_trades=0, trades=[], equity_curve=equity, buy_hold_curve=bh,
            )

        wins = [t for t in trades if t.is_win]
        losses = [t for t in trades if not t.is_win]

        total_ret = round((equity.iloc[-1] - 1) * 100, 2)
        bh_ret = round((bh.iloc[-1] - 1) * 100, 2)
        win_rate = round(len(wins) / num * 100, 1)
        avg_gain = round(np.mean([t.return_pct for t in wins]), 2) if wins else 0
        avg_loss = round(np.mean([t.return_pct for t in losses]), 2) if losses else 0

        # Max drawdown
        peak = equity.expanding().max()
        dd = (equity - peak) / peak
        max_dd = round(dd.min() * 100, 2)

        # Sharpe (annualised, assuming 252 days)
        returns = equity.pct_change().dropna()
        sharpe = 0.0
        if len(returns) > 1 and returns.std() > 0:
            sharpe = round((returns.mean() / returns.std()) * np.sqrt(252), 2)

        # Profit factor
        gross_profit = sum(t.return_pct for t in wins) if wins else 0
        gross_loss = abs(sum(t.return_pct for t in losses)) if losses else 1
        pf = round(gross_profit / (gross_loss + 1e-10), 2)

        return BacktestResult(
            total_return_pct=total_ret,
            buy_hold_return_pct=bh_ret,
            win_rate=win_rate,
            avg_gain_pct=avg_gain,
            avg_loss_pct=avg_loss,
            max_drawdown_pct=max_dd,
            sharpe_ratio=sharpe,
            profit_factor=pf,
            num_trades=num,
            trades=trades,
            equity_curve=equity,
            buy_hold_curve=bh,
        )
