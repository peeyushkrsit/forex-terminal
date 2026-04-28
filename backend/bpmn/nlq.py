"""
Natural Language Query (NLQ) interface for the BPMN Dashboard.

Parses plain-English questions from Elena-style users and converts them
into structured filter/query objects. Returns a structured response with
cited data and a human-readable narrative.

v1: Rule-based intent classification + template responses.
(LLM integration can be substituted by replacing the _classify method.)
"""

from __future__ import annotations

import re
import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Intent catalogue
# ---------------------------------------------------------------------------

@dataclass
class QueryIntent:
    intent: str                       # slow_approvals | top_bottlenecks | error_summary | ...
    filters: Dict[str, Any] = field(default_factory=dict)
    raw_question: str = ""


@dataclass
class NLQResponse:
    intent: str
    narrative: str                    # plain-English explanation
    data: Dict[str, Any] = field(default_factory=dict)
    confidence: float = 0.0
    cited_facts: List[str] = field(default_factory=list)
    suggestion: Optional[str] = None


# ---------------------------------------------------------------------------
# Pattern definitions
# ---------------------------------------------------------------------------

_PATTERNS: List[Dict[str, Any]] = [
    {
        "intent": "slow_approvals",
        "patterns": [
            r"why.*approv.*slow",
            r"approv.*tak.*long",
            r"slow.*approv",
            r"bottleneck.*approv",
            r"approv.*delay",
        ],
        "narrative_template": (
            "Based on the last 24 hours of data, approval steps are taking "
            "{avg_cycle_time:.1f} minutes on average — {deviation:.0f}% above the "
            "{baseline:.1f}-minute baseline. The most likely root cause (confidence "
            "{confidence:.0%}) is {root_cause}."
        ),
    },
    {
        "intent": "top_bottlenecks",
        "patterns": [
            r"bottleneck",
            r"slowest.*step",
            r"which.*step.*slow",
            r"worst.*perform",
            r"process.*problem",
        ],
        "narrative_template": (
            "The top {count} bottleneck steps right now are: {steps}. "
            "Together they account for {pct:.0f}% of total cycle-time delays."
        ),
    },
    {
        "intent": "error_summary",
        "patterns": [
            r"error",
            r"fail",
            r"exception",
            r"broke",
            r"crash",
        ],
        "narrative_template": (
            "There are {error_count} failed process instances in the last hour. "
            "The most common error is: '{top_error}'."
        ),
    },
    {
        "intent": "instances_over_duration",
        "patterns": [
            r"instance.*(?:took|tak|over|more than|longer than|>)\s*(\d+)\s*(hour|hr|min|minute)",
            r"show.*instance.*(?:over|more than|>)\s*(\d+)\s*(hour|hr|min|minute)",
            r"how many.*(?:over|longer than)\s*(\d+)\s*(hour|hr|min|minute)",
        ],
        "narrative_template": (
            "There are {count} instances that exceeded {threshold} {unit}. "
            "The longest running instance has been active for {max_time:.1f} {unit}."
        ),
    },
    {
        "intent": "sla_status",
        "patterns": [
            r"sla",
            r"on.?time",
            r"compliance",
            r"meeting.*target",
            r"within.*target",
        ],
        "narrative_template": (
            "Current SLA compliance rate: {compliance:.1f}%. "
            "{breach_count} instance(s) have breached their SLA today."
        ),
    },
    {
        "intent": "anomaly_list",
        "patterns": [
            r"anomal",
            r"unusual",
            r"alert",
            r"spike",
            r"outlier",
        ],
        "narrative_template": (
            "There are {count} open anomalies. The most severe is: {top_anomaly}."
        ),
    },
]


# ---------------------------------------------------------------------------
# NLQ Engine
# ---------------------------------------------------------------------------

class NLQEngine:

    def classify(self, question: str) -> QueryIntent:
        """Map a natural-language question to a structured intent."""
        q = question.lower().strip()
        for spec in _PATTERNS:
            for pat in spec["patterns"]:
                m = re.search(pat, q)
                if m:
                    filters: Dict[str, Any] = {}
                    # Extract numeric duration if present in groups
                    if m.lastindex and m.lastindex >= 2:
                        try:
                            filters["duration_value"] = int(m.group(1))
                            filters["duration_unit"] = m.group(2)
                        except (IndexError, ValueError):
                            pass
                    return QueryIntent(
                        intent=spec["intent"],
                        filters=filters,
                        raw_question=question,
                    )
        # Fallback
        return QueryIntent(intent="general_help", raw_question=question)

    def answer(
        self, question: str, context: Dict[str, Any]
    ) -> NLQResponse:
        """
        Generate a structured response for a natural-language question.

        Parameters
        ----------
        question: the user's raw text question
        context: dict of real-time data (processes, anomalies, instances, etc.)
                 injected by the API layer from database queries
        """
        intent_obj = self.classify(question)
        intent = intent_obj.intent

        # ---- slow_approvals ------------------------------------------------
        if intent == "slow_approvals":
            avg = context.get("avg_cycle_time", 0)
            baseline = context.get("baseline_cycle_time", 1)
            deviation_pct = ((avg - baseline) / baseline * 100) if baseline else 0
            root_cause = context.get("top_root_cause", "undetermined")
            confidence = context.get("root_cause_confidence", 0.75)
            narrative = (
                f"Based on recent data, approval steps are averaging {avg:.1f} minutes — "
                f"{deviation_pct:.0f}% above the {baseline:.1f}-minute baseline. "
                f"The most likely root cause (confidence {confidence:.0%}) is: {root_cause}."
            )
            cited = [
                f"avg_cycle_time={avg:.1f} min",
                f"baseline={baseline:.1f} min",
                f"root_cause={root_cause}",
            ]
            return NLQResponse(
                intent=intent,
                narrative=narrative,
                data=context,
                confidence=confidence,
                cited_facts=cited,
                suggestion=(
                    "Consider escalating pending approvals to senior approvers "
                    "or auto-routing low-risk items to reduce queue depth."
                ),
            )

        # ---- top_bottlenecks -----------------------------------------------
        elif intent == "top_bottlenecks":
            bottlenecks = context.get("bottlenecks", [])
            steps_str = (
                ", ".join(b.get("step_name", "?") for b in bottlenecks[:3])
                if bottlenecks
                else "none identified"
            )
            pct = context.get("bottleneck_delay_pct", 0)
            narrative = (
                f"The top bottleneck steps right now are: {steps_str}. "
                f"They account for {pct:.0f}% of total cycle-time delays."
            )
            return NLQResponse(
                intent=intent,
                narrative=narrative,
                data=context,
                confidence=0.80,
                cited_facts=[f"top_steps={steps_str}", f"delay_pct={pct:.0f}%"],
                suggestion="Focus optimisation effort on the first bottleneck step first.",
            )

        # ---- error_summary -------------------------------------------------
        elif intent == "error_summary":
            count = context.get("error_count", 0)
            top_error = context.get("top_error", "unknown")
            narrative = (
                f"There are {count} failed process instances in the last hour. "
                f"The most common error is: '{top_error}'."
            )
            return NLQResponse(
                intent=intent,
                narrative=narrative,
                data=context,
                confidence=0.90,
                cited_facts=[f"error_count={count}", f"top_error={top_error}"],
            )

        # ---- instances_over_duration ---------------------------------------
        elif intent == "instances_over_duration":
            count = context.get("count", 0)
            threshold = intent_obj.filters.get("duration_value", "?")
            unit = intent_obj.filters.get("duration_unit", "minutes")
            max_time = context.get("max_time", 0)
            narrative = (
                f"There are {count} instances that exceeded {threshold} {unit}. "
                f"The longest has been running for {max_time:.1f} {unit}."
            )
            return NLQResponse(
                intent=intent,
                narrative=narrative,
                data=context,
                confidence=0.95,
                cited_facts=[f"count={count}", f"threshold={threshold} {unit}"],
            )

        # ---- sla_status ---------------------------------------------------
        elif intent == "sla_status":
            compliance = context.get("sla_compliance_pct", 100.0)
            breaches = context.get("sla_breach_count", 0)
            narrative = (
                f"Current SLA compliance: {compliance:.1f}%. "
                f"{breaches} instance(s) have breached their SLA today."
            )
            return NLQResponse(
                intent=intent,
                narrative=narrative,
                data=context,
                confidence=0.92,
                cited_facts=[
                    f"sla_compliance={compliance:.1f}%",
                    f"breach_count={breaches}",
                ],
                suggestion="Review breached instances and trigger escalation if needed."
                if breaches > 0
                else None,
            )

        # ---- anomaly_list -------------------------------------------------
        elif intent == "anomaly_list":
            count = context.get("anomaly_count", 0)
            top = context.get("top_anomaly", "no anomalies detected")
            narrative = (
                f"There are {count} open anomalies. "
                f"The most severe: {top}."
            )
            return NLQResponse(
                intent=intent,
                narrative=narrative,
                data=context,
                confidence=0.88,
                cited_facts=[f"open_anomalies={count}"],
            )

        # ---- general_help -------------------------------------------------
        else:
            return NLQResponse(
                intent="general_help",
                narrative=(
                    "I can help you with: approval delays, process bottlenecks, "
                    "error summaries, SLA status, anomalies, and instance queries. "
                    "Try asking: 'Why are approvals slower?' or 'Show me the top bottlenecks'."
                ),
                data={},
                confidence=1.0,
                cited_facts=[],
                suggestion="Rephrase your question or use one of the suggested queries.",
            )


# Singleton
nlq_engine = NLQEngine()
