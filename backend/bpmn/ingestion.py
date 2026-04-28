"""
Sample-data generator and event ingestion helpers for the BPMN Dashboard.

Generates realistic demo data so the dashboard is fully functional out-of-the-box.
In production, replace with adapters for Camunda / SAP / Salesforce event streams.
"""

from __future__ import annotations

import hashlib
import logging
import random
import uuid
from datetime import datetime, timedelta
from typing import List, Optional

from sqlalchemy.orm import Session

from backend.bpmn.models import (
    BPMNUser,
    BPMNAnomaly,
    BPMNAuditLog,
    BPMNAlert,
    BaselineMetric,
    ProcessDefinition,
    ProcessEvent,
    ProcessInstance,
    Tenant,
    AnomalySeverity,
    AnomalyStatus,
    AuditAction,
    InstanceStatus,
    ProcessStatus,
    UserRole,
    RootCauseHypothesis,
)
from backend.bpmn.anomaly_detector import anomaly_detector
from backend.bpmn.root_cause import root_cause_engine

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Seed constants
# ---------------------------------------------------------------------------

_DEMO_API_KEY = "priya-demo-key-2026"

_PROCESS_DEFS = [
    {
        "key": "invoice-approval",
        "name": "Invoice Approval",
        "source": "CAMUNDA",
        "sla_hours": 4.0,
    },
    {
        "key": "loan-origination",
        "name": "Loan Origination",
        "source": "SAP",
        "sla_hours": 48.0,
    },
    {
        "key": "vendor-onboarding",
        "name": "Vendor Onboarding",
        "source": "SALESFORCE",
        "sla_hours": 72.0,
    },
]

_STEPS = {
    "invoice-approval": [
        "Document Receipt",
        "PO Matching",
        "Manager Sign-Off",
        "Finance Review",
        "Payment Release",
    ],
    "loan-origination": [
        "Application Intake",
        "Credit Check",
        "Risk Assessment",
        "Underwriting",
        "Final Approval",
        "Disbursement",
    ],
    "vendor-onboarding": [
        "Vendor Registration",
        "Document Verification",
        "Compliance Check",
        "Contract Signing",
        "System Provisioning",
    ],
}

_DEMO_USERS = [
    {"username": "priya", "role": UserRole.VP_OPERATIONS, "key": "priya-demo-key-2026"},
    {"username": "marcus", "role": UserRole.PROCESS_ENGINEER, "key": "marcus-demo-key-2026"},
    {"username": "elena", "role": UserRole.BUSINESS_ANALYST, "key": "elena-demo-key-2026"},
    {"username": "admin", "role": UserRole.ADMIN, "key": "admin-demo-key-2026"},
]

# ---------------------------------------------------------------------------
# Bootstrap
# ---------------------------------------------------------------------------

def _hash(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def seed_demo_data(db: Session, force: bool = False) -> None:
    """
    Populate the database with demo tenant, users, processes, instances, and anomalies.
    Idempotent – safe to call on every startup.
    """
    existing = db.query(Tenant).filter(Tenant.name == "demo-corp").first()
    if existing and not force:
        logger.info("Demo data already seeded; skipping.")
        return

    logger.info("Seeding demo data …")

    # Tenant
    tenant = existing or Tenant(name="demo-corp", api_key_hash=_hash("priya-demo-key-2026"))
    if not existing:
        db.add(tenant)
        db.flush()

    # Users
    for u in _DEMO_USERS:
        exists = db.query(BPMNUser).filter(
            BPMNUser.tenant_id == tenant.id, BPMNUser.username == u["username"]
        ).first()
        if not exists:
            db.add(BPMNUser(
                tenant_id=tenant.id,
                username=u["username"],
                api_key_hash=_hash(u["key"]),
                role=u["role"],
            ))

    db.flush()

    # Process definitions
    for pd in _PROCESS_DEFS:
        exists = db.query(ProcessDefinition).filter(
            ProcessDefinition.tenant_id == tenant.id,
            ProcessDefinition.process_key == pd["key"],
        ).first()
        if not exists:
            pdef = ProcessDefinition(
                tenant_id=tenant.id,
                process_key=pd["key"],
                name=pd["name"],
                source_system=pd["source"],
                sla_hours=pd["sla_hours"],
            )
            db.add(pdef)
    db.flush()

    # Fetch definitions for FK
    defs = {
        d.process_key: d
        for d in db.query(ProcessDefinition).filter(ProcessDefinition.tenant_id == tenant.id).all()
    }

    now = datetime.utcnow()

    # Generate instances + events for the last 7 days
    for pd_key, pdef in defs.items():
        steps = _STEPS.get(pd_key, ["Step 1", "Step 2"])
        baseline_times: List[float] = []

        for day_offset in range(7):
            day_start = now - timedelta(days=day_offset + 1)
            # 20-30 instances per day per process
            for _ in range(random.randint(20, 30)):
                # Most instances are "normal"; ~10% are slow/failed
                is_anomalous = random.random() < 0.10
                base_cycle = random.gauss(pdef.sla_hours * 60 * 0.6, pdef.sla_hours * 10)
                cycle_time = (
                    base_cycle * random.uniform(1.8, 3.0)
                    if is_anomalous
                    else max(10.0, base_cycle)
                )
                baseline_times.append(base_cycle)

                started = day_start + timedelta(minutes=random.randint(0, 1440))
                completed = started + timedelta(minutes=cycle_time)
                status = InstanceStatus.FAILED if (is_anomalous and random.random() < 0.3) else InstanceStatus.COMPLETED

                inst = ProcessInstance(
                    tenant_id=tenant.id,
                    process_definition_id=pdef.id,
                    instance_key=str(uuid.uuid4()),
                    status=status,
                    started_at=started,
                    completed_at=completed,
                    cycle_time_minutes=round(cycle_time, 1),
                    assignee=random.choice(["priya", "marcus", "elena", "system"]),
                    business_key=f"BK-{random.randint(1000, 9999)}",
                )
                db.add(inst)
                db.flush()

                # Add step events
                step_start = started
                for step in steps:
                    dur_ms = random.gauss(
                        (cycle_time / len(steps)) * 60_000,
                        5_000,
                    )
                    dur_ms = max(100.0, dur_ms)
                    event = ProcessEvent(
                        tenant_id=tenant.id,
                        instance_id=inst.id,
                        event_type="COMPLETE" if status != InstanceStatus.FAILED else random.choice(["COMPLETE", "FAIL"]),
                        activity_id=step.replace(" ", "_").upper(),
                        activity_name=step,
                        duration_ms=round(dur_ms, 1),
                        occurred_at=step_start,
                    )
                    db.add(event)
                    step_start += timedelta(milliseconds=dur_ms)

        # Compute baseline from the generated data
        bstats = anomaly_detector.build_baseline_from_instances(baseline_times)
        bm = db.query(BaselineMetric).filter(
            BaselineMetric.process_definition_id == pdef.id,
            BaselineMetric.metric_name == "cycle_time",
            BaselineMetric.activity_id == None,  # noqa: E711
        ).first()
        if not bm:
            db.add(BaselineMetric(
                tenant_id=tenant.id,
                process_definition_id=pdef.id,
                metric_name="cycle_time",
                mean=bstats.mean,
                std_dev=bstats.std_dev,
                p50=bstats.p50,
                p95=bstats.p95,
                p99=bstats.p99,
                sample_count=bstats.sample_count,
            ))

    db.flush()

    # Add a few open anomalies for demo
    inv_def = defs.get("invoice-approval")
    loan_def = defs.get("loan-origination")

    if inv_def:
        anomaly1 = BPMNAnomaly(
            tenant_id=tenant.id,
            process_definition_id=inv_def.id,
            anomaly_type="CYCLE_TIME",
            severity=AnomalySeverity.HIGH,
            status=AnomalyStatus.OPEN,
            confidence=0.89,
            deviation_sigma=3.2,
            description=(
                "Invoice Approval cycle time is 3.2σ above baseline. "
                "Manager Sign-Off step shows API timeout errors."
            ),
            detected_at=now - timedelta(hours=2),
        )
        db.add(anomaly1)
        db.flush()

        # Root causes
        rch1 = RootCauseHypothesis(
            anomaly_id=anomaly1.id,
            rank=1,
            description="External ERP API latency causing Manager Sign-Off step to timeout repeatedly.",
            confidence=0.89,
            hypothesis_type="EXTERNAL_API",
            evidence=[
                {"type": "keyword_match", "keyword": "timeout", "source": "event_log"},
                {"type": "step_duration", "step": "Manager Sign-Off", "p99_ms": 12500},
            ],
        )
        rch2 = RootCauseHypothesis(
            anomaly_id=anomaly1.id,
            rank=2,
            description="AP team backlog is causing manual approval queue to grow.",
            confidence=0.72,
            hypothesis_type="RESOURCE",
            evidence=[
                {"type": "keyword_match", "keyword": "backlog", "source": "event_log"},
            ],
        )
        db.add(rch1)
        db.add(rch2)

    if loan_def:
        anomaly2 = BPMNAnomaly(
            tenant_id=tenant.id,
            process_definition_id=loan_def.id,
            anomaly_type="CYCLE_TIME",
            severity=AnomalySeverity.MEDIUM,
            status=AnomalyStatus.OPEN,
            confidence=0.76,
            deviation_sigma=2.6,
            description=(
                "Loan Origination Credit Check step is 2.6σ above baseline. "
                "Possible external credit bureau service degradation."
            ),
            detected_at=now - timedelta(hours=5),
        )
        db.add(anomaly2)
        db.flush()
        rch3 = RootCauseHypothesis(
            anomaly_id=anomaly2.id,
            rank=1,
            description="Credit bureau external service latency spike (2x normal response time).",
            confidence=0.76,
            hypothesis_type="EXTERNAL_API",
            evidence=[
                {"type": "keyword_match", "keyword": "external", "source": "event_log"},
                {"type": "step_duration", "step": "Credit Check", "avg_ms": 8000},
            ],
        )
        db.add(rch3)

    # Audit log entries
    db.add(BPMNAuditLog(
        tenant_id=tenant.id,
        action=AuditAction.ANOMALY_DETECTED,
        actor="system",
        subject_type="anomaly",
        description="Anomaly detected on Invoice Approval process via statistical baseline.",
        confidence=0.89,
        outcome="OPEN",
    ))
    db.add(BPMNAuditLog(
        tenant_id=tenant.id,
        action=AuditAction.USER_LOGIN,
        actor="priya",
        actor_role=UserRole.VP_OPERATIONS,
        description="User priya logged in via API key.",
        outcome="SUCCESS",
    ))

    db.commit()
    logger.info("Demo data seeded successfully.")
