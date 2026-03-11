"""
QuantVision — Plotly Chart Builders
=====================================
Investor-grade, dark-themed interactive charts for candlesticks,
volume, RSI, MACD, equity curves, and annotated overlays.
"""

from __future__ import annotations

from typing import Dict, List, Optional

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from config import Colors as C
from core.candlestick import CandlePattern
from core.risk_manager import RiskPlan


# ── Shared layout defaults ──────────────────────────────────────────
_LAYOUT_DEFAULTS = dict(
    template="plotly_dark",
    paper_bgcolor=C.BG_PRIMARY,
    plot_bgcolor=C.BG_SECONDARY,
    font=dict(family="Inter, sans-serif", color=C.TEXT_PRIMARY, size=12),
    margin=dict(l=60, r=20, t=40, b=40),
    xaxis=dict(gridcolor=C.GRID, showgrid=True, rangeslider=dict(visible=False)),
    yaxis=dict(gridcolor=C.GRID, showgrid=True),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, bgcolor="rgba(0,0,0,0)"),
    hovermode="x unified",
)


def _apply_layout(fig: go.Figure, title: str = "", height: int = 500):
    fig.update_layout(**_LAYOUT_DEFAULTS, title=title, height=height)
    return fig


# ════════════════════════════════════════════════════════════════════
#  Main OHLCV + Overlay Chart
# ════════════════════════════════════════════════════════════════════
def build_main_chart(
    df: pd.DataFrame,
    patterns: Optional[List[CandlePattern]] = None,
    risk: Optional[RiskPlan] = None,
    show_ma: bool = True,
    show_bb: bool = True,
    show_sr: bool = True,
    title: str = "",
    height: int = 560,
) -> go.Figure:
    """Build the primary candlestick chart with overlays."""
    fig = go.Figure()

    # Candlesticks
    fig.add_trace(go.Candlestick(
        x=df.index, open=df["Open"], high=df["High"],
        low=df["Low"], close=df["Close"],
        increasing_line_color=C.CANDLE_UP,
        decreasing_line_color=C.CANDLE_DOWN,
        increasing_fillcolor=C.CANDLE_UP,
        decreasing_fillcolor=C.CANDLE_DOWN,
        name="Price", whiskerwidth=0.4,
    ))

    # Moving averages
    if show_ma:
        for col in ["SMA_20", "SMA_50", "SMA_200", "EMA_9", "EMA_21"]:
            if col in df.columns:
                period = int(col.split("_")[1])
                color = C.MA_COLORS.get(period, "#ffffff")
                fig.add_trace(go.Scatter(
                    x=df.index, y=df[col], mode="lines",
                    line=dict(color=color, width=1.2),
                    name=col.replace("_", " "),
                ))

    # Bollinger Bands
    if show_bb and "BB_Upper" in df.columns:
        fig.add_trace(go.Scatter(
            x=df.index, y=df["BB_Upper"], mode="lines",
            line=dict(color="rgba(179,136,255,0.3)", width=1, dash="dot"),
            name="BB Upper", showlegend=False,
        ))
        fig.add_trace(go.Scatter(
            x=df.index, y=df["BB_Lower"], mode="lines",
            line=dict(color="rgba(179,136,255,0.3)", width=1, dash="dot"),
            name="BB Lower", showlegend=False,
            fill="tonexty", fillcolor="rgba(179,136,255,0.04)",
        ))

    # Support / Resistance lines
    if show_sr:
        if "Support" in df.columns:
            sup = df["Support"].iloc[-1]
            fig.add_hline(y=sup, line_dash="dash", line_color=C.BULLISH,
                          annotation_text=f"Support ${sup:.2f}",
                          annotation_font_color=C.BULLISH,
                          line_width=1, opacity=0.7)
        if "Resistance" in df.columns:
            res = df["Resistance"].iloc[-1]
            fig.add_hline(y=res, line_dash="dash", line_color=C.BEARISH,
                          annotation_text=f"Resistance ${res:.2f}",
                          annotation_font_color=C.BEARISH,
                          line_width=1, opacity=0.7)

    # Risk plan overlays
    if risk:
        fig.add_hline(y=risk.entry_price, line_dash="solid",
                      line_color=C.ACCENT_BLUE, line_width=1.5, opacity=0.8,
                      annotation_text=f"Entry ${risk.entry_price:.2f}",
                      annotation_font_color=C.ACCENT_BLUE)
        fig.add_hline(y=risk.stop_loss_recommended, line_dash="dot",
                      line_color=C.BEARISH, line_width=1.5, opacity=0.8,
                      annotation_text=f"Stop ${risk.stop_loss_recommended:.2f}",
                      annotation_font_color=C.BEARISH)
        fig.add_hline(y=risk.take_profit_1, line_dash="dot",
                      line_color=C.BULLISH, line_width=1.5, opacity=0.8,
                      annotation_text=f"TP1 ${risk.take_profit_1:.2f}",
                      annotation_font_color=C.BULLISH)
        fig.add_hline(y=risk.take_profit_2, line_dash="dot",
                      line_color="#69f0ae", line_width=1, opacity=0.5,
                      annotation_text=f"TP2 ${risk.take_profit_2:.2f}",
                      annotation_font_color="#69f0ae")

    # Candlestick pattern annotations
    if patterns:
        for p in patterns[-8:]:
            if 0 <= p.index < len(df):
                row = df.iloc[p.index]
                color = C.BULLISH if p.direction == "bullish" else (
                    C.BEARISH if p.direction == "bearish" else C.NEUTRAL)
                arrow_y = row["Low"] * 0.998 if p.direction == "bullish" else row["High"] * 1.002
                fig.add_annotation(
                    x=df.index[p.index], y=arrow_y,
                    text=p.name, showarrow=True,
                    arrowhead=2, arrowcolor=color,
                    font=dict(size=9, color=color),
                    ax=0, ay=30 if p.direction == "bullish" else -30,
                )

    _apply_layout(fig, title=title, height=height)
    fig.update_xaxes(type="category", nticks=20)
    return fig


# ════════════════════════════════════════════════════════════════════
#  Volume Chart
# ════════════════════════════════════════════════════════════════════
def build_volume_chart(df: pd.DataFrame, height: int = 200) -> go.Figure:
    colors = [C.VOLUME_UP if c >= o else C.VOLUME_DOWN
              for c, o in zip(df["Close"], df["Open"])]
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=df.index, y=df["Volume"], marker_color=colors, name="Volume",
    ))
    if "Vol_MA" in df.columns:
        fig.add_trace(go.Scatter(
            x=df.index, y=df["Vol_MA"], mode="lines",
            line=dict(color=C.ACCENT_BLUE, width=1.5),
            name="Vol MA",
        ))
    _apply_layout(fig, title="Volume", height=height)
    fig.update_xaxes(type="category", nticks=20)
    return fig


# ════════════════════════════════════════════════════════════════════
#  RSI Chart
# ════════════════════════════════════════════════════════════════════
def build_rsi_chart(df: pd.DataFrame, height: int = 200) -> go.Figure:
    fig = go.Figure()
    if "RSI" not in df.columns:
        return fig

    fig.add_trace(go.Scatter(
        x=df.index, y=df["RSI"], mode="lines",
        line=dict(color=C.ACCENT_PURPLE, width=1.8), name="RSI",
    ))
    fig.add_hline(y=70, line_dash="dash", line_color=C.BEARISH, opacity=0.5)
    fig.add_hline(y=30, line_dash="dash", line_color=C.BULLISH, opacity=0.5)
    fig.add_hrect(y0=30, y1=70, fillcolor="rgba(255,255,255,0.02)",
                  line_width=0)
    _apply_layout(fig, title="RSI (14)", height=height)
    fig.update_yaxes(range=[0, 100])
    fig.update_xaxes(type="category", nticks=20)
    return fig


# ════════════════════════════════════════════════════════════════════
#  MACD Chart
# ════════════════════════════════════════════════════════════════════
def build_macd_chart(df: pd.DataFrame, height: int = 220) -> go.Figure:
    fig = go.Figure()
    if "MACD" not in df.columns:
        return fig

    # Histogram
    colors = [C.BULLISH if v >= 0 else C.BEARISH for v in df["MACD_Hist"]]
    fig.add_trace(go.Bar(
        x=df.index, y=df["MACD_Hist"], marker_color=colors,
        name="Histogram", opacity=0.5,
    ))
    fig.add_trace(go.Scatter(
        x=df.index, y=df["MACD"], mode="lines",
        line=dict(color=C.ACCENT_BLUE, width=1.5), name="MACD",
    ))
    fig.add_trace(go.Scatter(
        x=df.index, y=df["MACD_Signal"], mode="lines",
        line=dict(color=C.ACCENT_AMBER, width=1.2, dash="dot"), name="Signal",
    ))
    _apply_layout(fig, title="MACD (12, 26, 9)", height=height)
    fig.update_xaxes(type="category", nticks=20)
    return fig


# ════════════════════════════════════════════════════════════════════
#  Equity Curve (Backtesting)
# ════════════════════════════════════════════════════════════════════
def build_equity_chart(
    strategy: pd.Series, buy_hold: pd.Series, height: int = 400,
) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        y=strategy.values, mode="lines",
        line=dict(color=C.ACCENT_BLUE, width=2), name="Strategy",
    ))
    fig.add_trace(go.Scatter(
        y=buy_hold.values[:len(strategy)], mode="lines",
        line=dict(color=C.ACCENT_AMBER, width=1.5, dash="dash"),
        name="Buy & Hold",
    ))
    _apply_layout(fig, title="Equity Curve (Normalised to $1)", height=height)
    fig.update_xaxes(title_text="Bars")
    return fig


# ════════════════════════════════════════════════════════════════════
#  Signal Score Radar
# ════════════════════════════════════════════════════════════════════
def build_score_radar(sub_scores: Dict[str, float], height: int = 350) -> go.Figure:
    cats = [k.replace("_", " ").title() for k in sub_scores.keys()]
    vals = list(sub_scores.values())
    cats.append(cats[0])
    vals.append(vals[0])

    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=vals, theta=cats, fill="toself",
        fillcolor="rgba(79,195,247,0.15)",
        line=dict(color=C.ACCENT_BLUE, width=2),
        name="Sub-Scores",
    ))
    fig.update_layout(
        polar=dict(
            bgcolor=C.BG_SECONDARY,
            radialaxis=dict(visible=True, range=[0, 100], gridcolor=C.GRID,
                            tickfont=dict(size=10, color=C.TEXT_SECONDARY)),
            angularaxis=dict(gridcolor=C.GRID,
                             tickfont=dict(size=11, color=C.TEXT_PRIMARY)),
        ),
        paper_bgcolor=C.BG_PRIMARY,
        font=dict(family="Inter, sans-serif", color=C.TEXT_PRIMARY),
        height=height,
        margin=dict(l=60, r=60, t=40, b=40),
        showlegend=False,
    )
    return fig
