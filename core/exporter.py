"""
QuantVision — Export Utilities
================================
Generate CSV and text-format analysis reports for download.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

import pandas as pd

from core.signal_engine import SignalResult
from core.regime import RegimeResult
from core.risk_manager import RiskPlan


def export_csv(df: pd.DataFrame, ticker: str) -> str:
    """Return CSV string of price + indicator data."""
    export_cols = ["Open", "High", "Low", "Close", "Volume"]
    # Add indicator columns if present
    for col in df.columns:
        if col not in export_cols and col not in ("Dividends", "Stock Splits"):
            export_cols.append(col)
    available = [c for c in export_cols if c in df.columns]
    return df[available].to_csv()


def export_report(
    ticker: str,
    signal: SignalResult,
    regime: RegimeResult,
    risk: RiskPlan,
    info: dict,
    ml_result=None,
) -> str:
    """Generate a plain-text analysis report."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    name = info.get("name", ticker.upper())

    lines = [
        f"{'='*60}",
        f"  QUANTVISION ANALYSIS REPORT",
        f"  {name} ({ticker.upper()})",
        f"  Generated: {now}",
        f"{'='*60}",
        "",
        "SIGNAL SUMMARY",
        f"  Signal:          {signal.signal}",
        f"  Composite Score: {signal.composite_score:.0f}/100",
        f"  Confidence:      {signal.confidence:.0f}%",
        f"  Market Regime:   {regime.label.replace('_', ' ').title()}",
        "",
        "SUB-SCORE BREAKDOWN",
    ]

    for k, v in signal.sub_scores.as_dict().items():
        w = signal.weights_used.get(k, 0)
        lines.append(f"  {k.replace('_', ' ').title():25s} {v:5.0f}/100  (weight {w:.0%})")

    lines += [
        "",
        "TRADE PLAN",
        f"  Entry Price:      ${risk.entry_price:.2f}",
        f"  Entry Zone:       ${risk.entry_zone_low:.2f} — ${risk.entry_zone_high:.2f}",
        f"  Stop Loss:        ${risk.stop_loss_recommended:.2f}",
        f"  Take Profit 1:    ${risk.take_profit_1:.2f}",
        f"  Take Profit 2:    ${risk.take_profit_2:.2f}",
        f"  Risk per Share:   ${risk.risk_per_share:.2f}",
        f"  Risk:Reward:      {risk.risk_reward_ratio:.1f}:1",
        f"  Position Size:    {risk.position_size_shares:,} shares",
        f"  Total Risk:       ${risk.total_risk_dollars:,.2f}",
        "",
        "INVALIDATION",
        f"  {risk.invalidation}",
    ]

    if ml_result:
        lines += [
            "",
            "ML PROBABILITY",
            f"  P(Up):           {ml_result.probability_up:.1%}",
            f"  P(Down):         {ml_result.probability_down:.1%}",
            f"  Model Accuracy:  {ml_result.model_accuracy:.1%}",
            f"  Model AUC:       {ml_result.model_auc:.3f}",
            f"  Rule Agreement:  {'Yes' if ml_result.agreement_with_rules else 'No'}",
        ]

    if signal.reasons:
        lines += ["", "KEY REASONS"]
        for r in signal.reasons[:8]:
            lines.append(f"  • {r}")

    lines += [
        "",
        f"{'='*60}",
        "  DISCLAIMER: This is NOT financial advice. QuantVision is an",
        "  educational tool. Always do your own research.",
        f"{'='*60}",
    ]

    return "\n".join(lines)
