// TypeScript types for the BPMN Business Process Dashboard

export interface CurrentUser {
  username: string;
  role: string;
  tenant_id: number;
  tenant_name: string;
}

export type UserRole =
  | 'VP_OPERATIONS'
  | 'PROCESS_ENGINEER'
  | 'BUSINESS_ANALYST'
  | 'ADMIN';

export interface HealthScorecard {
  total_processes: number;
  active_instances: number;
  completed_today: number;
  failed_today: number;
  open_anomalies: number;
  critical_anomalies: number;
  avg_cycle_time_minutes: number;
  sla_compliance_pct: number;
  last_updated: string;
}

export interface ProcessDefinition {
  id: number;
  process_key: string;
  name: string;
  version: number;
  source_system: string;
  status: string;
  sla_hours: number | null;
  created_at: string;
  baseline?: BaselineMetric;
}

export interface BaselineMetric {
  mean: number;
  std_dev: number;
  p50: number | null;
  p95: number | null;
  p99: number | null;
  sample_count: number;
  computed_at: string | null;
}

export interface ProcessInstance {
  id: number;
  instance_key: string;
  process_definition_id: number;
  process_name: string;
  status: 'RUNNING' | 'COMPLETED' | 'FAILED' | 'SUSPENDED';
  current_step: string | null;
  started_at: string;
  completed_at: string | null;
  cycle_time_minutes: number | null;
  assignee: string | null;
  business_key: string | null;
  events?: ProcessEvent[];
}

export interface ProcessEvent {
  id?: number;
  event_type: string;
  activity_id?: string;
  activity_name: string | null;
  duration_ms: number | null;
  occurred_at: string;
  error_message?: string | null;
}

export type AnomalySeverity = 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW';
export type AnomalyStatus = 'OPEN' | 'ACKNOWLEDGED' | 'RESOLVED';

export interface RootCauseHypothesis {
  rank: number;
  description: string;
  confidence: number;
  hypothesis_type: string;
  evidence: Record<string, unknown>[];
  review_outcome?: string | null;
}

export interface Anomaly {
  id: number;
  process_key: string;
  process_name: string;
  anomaly_type: string;
  severity: AnomalySeverity;
  status: AnomalyStatus;
  confidence: number;
  deviation_sigma: number | null;
  isolation_score: number | null;
  description: string;
  detected_at: string;
  root_causes: RootCauseHypothesis[];
}

export interface AuditLog {
  id: number;
  action: string;
  actor: string | null;
  actor_role: string | null;
  subject_type: string | null;
  subject_id: number | null;
  description: string | null;
  confidence: number | null;
  outcome: string | null;
  occurred_at: string;
}

export interface NLQResponse {
  intent: string;
  narrative: string;
  data: Record<string, unknown>;
  confidence: number;
  cited_facts: string[];
  suggestion: string | null;
}
