import React, { useState, useEffect, useCallback } from 'react';
import BPMNAuth from './BPMNAuth';
import ProcessHealthScorecard from './ProcessHealthScorecard';
import InstanceList from './InstanceList';
import AnomalyFeed from './AnomalyFeed';
import NLQueryInterface from './NLQueryInterface';
import AuditTrail from './AuditTrail';
import { bpmnApi } from './bpmnApi';
import {
  CurrentUser,
  HealthScorecard,
  ProcessInstance,
  Anomaly,
  AuditLog,
  ProcessDefinition,
} from './bpmnTypes';

type DashboardTab = 'scorecard' | 'instances' | 'anomalies' | 'nlq' | 'audit';

const TABS: { id: DashboardTab; label: string; icon: string }[] = [
  { id: 'scorecard', label: 'Overview', icon: '📊' },
  { id: 'instances', label: 'Instances', icon: '🔄' },
  { id: 'anomalies', label: 'Anomalies', icon: '⚠️' },
  { id: 'nlq', label: 'Ask AI', icon: '💬' },
  { id: 'audit', label: 'Audit Trail', icon: '📋' },
];

const ROLE_LABEL: Record<string, string> = {
  VP_OPERATIONS: 'VP Operations',
  PROCESS_ENGINEER: 'Process Engineer',
  BUSINESS_ANALYST: 'Business Analyst',
  ADMIN: 'Admin',
};

const BPMNDashboard: React.FC = () => {
  const [user, setUser] = useState<CurrentUser | null>(null);
  const [apiKey, setApiKey] = useState('');
  const [activeTab, setActiveTab] = useState<DashboardTab>('scorecard');

  const [scorecard, setScorecard] = useState<HealthScorecard | null>(null);
  const [instances, setInstances] = useState<ProcessInstance[]>([]);
  const [anomalies, setAnomalies] = useState<Anomaly[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLog[]>([]);
  const [processes, setProcesses] = useState<ProcessDefinition[]>([]);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const loadData = useCallback(async (key: string) => {
    setLoading(true);
    setError('');
    try {
      const [sc, inst, anoms, logs, procs] = await Promise.all([
        bpmnApi.getScorecard(key),
        bpmnApi.listInstances(key, { limit: 50 }),
        bpmnApi.listAnomalies(key, { limit: 20 }),
        bpmnApi.listAuditLogs(key, { limit: 50 }),
        bpmnApi.listProcesses(key),
      ]);
      setScorecard(sc);
      setInstances(inst);
      setAnomalies(anoms);
      setAuditLogs(logs);
      setProcesses(procs);
    } catch (e) {
      setError('Failed to load dashboard data. Please refresh.');
    } finally {
      setLoading(false);
    }
  }, []);

  const handleLogin = async (loggedInUser: CurrentUser, key: string) => {
    setUser(loggedInUser);
    setApiKey(key);
    await loadData(key);
  };

  // Auto-refresh every 30 seconds
  useEffect(() => {
    if (!apiKey) return;
    const interval = setInterval(() => {
      bpmnApi.getScorecard(apiKey).then(setScorecard).catch(() => {});
      bpmnApi.listAnomalies(apiKey, { limit: 20 }).then(setAnomalies).catch(() => {});
    }, 30_000);
    return () => clearInterval(interval);
  }, [apiKey]);

  const handleLogout = () => {
    setUser(null);
    setApiKey('');
    setScorecard(null);
    setInstances([]);
    setAnomalies([]);
    setAuditLogs([]);
    setProcesses([]);
  };

  if (!user) {
    return <BPMNAuth onLogin={handleLogin} />;
  }

  const canViewDetail = user.role === 'PROCESS_ENGINEER' || user.role === 'ADMIN';
  const canApprove = user.role !== 'BUSINESS_ANALYST';

  return (
    <div>
      {/* Dashboard header */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        marginBottom: 20,
        flexWrap: 'wrap',
        gap: 12,
      }}>
        <div>
          <h2 style={{ margin: 0, color: '#f1f5f9', fontWeight: 800, fontSize: '1.3rem' }}>
            ⚙️ Business Process Dashboard
          </h2>
          <p style={{ margin: '4px 0 0', color: '#475569', fontSize: '0.8rem' }}>
            {user.tenant_name} · {ROLE_LABEL[user.role] || user.role} · {user.username}
          </p>
        </div>
        <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
          <button
            onClick={() => loadData(apiKey)}
            disabled={loading}
            style={{
              padding: '7px 14px',
              background: '#1e293b',
              border: '1px solid #334155',
              borderRadius: 8,
              color: '#94a3b8',
              cursor: loading ? 'not-allowed' : 'pointer',
              fontSize: '0.8rem',
            }}
          >
            {loading ? 'Refreshing…' : '↻ Refresh'}
          </button>
          <button
            onClick={handleLogout}
            style={{
              padding: '7px 14px',
              background: '#1e293b',
              border: '1px solid #334155',
              borderRadius: 8,
              color: '#f87171',
              cursor: 'pointer',
              fontSize: '0.8rem',
            }}
          >
            Sign Out
          </button>
        </div>
      </div>

      {error && (
        <div style={{
          background: '#450a0a',
          border: '1px solid #f87171',
          borderRadius: 8,
          padding: '10px 16px',
          color: '#f87171',
          fontSize: '0.85rem',
          marginBottom: 16,
        }}>
          {error}
        </div>
      )}

      {/* Open anomaly banner */}
      {scorecard && scorecard.open_anomalies > 0 && (
        <div style={{
          background: scorecard.critical_anomalies > 0 ? '#450a0a' : '#422006',
          border: `1px solid ${scorecard.critical_anomalies > 0 ? '#f87171' : '#fb923c'}`,
          borderRadius: 8,
          padding: '10px 16px',
          color: scorecard.critical_anomalies > 0 ? '#f87171' : '#fb923c',
          fontSize: '0.85rem',
          marginBottom: 16,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
        }}>
          <span>
            ⚠️ {scorecard.open_anomalies} open anomaly{scorecard.open_anomalies > 1 ? 'ies' : ''}
            {scorecard.critical_anomalies > 0 && ` (${scorecard.critical_anomalies} critical)`}
          </span>
          <button
            onClick={() => setActiveTab('anomalies')}
            style={{
              background: 'none',
              border: '1px solid currentColor',
              borderRadius: 6,
              color: 'inherit',
              cursor: 'pointer',
              padding: '3px 10px',
              fontSize: '0.75rem',
            }}
          >
            View →
          </button>
        </div>
      )}

      {/* Tab bar */}
      <div style={{
        display: 'flex',
        gap: 4,
        borderBottom: '1px solid #1e293b',
        marginBottom: 20,
      }}>
        {TABS.map(tab => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            style={{
              padding: '10px 16px',
              background: 'none',
              border: 'none',
              borderBottom: activeTab === tab.id ? '2px solid #3b82f6' : '2px solid transparent',
              color: activeTab === tab.id ? '#60a5fa' : '#64748b',
              cursor: 'pointer',
              fontSize: '0.85rem',
              fontWeight: activeTab === tab.id ? 700 : 400,
              display: 'flex',
              alignItems: 'center',
              gap: 6,
            }}
          >
            <span>{tab.icon}</span>
            {tab.label}
            {tab.id === 'anomalies' && scorecard && scorecard.open_anomalies > 0 && (
              <span style={{
                background: '#f87171',
                color: '#fff',
                borderRadius: '50%',
                width: 18,
                height: 18,
                display: 'inline-flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontSize: '0.65rem',
                fontWeight: 700,
              }}>
                {scorecard.open_anomalies}
              </span>
            )}
          </button>
        ))}
      </div>

      {/* Tab content */}
      <div style={{ background: '#0f172a', borderRadius: 12, padding: 24 }}>
        {loading && !scorecard ? (
          <div style={{ textAlign: 'center', padding: '40px', color: '#475569' }}>
            Loading dashboard data…
          </div>
        ) : (
          <>
            {activeTab === 'scorecard' && scorecard && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 28 }}>
                <ProcessHealthScorecard scorecard={scorecard} />

                {/* Process list */}
                {processes.length > 0 && (
                  <div>
                    <h3 style={{ margin: '0 0 12px', fontWeight: 700, fontSize: '1rem', color: '#f1f5f9' }}>
                      Monitored Processes
                    </h3>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                      {processes.map(p => (
                        <div key={p.id} style={{
                          background: '#1e293b',
                          borderRadius: 8,
                          padding: '12px 16px',
                          display: 'flex',
                          alignItems: 'center',
                          gap: 16,
                        }}>
                          <div style={{ flex: 1 }}>
                            <div style={{ color: '#e2e8f0', fontWeight: 600, fontSize: '0.88rem' }}>{p.name}</div>
                            <div style={{ color: '#64748b', fontSize: '0.75rem', marginTop: 2 }}>
                              {p.source_system} · v{p.version}
                              {p.sla_hours && ` · SLA: ${p.sla_hours}h`}
                            </div>
                          </div>
                          {p.baseline && (
                            <div style={{ textAlign: 'right' }}>
                              <div style={{ color: '#94a3b8', fontSize: '0.75rem' }}>
                                Baseline: {p.baseline.mean.toFixed(0)}m ± {p.baseline.std_dev.toFixed(0)}m
                              </div>
                              <div style={{ color: '#475569', fontSize: '0.7rem' }}>
                                p95: {p.baseline.p95?.toFixed(0) ?? '—'}m
                              </div>
                            </div>
                          )}
                          <span style={{
                            background: p.status === 'ACTIVE' ? '#14532d' : '#1e293b',
                            color: p.status === 'ACTIVE' ? '#4ade80' : '#64748b',
                            borderRadius: 4,
                            padding: '2px 8px',
                            fontSize: '0.72rem',
                            fontWeight: 600,
                          }}>
                            {p.status}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}

            {activeTab === 'instances' && (
              <InstanceList
                instances={instances}
                apiKey={apiKey}
                canViewDetail={canViewDetail}
              />
            )}

            {activeTab === 'anomalies' && (
              <AnomalyFeed
                anomalies={anomalies}
                apiKey={apiKey}
                canApprove={canApprove}
                onAcknowledged={() => loadData(apiKey)}
              />
            )}

            {activeTab === 'nlq' && (
              <NLQueryInterface apiKey={apiKey} />
            )}

            {activeTab === 'audit' && (
              <AuditTrail logs={auditLogs} />
            )}
          </>
        )}
      </div>
    </div>
  );
};

export default BPMNDashboard;
