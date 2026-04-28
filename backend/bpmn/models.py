"""
SQLAlchemy ORM models for the BPMN Business Process Observability Dashboard.
Extends the existing Forex Terminal database with BPMN-specific tables.
"""

from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    Float,
    String,
    DateTime,
    Boolean,
    Text,
    ForeignKey,
    JSON,
    Enum as SAEnum,
)
from sqlalchemy.orm import relationship
from backend.data.models import Base
import enum


# ---------------------------------------------------------------------------
# Enum types
# ---------------------------------------------------------------------------

class ProcessStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    SUSPENDED = "SUSPENDED"


class InstanceStatus(str, enum.Enum):
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    SUSPENDED = "SUSPENDED"


class AnomalySeverity(str, enum.Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class AnomalyStatus(str, enum.Enum):
    OPEN = "OPEN"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    RESOLVED = "RESOLVED"


class AuditAction(str, enum.Enum):
    ANOMALY_DETECTED = "ANOMALY_DETECTED"
    ROOT_CAUSE_PROPOSED = "ROOT_CAUSE_PROPOSED"
    RECOMMENDATION_MADE = "RECOMMENDATION_MADE"
    RECOMMENDATION_APPROVED = "RECOMMENDATION_APPROVED"
    RECOMMENDATION_REJECTED = "RECOMMENDATION_REJECTED"
    ALERT_SENT = "ALERT_SENT"
    USER_LOGIN = "USER_LOGIN"
    NLQ_QUERY = "NLQ_QUERY"
    BASELINE_UPDATED = "BASELINE_UPDATED"
    CONFIG_CHANGED = "CONFIG_CHANGED"


class UserRole(str, enum.Enum):
    VP_OPERATIONS = "VP_OPERATIONS"        # Priya – executive view
    PROCESS_ENGINEER = "PROCESS_ENGINEER"  # Marcus – developer detail
    BUSINESS_ANALYST = "BUSINESS_ANALYST"  # Elena – simplified view
    ADMIN = "ADMIN"


# ---------------------------------------------------------------------------
# Tenant
# ---------------------------------------------------------------------------

class Tenant(Base):
    """Multi-tenant isolation boundary."""

    __tablename__ = "bpmn_tenants"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, unique=True)
    api_key_hash = Column(String(256), nullable=False, index=True)  # SHA-256 of the key
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    users = relationship("BPMNUser", back_populates="tenant", cascade="all, delete-orphan")
    process_definitions = relationship("ProcessDefinition", back_populates="tenant")


# ---------------------------------------------------------------------------
# Users (RBAC)
# ---------------------------------------------------------------------------

class BPMNUser(Base):
    """User with role-based access within a tenant."""

    __tablename__ = "bpmn_users"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("bpmn_tenants.id"), nullable=False, index=True)
    username = Column(String(100), nullable=False)
    api_key_hash = Column(String(256), nullable=False, index=True)
    role = Column(String(30), nullable=False, default=UserRole.BUSINESS_ANALYST)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)

    tenant = relationship("Tenant", back_populates="users")


# ---------------------------------------------------------------------------
# Process Definition
# ---------------------------------------------------------------------------

class ProcessDefinition(Base):
    """A deployed BPMN process definition (e.g. Invoice Approval)."""

    __tablename__ = "bpmn_process_definitions"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("bpmn_tenants.id"), nullable=False, index=True)
    process_key = Column(String(100), nullable=False, index=True)
    name = Column(String(300), nullable=False)
    version = Column(Integer, default=1)
    source_system = Column(String(50), default="CAMUNDA")  # CAMUNDA / SAP / SALESFORCE
    status = Column(String(20), default=ProcessStatus.ACTIVE)
    sla_hours = Column(Float, nullable=True)  # expected max cycle time in hours
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    bpmn_xml = Column(Text, nullable=True)  # optional stored BPMN XML

    tenant = relationship("Tenant", back_populates="process_definitions")
    instances = relationship("ProcessInstance", back_populates="process_definition")
    baselines = relationship("BaselineMetric", back_populates="process_definition")


# ---------------------------------------------------------------------------
# Process Instance
# ---------------------------------------------------------------------------

class ProcessInstance(Base):
    """A single running or completed execution of a process definition."""

    __tablename__ = "bpmn_process_instances"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("bpmn_tenants.id"), nullable=False, index=True)
    process_definition_id = Column(
        Integer, ForeignKey("bpmn_process_definitions.id"), nullable=False, index=True
    )
    instance_key = Column(String(100), nullable=False, unique=True, index=True)
    status = Column(String(20), default=InstanceStatus.RUNNING)
    current_step = Column(String(200), nullable=True)
    started_at = Column(DateTime, default=datetime.utcnow, index=True)
    completed_at = Column(DateTime, nullable=True)
    cycle_time_minutes = Column(Float, nullable=True)  # computed on completion
    assignee = Column(String(100), nullable=True)
    business_key = Column(String(200), nullable=True)  # e.g. invoice number
    variables = Column(JSON, nullable=True)

    process_definition = relationship("ProcessDefinition", back_populates="instances")
    events = relationship("ProcessEvent", back_populates="instance", cascade="all, delete-orphan")
    anomalies = relationship("BPMNAnomaly", back_populates="instance")


# ---------------------------------------------------------------------------
# Process Event
# ---------------------------------------------------------------------------

class ProcessEvent(Base):
    """Individual step/activity event within a process instance."""

    __tablename__ = "bpmn_process_events"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("bpmn_tenants.id"), nullable=False, index=True)
    instance_id = Column(Integer, ForeignKey("bpmn_process_instances.id"), nullable=False, index=True)
    event_type = Column(String(50), nullable=False)  # START / COMPLETE / FAIL / ASSIGN
    activity_id = Column(String(100), nullable=True)
    activity_name = Column(String(300), nullable=True)
    duration_ms = Column(Float, nullable=True)
    error_message = Column(Text, nullable=True)
    occurred_at = Column(DateTime, default=datetime.utcnow, index=True)
    metadata = Column(JSON, nullable=True)

    instance = relationship("ProcessInstance", back_populates="events")


# ---------------------------------------------------------------------------
# Baseline Metric
# ---------------------------------------------------------------------------

class BaselineMetric(Base):
    """Statistical baseline for a process definition step or the whole process."""

    __tablename__ = "bpmn_baseline_metrics"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("bpmn_tenants.id"), nullable=False, index=True)
    process_definition_id = Column(
        Integer, ForeignKey("bpmn_process_definitions.id"), nullable=False, index=True
    )
    activity_id = Column(String(100), nullable=True)   # None = whole-process baseline
    metric_name = Column(String(100), nullable=False)  # cycle_time / error_rate / throughput
    mean = Column(Float, nullable=False)
    std_dev = Column(Float, nullable=False)
    p50 = Column(Float, nullable=True)
    p95 = Column(Float, nullable=True)
    p99 = Column(Float, nullable=True)
    sample_count = Column(Integer, default=0)
    computed_at = Column(DateTime, default=datetime.utcnow)

    process_definition = relationship("ProcessDefinition", back_populates="baselines")


# ---------------------------------------------------------------------------
# Anomaly
# ---------------------------------------------------------------------------

class BPMNAnomaly(Base):
    """Detected anomaly on a process instance or step."""

    __tablename__ = "bpmn_anomalies"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("bpmn_tenants.id"), nullable=False, index=True)
    instance_id = Column(Integer, ForeignKey("bpmn_process_instances.id"), nullable=True, index=True)
    process_definition_id = Column(
        Integer, ForeignKey("bpmn_process_definitions.id"), nullable=False, index=True
    )
    anomaly_type = Column(String(50), nullable=False)  # CYCLE_TIME / ERROR_RATE / THROUGHPUT
    severity = Column(String(10), nullable=False, default=AnomalySeverity.MEDIUM)
    status = Column(String(20), nullable=False, default=AnomalyStatus.OPEN)
    confidence = Column(Float, nullable=False)           # 0.0 – 1.0
    deviation_sigma = Column(Float, nullable=True)       # how many std-devs from baseline
    isolation_score = Column(Float, nullable=True)       # Isolation Forest score
    description = Column(Text, nullable=True)
    detected_at = Column(DateTime, default=datetime.utcnow, index=True)
    acknowledged_at = Column(DateTime, nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    acknowledged_by = Column(String(100), nullable=True)
    root_causes = relationship("RootCauseHypothesis", back_populates="anomaly")
    instance = relationship("ProcessInstance", back_populates="anomalies")


# ---------------------------------------------------------------------------
# Root Cause Hypothesis
# ---------------------------------------------------------------------------

class RootCauseHypothesis(Base):
    """AI-generated hypothesis explaining an anomaly."""

    __tablename__ = "bpmn_root_cause_hypotheses"

    id = Column(Integer, primary_key=True, index=True)
    anomaly_id = Column(Integer, ForeignKey("bpmn_anomalies.id"), nullable=False, index=True)
    rank = Column(Integer, default=1)  # 1 = most likely
    description = Column(Text, nullable=False)
    evidence = Column(JSON, nullable=True)  # list of supporting data points
    confidence = Column(Float, nullable=False)
    hypothesis_type = Column(String(50), nullable=True)  # EXTERNAL_API / RESOURCE / DATA / POLICY
    created_at = Column(DateTime, default=datetime.utcnow)
    reviewed_by = Column(String(100), nullable=True)
    review_outcome = Column(String(20), nullable=True)  # CONFIRMED / REJECTED / PENDING

    anomaly = relationship("BPMNAnomaly", back_populates="root_causes")


# ---------------------------------------------------------------------------
# Audit Log
# ---------------------------------------------------------------------------

class BPMNAuditLog(Base):
    """Immutable audit trail for all AI decisions and user actions."""

    __tablename__ = "bpmn_audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("bpmn_tenants.id"), nullable=False, index=True)
    action = Column(String(50), nullable=False)
    actor = Column(String(100), nullable=True)    # username or "system"
    actor_role = Column(String(30), nullable=True)
    subject_type = Column(String(50), nullable=True)  # anomaly / instance / recommendation
    subject_id = Column(Integer, nullable=True)
    description = Column(Text, nullable=True)
    data_inputs = Column(JSON, nullable=True)      # inputs used by AI
    confidence = Column(Float, nullable=True)
    outcome = Column(String(100), nullable=True)
    occurred_at = Column(DateTime, default=datetime.utcnow, index=True)
    ip_address = Column(String(50), nullable=True)


# ---------------------------------------------------------------------------
# BPMN Alert
# ---------------------------------------------------------------------------

class BPMNAlert(Base):
    """Outbound notification record (Slack, email, etc.)."""

    __tablename__ = "bpmn_alerts"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("bpmn_tenants.id"), nullable=False, index=True)
    anomaly_id = Column(Integer, ForeignKey("bpmn_anomalies.id"), nullable=True, index=True)
    channel = Column(String(20), nullable=False, default="SLACK")  # SLACK / EMAIL
    recipient = Column(String(300), nullable=True)
    message = Column(Text, nullable=False)
    sent = Column(Boolean, default=False)
    sent_at = Column(DateTime, nullable=True)
    error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
