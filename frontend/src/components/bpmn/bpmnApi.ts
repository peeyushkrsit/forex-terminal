// API service layer for the BPMN Dashboard
import axios from 'axios';
import {
  CurrentUser,
  HealthScorecard,
  ProcessDefinition,
  ProcessInstance,
  Anomaly,
  AuditLog,
  NLQResponse,
} from './bpmnTypes';

const BASE = '/api/v1/bpmn';

function headers(apiKey: string): Record<string, string> {
  return { 'X-API-Key': apiKey };
}

export const bpmnApi = {
  // Auth
  async login(apiKey: string): Promise<CurrentUser> {
    const { data } = await axios.get<CurrentUser>(`${BASE}/me`, {
      headers: headers(apiKey),
    });
    return data;
  },

  // Scorecard
  async getScorecard(apiKey: string): Promise<HealthScorecard> {
    const { data } = await axios.get<HealthScorecard>(`${BASE}/scorecard`, {
      headers: headers(apiKey),
    });
    return data;
  },

  // Processes
  async listProcesses(apiKey: string): Promise<ProcessDefinition[]> {
    const { data } = await axios.get<ProcessDefinition[]>(`${BASE}/processes`, {
      headers: headers(apiKey),
    });
    return data;
  },

  async getProcess(apiKey: string, processId: number): Promise<ProcessDefinition> {
    const { data } = await axios.get<ProcessDefinition>(`${BASE}/processes/${processId}`, {
      headers: headers(apiKey),
    });
    return data;
  },

  async getProcessAnomalies(apiKey: string, processId: number): Promise<Anomaly[]> {
    const { data } = await axios.get<Anomaly[]>(
      `${BASE}/processes/${processId}/anomalies`,
      { headers: headers(apiKey) }
    );
    return data;
  },

  // Instances
  async listInstances(
    apiKey: string,
    params?: { process_id?: number; status?: string; limit?: number }
  ): Promise<ProcessInstance[]> {
    const { data } = await axios.get<ProcessInstance[]>(`${BASE}/instances`, {
      headers: headers(apiKey),
      params,
    });
    return data;
  },

  async getInstance(apiKey: string, instanceId: number): Promise<ProcessInstance> {
    const { data } = await axios.get<ProcessInstance>(`${BASE}/instances/${instanceId}`, {
      headers: headers(apiKey),
    });
    return data;
  },

  // Anomalies
  async listAnomalies(
    apiKey: string,
    params?: { status?: string; severity?: string; limit?: number }
  ): Promise<Anomaly[]> {
    const { data } = await axios.get<Anomaly[]>(`${BASE}/anomalies`, {
      headers: headers(apiKey),
      params,
    });
    return data;
  },

  async acknowledgeAnomaly(
    apiKey: string,
    anomalyId: number,
    hypothesisRank = 1,
    notes = ''
  ): Promise<{ message: string }> {
    const { data } = await axios.post<{ message: string }>(
      `${BASE}/anomalies/${anomalyId}/acknowledge`,
      { hypothesis_rank: hypothesisRank, notes },
      { headers: headers(apiKey) }
    );
    return data;
  },

  async analyseAnomaly(apiKey: string, anomalyId: number): Promise<Record<string, unknown>> {
    const { data } = await axios.post<Record<string, unknown>>(
      `${BASE}/anomalies/${anomalyId}/analyse`,
      {},
      { headers: headers(apiKey) }
    );
    return data;
  },

  // NLQ
  async nlq(apiKey: string, question: string): Promise<NLQResponse> {
    const { data } = await axios.post<NLQResponse>(
      `${BASE}/nlq`,
      { question },
      { headers: headers(apiKey) }
    );
    return data;
  },

  // Audit
  async listAuditLogs(
    apiKey: string,
    params?: { limit?: number; action?: string }
  ): Promise<AuditLog[]> {
    const { data } = await axios.get<AuditLog[]>(`${BASE}/audit`, {
      headers: headers(apiKey),
      params,
    });
    return data;
  },
};
