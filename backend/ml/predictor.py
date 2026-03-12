"""
XGBoost-based price direction predictor with model persistence.
Falls back to a simple moving average cross model when xgboost is unavailable.
"""

import logging
import os
import pickle
from typing import Dict, List, Optional

import numpy as np

from backend.config import settings
from backend.ml.indicators import calculate_rsi, calculate_macd, calculate_ema

logger = logging.getLogger(__name__)

try:
    import xgboost as xgb  # type: ignore
    _XGB_AVAILABLE = True
except ImportError:
    _XGB_AVAILABLE = False
    logger.warning("xgboost not available; using fallback predictor.")


def _build_features(closes: List[float]) -> Optional[np.ndarray]:
    """Build a feature vector from the last 50 close prices."""
    if len(closes) < 50:
        return None

    rsi = calculate_rsi(closes)
    macd_data = calculate_macd(closes)
    ema12 = calculate_ema(closes, 12)
    ema26 = calculate_ema(closes, 26)

    last_rsi = next((v for v in reversed(rsi) if v is not None), 50.0)
    last_macd = next((v for v in reversed(macd_data["macd"]) if v is not None), 0.0)
    last_macd_sig = next((v for v in reversed(macd_data["signal"]) if v is not None), 0.0)
    last_ema12 = next((v for v in reversed(ema12) if v is not None), closes[-1])
    last_ema26 = next((v for v in reversed(ema26) if v is not None), closes[-1])

    price = closes[-1]
    returns = [
        (closes[i] - closes[i - 1]) / closes[i - 1]
        for i in range(max(1, len(closes) - 5), len(closes))
    ]
    while len(returns) < 5:
        returns.insert(0, 0.0)

    features = [
        last_rsi / 100.0,
        last_macd,
        last_macd - last_macd_sig,
        (last_ema12 - last_ema26) / price if price else 0.0,
        *returns,
    ]
    return np.array(features, dtype=float).reshape(1, -1)


class PricePredictor:
    """Predict next-bar price direction (UP / DOWN / FLAT)."""

    def __init__(self) -> None:
        self._model = None
        self._model_path = os.path.join(settings.models_dir, "price_predictor.pkl")
        os.makedirs(settings.models_dir, exist_ok=True)

    def _load_model(self) -> None:
        if self._model is not None:
            return
        if not _XGB_AVAILABLE:
            return
        if os.path.exists(self._model_path):
            try:
                with open(self._model_path, "rb") as f:
                    self._model = pickle.load(f)
                logger.info("XGBoost model loaded from %s", self._model_path)
            except Exception as exc:
                logger.error("Failed to load model: %s", exc)

    def _save_model(self) -> None:
        if self._model is None:
            return
        try:
            with open(self._model_path, "wb") as f:
                pickle.dump(self._model, f)
        except Exception as exc:
            logger.error("Failed to save model: %s", exc)

    def train(self, closes: List[float]) -> Dict:
        """Train a simple XGBoost classifier on historical close prices."""
        if not _XGB_AVAILABLE:
            return {"status": "xgboost_unavailable"}
        if len(closes) < 100:
            return {"status": "insufficient_data", "required": 100, "provided": len(closes)}

        X, y = [], []
        for i in range(50, len(closes) - 1):
            features = _build_features(closes[:i + 1])
            if features is None:
                continue
            ret = (closes[i + 1] - closes[i]) / closes[i]
            label = 1 if ret > 0.0002 else (0 if ret < -0.0002 else 2)
            X.append(features[0])
            y.append(label)

        if len(X) < 10:
            return {"status": "insufficient_samples"}

        X_arr, y_arr = np.array(X), np.array(y)
        self._model = xgb.XGBClassifier(
            n_estimators=100,
            max_depth=4,
            learning_rate=0.1,
            eval_metric="mlogloss",
            use_label_encoder=False,
        )
        self._model.fit(X_arr, y_arr)
        self._save_model()
        return {"status": "trained", "samples": len(X)}

    def predict(self, closes: List[float]) -> Dict:
        """Predict next-bar direction."""
        self._load_model()
        features = _build_features(closes)
        if features is None:
            return {"direction": "NEUTRAL", "confidence": 0.0, "method": "insufficient_data"}

        if self._model is not None and _XGB_AVAILABLE:
            try:
                proba = self._model.predict_proba(features)[0]
                labels = ["UP", "DOWN", "FLAT"]
                best_idx = int(np.argmax(proba))
                return {
                    "direction": labels[best_idx],
                    "confidence": round(float(proba[best_idx]), 4),
                    "method": "xgboost",
                }
            except Exception as exc:
                logger.error("Prediction error: %s", exc)

        return self._fallback_predict(closes)

    def _fallback_predict(self, closes: List[float]) -> Dict:
        """Simple EMA-cross fallback when XGBoost is unavailable."""
        ema12 = calculate_ema(closes, 12)
        ema26 = calculate_ema(closes, 26)
        last_ema12 = next((v for v in reversed(ema12) if v is not None), None)
        last_ema26 = next((v for v in reversed(ema26) if v is not None), None)
        if last_ema12 is None or last_ema26 is None:
            return {"direction": "NEUTRAL", "confidence": 0.0, "method": "fallback"}
        direction = "UP" if last_ema12 > last_ema26 else "DOWN"
        return {"direction": direction, "confidence": 0.55, "method": "ema_cross"}


# Module-level singleton
predictor = PricePredictor()
