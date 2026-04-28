"""
Root-Cause Analysis Engine for the BPMN Dashboard.

Produces a ranked list of explainable hypotheses for a given anomaly by
correlating process events, step durations, and external health signals.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Data types
# ---------------------------------------------------------------------------

@dataclass
class Hypothesis:
    rank: int
    description: str
    confidence: float          # 0.0 – 1.0
    hypothesis_type: str       # EXTERNAL_API | RESOURCE | DATA | POLICY | UNKNOWN
    evidence: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class RootCauseReport:
    anomaly_id: int
    process_name: str
    hypotheses: List[Hypothesis]
    top_hypothesis: Optional[Hypothesis] = None


# ---------------------------------------------------------------------------
# Correlation rules
# ---------------------------------------------------------------------------

# Each rule: (keyword pattern, hypothesis_type, base_confidence, description_template)
_RULES: List[Dict[str, Any]] = [
    {
        "keywords": ["timeout", "latency", "api", "external", "downstream", "5xx", "503", "connection"],
        "type": "EXTERNAL_API",
        "base_conf": 0.85,
        "template": (
            "External service/API latency or outage detected. "
            "Process steps relying on downstream API calls are slower than baseline."
        ),
    },
    {
        "keywords": ["resource", "cpu", "memory", "thread", "queue", "backlog", "overload"],
        "type": "RESOURCE",
        "base_conf": 0.78,
        "template": (
            "Resource contention (CPU/memory/queue depth) is causing processing delays. "
            "Worker pool may be saturated."
        ),
    },
    {
        "keywords": ["data", "missing", "null", "invalid", "schema", "format", "parse"],
        "type": "DATA",
        "base_conf": 0.72,
        "template": (
            "Upstream data quality issue: missing or malformed input data is causing "
            "step retries or manual review escalations."
        ),
    },
    {
        "keywords": ["policy", "approval", "sla", "rule", "escalation", "manual", "review"],
        "type": "POLICY",
        "base_conf": 0.68,
        "template": (
            "Business policy or approval rule requires manual intervention. "
            "Volume of items pending human review is above baseline."
        ),
    },
    {
        "keywords": ["deploy", "release", "update", "migration", "version", "upgrade"],
        "type": "DEPLOYMENT",
        "base_conf": 0.65,
        "template": (
            "A recent deployment or configuration change may have introduced a regression. "
            "Anomaly onset correlates with deployment window."
        ),
    },
]


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------

class RootCauseEngine:
    """
    Lightweight correlation-based root-cause engine.

    For v1: rule-based pattern matching against event descriptions + metadata.
    Produces ranked hypotheses with confidence scores and evidence pointers.
    """

    def analyse(
        self,
        anomaly_id: int,
        process_name: str,
        anomaly_description: str,
        event_descriptions: List[str],
        extra_signals: Optional[Dict[str, Any]] = None,
    ) -> RootCauseReport:
        """
        Analyse a process anomaly and return ranked hypotheses.

        Parameters
        ----------
        anomaly_id:
            DB id of the anomaly being explained.
        process_name:
            Human-readable process name.
        anomaly_description:
            The anomaly detector's description string.
        event_descriptions:
            List of recent process event activity names / error messages.
        extra_signals:
            Optional dict of external health signals (e.g. API latency readings).
        """
        all_text = " ".join(
            [anomaly_description.lower()]
            + [e.lower() for e in event_descriptions]
            + [str(v).lower() for v in (extra_signals or {}).values()]
        )

        scored: List[Dict[str, Any]] = []
        for rule in _RULES:
            hits = [kw for kw in rule["keywords"] if kw in all_text]
            if hits:
                # Boost confidence per matching keyword (caps at 0.97)
                conf = min(0.97, rule["base_conf"] + 0.03 * len(hits))
                evidence = [
                    {"type": "keyword_match", "keyword": kw, "source": "event_log"}
                    for kw in hits
                ]
                if extra_signals:
                    evidence.append(
                        {"type": "external_signal", "signals": extra_signals}
                    )
                scored.append(
                    {
                        "type": rule["type"],
                        "conf": conf,
                        "desc": rule["template"],
                        "evidence": evidence,
                    }
                )

        # If no rule matched, add a generic "unknown" hypothesis
        if not scored:
            scored.append(
                {
                    "type": "UNKNOWN",
                    "conf": 0.45,
                    "desc": (
                        "No specific pattern identified. "
                        "Manual investigation of recent process events is recommended."
                    ),
                    "evidence": [],
                }
            )

        # Sort descending by confidence; assign ranks
        scored.sort(key=lambda x: x["conf"], reverse=True)
        hypotheses = [
            Hypothesis(
                rank=i + 1,
                description=item["desc"],
                confidence=round(item["conf"], 3),
                hypothesis_type=item["type"],
                evidence=item["evidence"],
            )
            for i, item in enumerate(scored[:3])  # return top-3
        ]

        return RootCauseReport(
            anomaly_id=anomaly_id,
            process_name=process_name,
            hypotheses=hypotheses,
            top_hypothesis=hypotheses[0] if hypotheses else None,
        )


# Singleton
root_cause_engine = RootCauseEngine()
