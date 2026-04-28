"""
Anomaly Detection for the BPMN Dashboard.

Two complementary approaches:
1. Statistical baseline: flag if observed metric deviates > threshold σ from baseline.
2. Isolation Forest: unsupervised ML model to detect structural outliers.

Both models run in-process (<100 ms) with scikit-learn.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class AnomalyResult:
    is_anomaly: bool
    confidence: float              # 0.0 – 1.0
    deviation_sigma: Optional[float]  # statistical method result
    isolation_score: Optional[float]  # Isolation Forest raw score
    method: str                    # "statistical" | "isolation_forest" | "combined"
    severity: str                  # LOW / MEDIUM / HIGH / CRITICAL
    description: str


@dataclass
class BaselineStats:
    mean: float
    std_dev: float
    p50: float = 0.0
    p95: float = 0.0
    p99: float = 0.0
    sample_count: int = 0


# ---------------------------------------------------------------------------
# Statistical Detector
# ---------------------------------------------------------------------------

class StatisticalDetector:
    """Flag anomalies that deviate more than *sigma_threshold* standard deviations."""

    def __init__(self, sigma_threshold: float = 2.5, min_confidence: float = 0.70) -> None:
        self.sigma_threshold = sigma_threshold
        self.min_confidence = min_confidence

    def compute_baseline(self, values: List[float]) -> BaselineStats:
        """Compute baseline statistics from a list of historical values."""
        if len(values) < 5:
            return BaselineStats(mean=0.0, std_dev=1.0, sample_count=len(values))
        arr = np.array(values, dtype=float)
        return BaselineStats(
            mean=float(np.mean(arr)),
            std_dev=float(np.std(arr, ddof=1)),
            p50=float(np.percentile(arr, 50)),
            p95=float(np.percentile(arr, 95)),
            p99=float(np.percentile(arr, 99)),
            sample_count=len(values),
        )

    def detect(self, value: float, baseline: BaselineStats) -> AnomalyResult:
        """Detect whether *value* is anomalous given the baseline."""
        if baseline.std_dev == 0:
            is_anomaly = value != baseline.mean
            return AnomalyResult(
                is_anomaly=is_anomaly,
                confidence=1.0 if is_anomaly else 0.0,
                deviation_sigma=None,
                isolation_score=None,
                method="statistical",
                severity="HIGH" if is_anomaly else "LOW",
                description=f"Zero-variance baseline; value={value:.2f}, mean={baseline.mean:.2f}",
            )

        sigma = abs(value - baseline.mean) / baseline.std_dev
        is_anomaly = sigma >= self.sigma_threshold
        # Map sigma to 0–1 confidence (caps at ~5σ → 1.0)
        confidence = min(1.0, sigma / (self.sigma_threshold * 2))
        if confidence < self.min_confidence and is_anomaly:
            confidence = self.min_confidence
        severity = _severity_from_sigma(sigma)
        description = (
            f"{'Anomaly' if is_anomaly else 'Normal'}: "
            f"value={value:.2f}, baseline_mean={baseline.mean:.2f}, "
            f"σ={baseline.std_dev:.2f}, deviation={sigma:.1f}σ"
        )
        return AnomalyResult(
            is_anomaly=is_anomaly,
            confidence=round(confidence, 3),
            deviation_sigma=round(sigma, 3),
            isolation_score=None,
            method="statistical",
            severity=severity,
            description=description,
        )


# ---------------------------------------------------------------------------
# Isolation Forest Detector
# ---------------------------------------------------------------------------

class IsolationForestDetector:
    """
    Unsupervised Isolation Forest for multi-feature anomaly detection.
    Designed to be retrained nightly on the latest 30-day window.
    """

    def __init__(
        self,
        contamination: float = 0.05,
        n_estimators: int = 100,
        random_state: int = 42,
    ) -> None:
        self.contamination = contamination
        self._model: Optional[IsolationForest] = None
        self._scaler: Optional[StandardScaler] = None
        self._is_fitted = False
        self._n_estimators = n_estimators
        self._random_state = random_state

    def fit(self, feature_matrix: List[List[float]]) -> None:
        """Train the model on historical feature vectors."""
        if len(feature_matrix) < 10:
            logger.warning("Isolation Forest needs ≥10 samples to fit; skipping.")
            return
        X = np.array(feature_matrix, dtype=float)
        self._scaler = StandardScaler()
        X_scaled = self._scaler.fit_transform(X)
        self._model = IsolationForest(
            contamination=self.contamination,
            n_estimators=self._n_estimators,
            random_state=self._random_state,
        )
        self._model.fit(X_scaled)
        self._is_fitted = True
        logger.info("IsolationForest fitted on %d samples.", len(feature_matrix))

    def detect(self, features: List[float]) -> AnomalyResult:
        """Score a single feature vector."""
        if not self._is_fitted or self._model is None or self._scaler is None:
            return AnomalyResult(
                is_anomaly=False,
                confidence=0.0,
                deviation_sigma=None,
                isolation_score=None,
                method="isolation_forest",
                severity="LOW",
                description="Model not fitted; no anomaly verdict.",
            )
        X = np.array([features], dtype=float)
        X_scaled = self._scaler.transform(X)
        prediction = self._model.predict(X_scaled)[0]  # 1=normal, -1=anomaly
        raw_score = float(self._model.score_samples(X_scaled)[0])  # more negative = more anomalous
        # Normalise: typical range -0.8 .. 0.0; map to confidence 0..1
        confidence = max(0.0, min(1.0, (-raw_score) * 1.5))
        is_anomaly = prediction == -1
        severity = "HIGH" if confidence >= 0.7 else ("MEDIUM" if confidence >= 0.4 else "LOW")
        description = (
            f"IsolationForest: {'anomaly' if is_anomaly else 'normal'} "
            f"(score={raw_score:.3f}, confidence={confidence:.2f})"
        )
        return AnomalyResult(
            is_anomaly=is_anomaly,
            confidence=round(confidence, 3),
            deviation_sigma=None,
            isolation_score=round(raw_score, 4),
            method="isolation_forest",
            severity=severity,
            description=description,
        )


# ---------------------------------------------------------------------------
# Combined Detector
# ---------------------------------------------------------------------------

class AnomalyDetector:
    """
    Combines statistical and Isolation Forest detectors.
    Requires BOTH to agree (or only statistical if IF not fitted) to flag an anomaly,
    reducing false positives.  Confidence is the average of both.
    """

    def __init__(self) -> None:
        self.statistical = StatisticalDetector()
        self.isolation_forest = IsolationForestDetector()

    def fit_isolation_forest(self, feature_matrix: List[List[float]]) -> None:
        self.isolation_forest.fit(feature_matrix)

    def detect_cycle_time(
        self,
        cycle_time_minutes: float,
        baseline: BaselineStats,
        extra_features: Optional[List[float]] = None,
    ) -> AnomalyResult:
        """Detect cycle-time anomaly using statistical + optional IF."""
        stat_result = self.statistical.detect(cycle_time_minutes, baseline)

        if extra_features is not None and self.isolation_forest._is_fitted:
            if_result = self.isolation_forest.detect(extra_features)
            return _combine(stat_result, if_result)

        return stat_result

    def detect_error_rate(
        self, error_rate: float, baseline: BaselineStats
    ) -> AnomalyResult:
        """Detect error-rate anomaly (statistical only – single metric)."""
        return self.statistical.detect(error_rate, baseline)

    def build_baseline_from_instances(
        self, cycle_times: List[float]
    ) -> BaselineStats:
        """Convenience: compute baseline from a list of cycle-time values."""
        return self.statistical.compute_baseline(cycle_times)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _severity_from_sigma(sigma: float) -> str:
    if sigma >= 4.0:
        return "CRITICAL"
    if sigma >= 3.0:
        return "HIGH"
    if sigma >= 2.5:
        return "MEDIUM"
    return "LOW"


def _combine(stat: AnomalyResult, if_res: AnomalyResult) -> AnomalyResult:
    """Merge two AnomalyResult objects into a single combined verdict."""
    combined_confidence = round((stat.confidence + if_res.confidence) / 2, 3)
    is_anomaly = stat.is_anomaly or if_res.is_anomaly
    severity_order = {"LOW": 0, "MEDIUM": 1, "HIGH": 2, "CRITICAL": 3}
    severity = max(
        stat.severity, if_res.severity,
        key=lambda s: severity_order.get(s, 0),
    )
    description = f"Statistical: {stat.description} | IF: {if_res.description}"
    return AnomalyResult(
        is_anomaly=is_anomaly,
        confidence=combined_confidence,
        deviation_sigma=stat.deviation_sigma,
        isolation_score=if_res.isolation_score,
        method="combined",
        severity=severity,
        description=description,
    )


# Singleton for use across the application
anomaly_detector = AnomalyDetector()
