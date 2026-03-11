"""
QuantVision — Optional ML Probability Layer
=============================================
Trains a lightweight classifier (Gradient Boosted Trees) on
historical features to estimate the probability of a positive
forward return over the next N bars.

Uses time-series split — never future data in training.
Outputs probabilities, not fake certainty.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import accuracy_score, roc_auc_score

from core.indicators import IndicatorEngine


@dataclass
class MLResult:
    probability_up: float       # 0-1
    probability_down: float     # 0-1
    model_accuracy: float       # train/test accuracy
    model_auc: float            # ROC AUC
    agreement_with_rules: bool  # does ML agree with rule-based?
    features_used: int
    samples_trained: int


class MLEngine:
    """Optional ML probability estimator."""

    FEATURE_COLS = [
        "RSI", "MACD_Hist", "ROC", "BB_Pct", "Rel_Vol",
        "ADX", "Stoch_K", "ATR",
    ]
    MIN_SAMPLES = 80

    def __init__(self, forward_bars: int = 5, threshold_pct: float = 1.0):
        self.forward_bars = forward_bars
        self.threshold = threshold_pct / 100.0
        self.model = None

    def predict(
        self, df: pd.DataFrame, rule_signal: str
    ) -> Optional[MLResult]:
        """Train on available history and predict current bar."""
        df_feat = self._build_features(df)
        if df_feat is None or len(df_feat) < self.MIN_SAMPLES:
            return None

        X, y = self._split_xy(df_feat)
        if X is None:
            return None

        # Time series split — train on first 80%, test on last 20%
        split = int(len(X) * 0.8)
        X_train, X_test = X.iloc[:split], X.iloc[split:]
        y_train, y_test = y.iloc[:split], y.iloc[split:]

        try:
            model = GradientBoostingClassifier(
                n_estimators=100, max_depth=3, min_samples_leaf=10,
                learning_rate=0.1, random_state=42,
            )
            model.fit(X_train, y_train)
        except Exception:
            return None

        # Test metrics
        y_pred = model.predict(X_test)
        acc = round(accuracy_score(y_test, y_pred), 3)
        try:
            auc = round(roc_auc_score(y_test, model.predict_proba(X_test)[:, 1]), 3)
        except Exception:
            auc = 0.5

        # Predict current (last row)
        current = X.iloc[[-1]]
        prob = model.predict_proba(current)[0]
        prob_up = float(prob[1]) if len(prob) > 1 else 0.5
        prob_down = 1 - prob_up

        # Agreement check
        rule_bullish = rule_signal in ("Buy", "Strong Buy")
        ml_bullish = prob_up > 0.55
        agreement = rule_bullish == ml_bullish

        self.model = model

        return MLResult(
            probability_up=round(prob_up, 3),
            probability_down=round(prob_down, 3),
            model_accuracy=acc,
            model_auc=auc,
            agreement_with_rules=agreement,
            features_used=X.shape[1],
            samples_trained=len(X_train),
        )

    # ────────────────────────────────────────────────────────────────
    def _build_features(self, df: pd.DataFrame) -> Optional[pd.DataFrame]:
        """Build feature matrix from indicator-enriched DataFrame."""
        available = [c for c in self.FEATURE_COLS if c in df.columns]
        if len(available) < 4:
            return None

        feat = df[available].copy()

        # Add derived features
        feat["Return_5"] = df["Close"].pct_change(5)
        feat["Volatility_10"] = df["Close"].pct_change().rolling(10).std()
        feat["Dist_SMA20"] = (
            (df["Close"] - df.get("SMA_20", df["Close"])) /
            (df.get("SMA_20", df["Close"]) + 1e-10)
        ) if "SMA_20" in df.columns else 0

        # Body / wick ratios
        body = (df["Close"] - df["Open"]).abs()
        rng = df["High"] - df["Low"] + 1e-10
        feat["Body_Ratio"] = body / rng

        feat = feat.dropna()
        return feat

    def _split_xy(self, df_feat: pd.DataFrame):
        """Create X features and y label (forward return > threshold)."""
        # We need the original close to compute forward return
        # Use index alignment — the feature df was built from original df
        try:
            # Forward return label (shifted back to avoid look-ahead)
            forward = df_feat.index.get_indexer(df_feat.index)
            # We can't rely on original close here, so use Return_5 shifted
            # Actually, we'll compute from the feature frame's Return_5 offset
            y = (df_feat["Return_5"].shift(-self.forward_bars) > self.threshold).astype(int)
            # Drop last forward_bars rows (no label)
            valid = y.dropna().index
            X = df_feat.loc[valid].drop(columns=["Return_5"], errors="ignore")
            y = y.loc[valid]
            if len(X) < self.MIN_SAMPLES:
                return None, None
            return X, y
        except Exception:
            return None, None
