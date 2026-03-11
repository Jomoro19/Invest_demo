"""
QuantVision — News Sentiment Analyzer
========================================
Fetches ticker-related news from yfinance and scores headline sentiment
using a keyword-based approach. Lightweight, no external API keys needed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

import yfinance as yf
import streamlit as st


@dataclass
class NewsItem:
    title: str
    publisher: str
    link: str
    sentiment: float  # -1 to +1
    sentiment_label: str  # "Bullish" / "Bearish" / "Neutral"


@dataclass
class SentimentResult:
    overall_score: float  # -1 to +1
    overall_label: str
    num_articles: int
    headlines: List[NewsItem] = field(default_factory=list)


# ── Keyword banks ──────────────────────────────────────────────────
BULLISH_WORDS = {
    "surge", "surges", "soar", "soars", "rally", "rallies", "gain", "gains",
    "jump", "jumps", "bullish", "upgrade", "upgraded", "outperform", "beat",
    "beats", "record", "high", "growth", "boost", "boosts", "strong",
    "positive", "profit", "profits", "upside", "breakout", "buy", "top",
    "rises", "rise", "climbs", "climb", "boom", "rebounds", "rebound",
    "accelerate", "momentum", "optimism", "optimistic", "exceeds",
}

BEARISH_WORDS = {
    "drop", "drops", "fall", "falls", "decline", "declines", "crash",
    "crashes", "plunge", "plunges", "bearish", "downgrade", "downgraded",
    "underperform", "miss", "misses", "low", "loss", "losses", "weak",
    "negative", "risk", "warning", "sell", "selloff", "slump", "slumps",
    "tumble", "tumbles", "cut", "cuts", "fear", "fears", "recession",
    "layoffs", "layoff", "disappointing", "concern", "concerns",
}


def _score_headline(title: str) -> float:
    """Score a headline -1 to +1 based on keyword density."""
    words = set(title.lower().split())
    bull = len(words & BULLISH_WORDS)
    bear = len(words & BEARISH_WORDS)
    total = bull + bear
    if total == 0:
        return 0.0
    return round((bull - bear) / total, 2)


def _label(score: float) -> str:
    if score > 0.15:
        return "Bullish"
    elif score < -0.15:
        return "Bearish"
    return "Neutral"


@st.cache_data(ttl=600, show_spinner=False)
def fetch_news_sentiment(ticker: str, max_items: int = 10) -> Optional[SentimentResult]:
    """Fetch news for a ticker and return sentiment analysis."""
    try:
        t = yf.Ticker(ticker)
        news = t.news
        if not news:
            return None

        items: List[NewsItem] = []
        for article in news[:max_items]:
            # yfinance may return nested format: {'content': {'title': ...}}
            if isinstance(article, dict) and "content" in article:
                content = article["content"]
                title = content.get("title", "")
                publisher = content.get("provider", {}).get("displayName", "Unknown")
                click_url = content.get("clickThroughUrl", {})
                link = click_url.get("url", "") if isinstance(click_url, dict) else ""
            else:
                title = article.get("title", "")
                publisher = article.get("publisher", "Unknown")
                link = article.get("link", "")

            if not title:
                continue
            score = _score_headline(title)
            items.append(NewsItem(
                title=title,
                publisher=publisher,
                link=link,
                sentiment=score,
                sentiment_label=_label(score),
            ))

        if not items:
            return None

        avg_score = round(sum(i.sentiment for i in items) / len(items), 3)

        return SentimentResult(
            overall_score=avg_score,
            overall_label=_label(avg_score),
            num_articles=len(items),
            headlines=items,
        )
    except Exception:
        return None
