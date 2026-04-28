import React from 'react';
import { AuditLog } from './bpmnTypes';

interface Props {
  logs: AuditLog[];
}

const ACTION_COLORS: Record<string, string> = {
  ANOMALY_DETECTED: '#f87171',
  ROOT_CAUSE_PROPOSED: '#a78bfa',
  RECOMMENDATION_MADE: '#60a5fa',
  RECOMMENDATION_APPROVED: '#4ade80',
  RECOMMENDATION_REJECTED: '#fb923c',
  ALERT_SENT: '#facc15',
  USER_LOGIN: '#94a3b8',
  NLQ_QUERY: '#38bdf8',
  BASELINE_UPDATED: '#f59e0b',
  CONFIG_CHANGED: '#f59e0b',
};

const AuditTrail: React.FC<Props> = ({ logs }) => (
  <div>
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
      <h3 style={{ margin: 0, fontWeight: 700, fontSize: '1rem', color: '#f1f5f9' }}>
        Audit Trail
      </h3>
      <span style={{ color: '#475569', fontSize: '0.72rem' }}>
        Immutable · {logs.length} entries
      </span>
    </div>

    {logs.length === 0 && (
      <div style={{ color: '#475569', textAlign: 'center', padding: '20px' }}>No audit logs yet.</div>
    )}

    <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
      {logs.map(log => (
        <div
          key={log.id}
          style={{
            background: '#1e293b',
            borderRadius: 8,
            padding: '10px 14px',
            display: 'flex',
            alignItems: 'flex-start',
            gap: 12,
          }}
        >
          {/* Action badge */}
          <span style={{
            background: (ACTION_COLORS[log.action] || '#64748b') + '22',
            color: ACTION_COLORS[log.action] || '#64748b',
            borderRadius: 4,
            padding: '2px 8px',
            fontSize: '0.68rem',
            fontWeight: 700,
            whiteSpace: 'nowrap',
            flexShrink: 0,
            marginTop: 2,
          }}>
            {log.action.replace(/_/g, ' ')}
          </span>

          <div style={{ flex: 1, minWidth: 0 }}>
            <div style={{ color: '#e2e8f0', fontSize: '0.82rem', lineHeight: 1.4 }}>
              {log.description || '—'}
            </div>
            <div style={{ color: '#475569', fontSize: '0.72rem', marginTop: 3 }}>
              {log.actor && <span style={{ marginRight: 8 }}>👤 {log.actor}</span>}
              {log.actor_role && <span style={{ marginRight: 8 }}>{log.actor_role.replace(/_/g, ' ')}</span>}
              {log.confidence != null && <span style={{ marginRight: 8 }}>Conf: {(log.confidence * 100).toFixed(0)}%</span>}
              {log.outcome && <span style={{ color: log.outcome === 'SUCCESS' ? '#4ade80' : '#94a3b8' }}>{log.outcome}</span>}
            </div>
          </div>

          <div style={{ color: '#334155', fontSize: '0.7rem', whiteSpace: 'nowrap', flexShrink: 0 }}>
            {new Date(log.occurred_at).toLocaleString()}
          </div>
        </div>
      ))}
    </div>
  </div>
);

export default AuditTrail;
