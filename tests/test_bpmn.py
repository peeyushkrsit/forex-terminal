"""
Unit and integration tests for the BPMN Business Process Dashboard.
"""

import pytest
from unittest.mock import patch, MagicMock
from typing import List


# ---------------------------------------------------------------------------
# Anomaly Detector Tests
# ---------------------------------------------------------------------------

class TestStatisticalDetector:
    """Tests for the statistical anomaly detector."""

    def setup_method(self):
        from backend.bpmn.anomaly_detector import StatisticalDetector
        self.detector = StatisticalDetector(sigma_threshold=2.5)

    def test_compute_baseline_basic(self):
        values = [10.0, 12.0, 11.0, 10.5, 11.5, 10.8, 12.2, 11.1]
        baseline = self.detector.compute_baseline(values)
        assert baseline.mean > 0
        assert baseline.std_dev > 0
        assert baseline.sample_count == len(values)
        assert baseline.p50 > 0
        assert baseline.p95 >= baseline.p50

    def test_compute_baseline_too_few_samples(self):
        values = [10.0, 12.0]
        baseline = self.detector.compute_baseline(values)
        # Falls back to default values
        assert baseline.sample_count == 2

    def test_detect_normal(self):
        values = [10.0] * 50
        baseline = self.detector.compute_baseline(values + [11.0, 9.0])
        result = self.detector.detect(10.5, baseline)
        # Near the mean → not anomalous
        assert not result.is_anomaly

    def test_detect_anomaly(self):
        # Build baseline from tight cluster, then test far outlier
        values = [10.0, 10.1, 9.9, 10.0, 10.2, 9.8, 10.1, 10.0, 9.9, 10.0]
        baseline = self.detector.compute_baseline(values)
        # 50.0 should be very far from 10.0 baseline
        result = self.detector.detect(50.0, baseline)
        assert result.is_anomaly
        assert result.confidence > 0.7
        assert result.deviation_sigma is not None
        assert result.deviation_sigma > 2.5

    def test_detect_zero_variance_baseline(self):
        baseline_val = 10.0
        from backend.bpmn.anomaly_detector import BaselineStats
        baseline = BaselineStats(mean=baseline_val, std_dev=0.0)
        result = self.detector.detect(10.0, baseline)
        assert not result.is_anomaly

        result2 = self.detector.detect(12.0, baseline)
        assert result2.is_anomaly
        assert result2.confidence == 1.0

    def test_severity_levels(self):
        from backend.bpmn.anomaly_detector import _severity_from_sigma
        assert _severity_from_sigma(1.0) == "LOW"
        assert _severity_from_sigma(2.6) == "MEDIUM"
        assert _severity_from_sigma(3.5) == "HIGH"
        assert _severity_from_sigma(4.5) == "CRITICAL"


class TestIsolationForestDetector:
    """Tests for the Isolation Forest detector."""

    def setup_method(self):
        from backend.bpmn.anomaly_detector import IsolationForestDetector
        self.detector = IsolationForestDetector(contamination=0.1, n_estimators=50)

    def test_not_fitted_returns_no_anomaly(self):
        result = self.detector.detect([1.0, 2.0, 3.0])
        assert not result.is_anomaly
        assert result.confidence == 0.0
        assert "not fitted" in result.description.lower()

    def test_fit_requires_min_samples(self):
        # Less than 10 samples → model won't fit
        self.detector.fit([[1.0, 2.0]] * 5)
        assert not self.detector._is_fitted

    def test_fit_and_detect(self):
        # Train on tight cluster
        normal_data = [[10.0 + i * 0.1, 5.0 + i * 0.05] for i in range(30)]
        self.detector.fit(normal_data)
        assert self.detector._is_fitted

        # Normal point should not be anomaly
        result_normal = self.detector.detect([10.15, 5.075])
        # Extreme outlier
        result_outlier = self.detector.detect([100.0, 0.001])
        assert result_outlier.isolation_score is not None
        # Outlier should have lower (more negative) score than normal
        assert result_outlier.isolation_score < (result_normal.isolation_score or 0)


class TestCombinedAnomalyDetector:
    """Tests for the combined AnomalyDetector."""

    def setup_method(self):
        from backend.bpmn.anomaly_detector import AnomalyDetector
        self.detector = AnomalyDetector()

    def test_detect_cycle_time_normal(self):
        from backend.bpmn.anomaly_detector import BaselineStats
        baseline = BaselineStats(mean=60.0, std_dev=5.0, p50=60.0, p95=70.0)
        result = self.detector.detect_cycle_time(62.0, baseline)
        assert not result.is_anomaly

    def test_detect_cycle_time_anomaly(self):
        from backend.bpmn.anomaly_detector import BaselineStats
        baseline = BaselineStats(mean=60.0, std_dev=5.0, p50=60.0, p95=70.0)
        result = self.detector.detect_cycle_time(200.0, baseline)
        assert result.is_anomaly
        assert result.severity in ("HIGH", "CRITICAL")

    def test_build_baseline_from_instances(self):
        cycle_times = [60.0, 65.0, 58.0, 62.0, 61.0, 63.0, 59.0, 64.0, 60.5, 61.5]
        baseline = self.detector.build_baseline_from_instances(cycle_times)
        assert abs(baseline.mean - 61.4) < 2.0
        assert baseline.std_dev > 0


# ---------------------------------------------------------------------------
# Root Cause Engine Tests
# ---------------------------------------------------------------------------

class TestRootCauseEngine:
    """Tests for the root cause analysis engine."""

    def setup_method(self):
        from backend.bpmn.root_cause import RootCauseEngine
        self.engine = RootCauseEngine()

    def test_api_latency_hypothesis(self):
        report = self.engine.analyse(
            anomaly_id=1,
            process_name="Invoice Approval",
            anomaly_description="cycle time 3σ above baseline",
            event_descriptions=["Manager Sign-Off timeout api external latency"],
        )
        assert len(report.hypotheses) > 0
        top = report.top_hypothesis
        assert top is not None
        assert top.hypothesis_type == "EXTERNAL_API"
        assert top.confidence > 0.8

    def test_resource_hypothesis(self):
        report = self.engine.analyse(
            anomaly_id=2,
            process_name="Loan Origination",
            anomaly_description="throughput dropped",
            event_descriptions=["queue backlog resource overload cpu"],
        )
        assert any(h.hypothesis_type == "RESOURCE" for h in report.hypotheses)

    def test_no_match_returns_unknown(self):
        report = self.engine.analyse(
            anomaly_id=3,
            process_name="Some Process",
            anomaly_description="something odd happened",
            event_descriptions=["xyz abc def"],
        )
        assert len(report.hypotheses) > 0
        assert report.hypotheses[0].hypothesis_type == "UNKNOWN"

    def test_top_three_hypotheses_max(self):
        """Should return at most 3 hypotheses."""
        report = self.engine.analyse(
            anomaly_id=4,
            process_name="Complex Process",
            anomaly_description="api timeout resource backlog data error policy approval deploy",
            event_descriptions=["api resource cpu memory data missing policy approval deploy upgrade"],
        )
        assert len(report.hypotheses) <= 3

    def test_hypotheses_ranked_by_confidence(self):
        report = self.engine.analyse(
            anomaly_id=5,
            process_name="Test",
            anomaly_description="api timeout resource backlog",
            event_descriptions=["api timeout external", "cpu resource backlog"],
        )
        confidences = [h.confidence for h in report.hypotheses]
        assert confidences == sorted(confidences, reverse=True)


# ---------------------------------------------------------------------------
# NLQ Engine Tests
# ---------------------------------------------------------------------------

class TestNLQEngine:
    """Tests for the natural language query engine."""

    def setup_method(self):
        from backend.bpmn.nlq import NLQEngine
        self.engine = NLQEngine()

    def test_classify_slow_approvals(self):
        intent = self.engine.classify("Why are approvals slower?")
        assert intent.intent == "slow_approvals"

    def test_classify_bottlenecks(self):
        intent = self.engine.classify("Show me the top bottlenecks")
        assert intent.intent == "top_bottlenecks"

    def test_classify_errors(self):
        intent = self.engine.classify("How many errors happened?")
        assert intent.intent == "error_summary"

    def test_classify_sla(self):
        intent = self.engine.classify("What is the SLA compliance rate?")
        assert intent.intent == "sla_status"

    def test_classify_anomalies(self):
        intent = self.engine.classify("Show me all anomalies")
        assert intent.intent == "anomaly_list"

    def test_classify_unknown(self):
        intent = self.engine.classify("Tell me a joke")
        assert intent.intent == "general_help"

    def test_answer_slow_approvals(self):
        context = {
            "avg_cycle_time": 95.0,
            "baseline_cycle_time": 60.0,
            "top_root_cause": "External API latency",
            "root_cause_confidence": 0.89,
        }
        response = self.engine.answer("Why are approvals slower?", context)
        assert response.intent == "slow_approvals"
        assert "95" in response.narrative or "58" in response.narrative  # deviation or avg
        assert response.confidence > 0
        assert len(response.cited_facts) > 0

    def test_answer_general_help(self):
        response = self.engine.answer("What time is it?", {})
        assert response.intent == "general_help"
        assert len(response.narrative) > 0


# ---------------------------------------------------------------------------
# RBAC Tests
# ---------------------------------------------------------------------------

class TestCurrentUser:
    """Tests for the CurrentUser RBAC helper."""

    def _make_user(self, role):
        from backend.bpmn.rbac import CurrentUser
        return CurrentUser(username="test", role=role, tenant_id=1, tenant_name="test-corp")

    def test_process_engineer_can_view_detail(self):
        user = self._make_user("PROCESS_ENGINEER")
        assert user.can_view_developer_detail()

    def test_business_analyst_cannot_view_detail(self):
        user = self._make_user("BUSINESS_ANALYST")
        assert not user.can_view_developer_detail()

    def test_vp_can_approve(self):
        user = self._make_user("VP_OPERATIONS")
        assert user.can_approve_recommendations()

    def test_analyst_cannot_approve(self):
        # BUSINESS_ANALYST is not in the can_approve_recommendations list
        user = self._make_user("BUSINESS_ANALYST")
        # Business Analyst should NOT be able to approve recommendations per RBAC
        assert not user.can_approve_recommendations()

    def test_admin_is_admin(self):
        user = self._make_user("ADMIN")
        assert user.is_admin()
        assert user.can_manage_config()

    def test_to_dict(self):
        user = self._make_user("VP_OPERATIONS")
        d = user.to_dict()
        assert d["username"] == "test"
        assert d["role"] == "VP_OPERATIONS"
        assert d["tenant_id"] == 1


# ---------------------------------------------------------------------------
# Notification Tests
# ---------------------------------------------------------------------------

class TestSlackNotifications:
    """Tests for the Slack notification service."""

    def test_build_message_structure(self):
        from backend.bpmn.notifications import _build_anomaly_message
        msg = _build_anomaly_message(
            process_name="Invoice Approval",
            anomaly_type="CYCLE_TIME",
            severity="HIGH",
            confidence=0.89,
            description="Cycle time 3σ above baseline",
            process_key="invoice-approval",
        )
        assert msg["text"] is not None
        assert "blocks" in msg
        assert len(msg["blocks"]) > 0

    @pytest.mark.asyncio
    async def test_send_without_webhook_returns_false(self):
        from backend.bpmn.notifications import send_anomaly_alert
        result = await send_anomaly_alert(
            process_name="Test",
            anomaly_type="CYCLE_TIME",
            severity="HIGH",
            confidence=0.85,
            description="Test alert",
            webhook_url="",  # empty → skip
        )
        assert result is False


# ---------------------------------------------------------------------------
# API Integration Tests (using TestClient)
# ---------------------------------------------------------------------------

class TestBPMNAPI:
    """Integration tests for the BPMN REST API."""

    @pytest.fixture(autouse=True)
    def setup_client(self):
        from fastapi.testclient import TestClient
        from backend.main import app
        self.client = TestClient(app)
        self.headers = {"X-API-Key": "priya-demo-key-2026"}

    def test_me_endpoint(self):
        resp = self.client.get("/api/v1/bpmn/me", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["username"] == "priya"
        assert data["role"] == "VP_OPERATIONS"

    def test_me_no_key(self):
        resp = self.client.get("/api/v1/bpmn/me")
        assert resp.status_code == 401

    def test_me_invalid_key(self):
        resp = self.client.get("/api/v1/bpmn/me", headers={"X-API-Key": "bad-key"})
        assert resp.status_code == 401

    def test_scorecard(self):
        resp = self.client.get("/api/v1/bpmn/scorecard", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "total_processes" in data
        assert "open_anomalies" in data
        assert "sla_compliance_pct" in data

    def test_list_processes(self):
        resp = self.client.get("/api/v1/bpmn/processes", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) > 0
        assert "process_key" in data[0]

    def test_list_instances(self):
        resp = self.client.get("/api/v1/bpmn/instances", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)

    def test_list_anomalies(self):
        resp = self.client.get("/api/v1/bpmn/anomalies", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)

    def test_nlq_slow_approvals(self):
        resp = self.client.post(
            "/api/v1/bpmn/nlq",
            json={"question": "Why are approvals slower?"},
            headers=self.headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["intent"] == "slow_approvals"
        assert len(data["narrative"]) > 0

    def test_nlq_general_help(self):
        resp = self.client.post(
            "/api/v1/bpmn/nlq",
            json={"question": "Hello!"},
            headers=self.headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["intent"] == "general_help"

    def test_audit_trail(self):
        resp = self.client.get("/api/v1/bpmn/audit", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)

    def test_process_not_found(self):
        resp = self.client.get("/api/v1/bpmn/processes/999999", headers=self.headers)
        assert resp.status_code == 404

    def test_instance_not_found(self):
        resp = self.client.get("/api/v1/bpmn/instances/999999", headers=self.headers)
        assert resp.status_code == 404

    def test_baseline_override_forbidden_for_analyst(self):
        resp = self.client.post(
            "/api/v1/bpmn/processes/1/baseline",
            headers={"X-API-Key": "elena-demo-key-2026"},
            params={"mean": 60.0, "std_dev": 5.0},
        )
        assert resp.status_code == 403

    def test_baseline_override_allowed_for_engineer(self):
        # First get a valid process id
        procs_resp = self.client.get("/api/v1/bpmn/processes", headers={"X-API-Key": "marcus-demo-key-2026"})
        assert procs_resp.status_code == 200
        procs = procs_resp.json()
        if not procs:
            pytest.skip("No processes available")

        pid = procs[0]["id"]
        resp = self.client.post(
            f"/api/v1/bpmn/processes/{pid}/baseline",
            headers={"X-API-Key": "marcus-demo-key-2026"},
            params={"mean": 65.0, "std_dev": 8.0},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["mean"] == 65.0

    def test_marcus_sees_developer_detail(self):
        inst_resp = self.client.get("/api/v1/bpmn/instances", headers={"X-API-Key": "marcus-demo-key-2026"})
        instances = inst_resp.json()
        if not instances:
            pytest.skip("No instances available")

        pid = instances[0]["id"]
        resp = self.client.get(
            f"/api/v1/bpmn/instances/{pid}",
            headers={"X-API-Key": "marcus-demo-key-2026"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "events" in data

    def test_elena_sees_simplified_events(self):
        inst_resp = self.client.get("/api/v1/bpmn/instances", headers={"X-API-Key": "elena-demo-key-2026"})
        instances = inst_resp.json()
        if not instances:
            pytest.skip("No instances available")

        pid = instances[0]["id"]
        resp = self.client.get(
            f"/api/v1/bpmn/instances/{pid}",
            headers={"X-API-Key": "elena-demo-key-2026"},
        )
        assert resp.status_code == 200
        data = resp.json()
        # Events should be present but without developer-level activity_id
        if data.get("events"):
            assert "activity_id" not in data["events"][0]
