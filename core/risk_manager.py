"""
QuantVision — Risk Manager
============================
For every trade idea, compute entry zone, stop-loss, take-profit
targets, risk-reward ratio, position size, and invalidation triggers.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd


@dataclass
class RiskPlan:
    entry_price: float
    entry_zone_low: float
    entry_zone_high: float
    stop_loss_atr: float
    stop_loss_swing: float
    stop_loss_recommended: float
    take_profit_1: float
    take_profit_2: float
    risk_reward_ratio: float
    position_size_shares: Optional[int]
    position_size_dollars: Optional[float]
    risk_per_share: float
    total_risk_dollars: Optional[float]
    invalidation: str
    method: str  # "ATR" or "Swing"


class RiskManager:
    """Generate risk-aware trade plans."""

    def __init__(
        self,
        account_size: float = 100_000,
        risk_pct: float = 1.0,
        atr_stop_mult: float = 2.0,
        rr_target_1: float = 2.0,
        rr_target_2: float = 3.0,
    ):
        self.account_size = account_size
        self.risk_pct = risk_pct / 100.0
        self.atr_stop_mult = atr_stop_mult
        self.rr_1 = rr_target_1
        self.rr_2 = rr_target_2

    def plan(
        self,
        df: pd.DataFrame,
        signal_direction: str,
    ) -> RiskPlan:
        """Build a risk plan from the latest data + signal."""
        last = df.iloc[-1]
        close = last["Close"]
        atr = last.get("ATR", close * 0.02)  # fallback 2% of price

        is_buy = signal_direction in ("Strong Buy", "Buy")

        # ── Entry Zone ──
        entry_zone_half = atr * 0.3
        entry = close
        entry_low = close - entry_zone_half if is_buy else close
        entry_high = close if not is_buy else close + entry_zone_half

        # ── Stop Loss — ATR method ──
        if is_buy:
            stop_atr = close - self.atr_stop_mult * atr
        else:
            stop_atr = close + self.atr_stop_mult * atr

        # ── Stop Loss — Swing method ──
        stop_swing = self._swing_stop(df, is_buy)

        # ── Choose recommended stop ──
        if is_buy:
            stop_rec = min(stop_atr, stop_swing)  # tighter of the two
        else:
            stop_rec = max(stop_atr, stop_swing)

        risk_per_share = abs(entry - stop_rec)

        # ── Take Profit ──
        if is_buy:
            tp1 = entry + risk_per_share * self.rr_1
            tp2 = entry + risk_per_share * self.rr_2
        else:
            tp1 = entry - risk_per_share * self.rr_1
            tp2 = entry - risk_per_share * self.rr_2

        # ── Risk-Reward ──
        rr = (abs(tp1 - entry)) / (risk_per_share + 1e-10)

        # ── Position Sizing ──
        max_risk = self.account_size * self.risk_pct
        if risk_per_share > 0:
            shares = int(max_risk / risk_per_share)
            dollar_size = shares * entry
            total_risk = shares * risk_per_share
        else:
            shares = 0
            dollar_size = 0
            total_risk = 0

        # ── Invalidation ──
        if is_buy:
            invalidation = (
                f"Invalidated if price closes below ${stop_rec:.2f} "
                f"(stop-loss level), or if volume dries up on attempted "
                f"bounce, or if a lower low forms below ${stop_swing:.2f}."
            )
        else:
            invalidation = (
                f"Invalidated if price closes above ${stop_rec:.2f} "
                f"(stop-loss level), or if a higher high forms above "
                f"${stop_swing:.2f} on expanding volume."
            )

        return RiskPlan(
            entry_price=round(entry, 2),
            entry_zone_low=round(entry_low, 2),
            entry_zone_high=round(entry_high, 2),
            stop_loss_atr=round(stop_atr, 2),
            stop_loss_swing=round(stop_swing, 2),
            stop_loss_recommended=round(stop_rec, 2),
            take_profit_1=round(tp1, 2),
            take_profit_2=round(tp2, 2),
            risk_reward_ratio=round(rr, 2),
            position_size_shares=shares,
            position_size_dollars=round(dollar_size, 2),
            risk_per_share=round(risk_per_share, 2),
            total_risk_dollars=round(total_risk, 2),
            invalidation=invalidation,
            method="ATR + Swing hybrid",
        )

    # ────────────────────────────────────────────────────────────────
    #  Swing stop — use recent pivot low (buy) or pivot high (sell)
    # ────────────────────────────────────────────────────────────────
    @staticmethod
    def _swing_stop(df: pd.DataFrame, is_buy: bool) -> float:
        close = df["Close"].iloc[-1]
        lookback = min(20, len(df) - 1)
        recent = df.iloc[-lookback:]

        if is_buy:
            if "Pivot_Low" in df.columns:
                pivots = recent["Pivot_Low"].dropna()
                if len(pivots) > 0:
                    return pivots.iloc[-1]
            return recent["Low"].min()
        else:
            if "Pivot_High" in df.columns:
                pivots = recent["Pivot_High"].dropna()
                if len(pivots) > 0:
                    return pivots.iloc[-1]
            return recent["High"].max()
