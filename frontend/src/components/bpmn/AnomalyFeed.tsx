import React, { useState } from 'react';
import { Anomaly, AnomalySeverity } from './bpmnTypes';
import { bpmnApi } from './bpmnApi';

interface Props {
  anomalies: Anomaly[];
  apiKey: string;
  canApprove: boolean;
  onAcknowledged: () => void;
}

const SEVERITY_COLOR: Record<AnomalySeverity, string> = {
  CRITICAL: '#f87171',
  HIGH: '#fb923c',
  MEDIUM: '#facc15',
  LOW: '#60a5fa',
};

const SEVERITY_BG: Record<AnomalySeverity, string> = {
  CRITICAL: '#450a0a',
  HIGH: '#431407',
  MEDIUM: '#422006',
  LOW: '#172554',
};

const AnomalyFeed: React.FC<Props> = ({ anomalies, apiKey, canApprove, onAcknowledged }) => {
  const [expanded, setExpanded] = useState<number | null>(null);
  const [analysing, setAnalysing] = useState<number | null>(null);
  const [ackLoading, setAckLoading] = useState<number | null>(null);
  const [analysisResults, setAnalysisResults] = useState<Record<number, Record<string, unknown>>>({});

  const handleExpand = (id: number) => setExpanded(expanded === id ? null : id);

  const handleAnalyse = async (anomalyId: number) => {
    setAnalysing(anomalyId);
    try {
      const result = await bpmnApi.analyseAnomaly(apiKey, anomalyId);
      setAnalysisResults(prev => ({ ...prev, [anomalyId]: result }));
    } catch {
      // ignore
    } finally {
      setAnalysing(null);
    }
  };

  const handleAcknowledge = async (anomalyId: number) => {
    setAckLoading(anomalyId);
    try {
      await bpmnApi.acknowledgeAnomaly(apiKey, anomalyId, 1, 'Acknowledged via dashboard');
      onAcknowledged();
    } catch {
      // ignore
    } finally {
      setAckLoading(null);
    }
  };

  if (anomalies.length === 0) {
    return (
      <div style={{ textAlign: 'center', padding: '32px', color: '#4ade80' }}>
        <div style={{ fontSize: '2rem', marginBottom: 8 }}>✅</div>
        <div style={{ fontWeight: 600 }}>No open anomalies</div>
      </div>
    );
  }

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
        <h3 style={{ margin: 0, fontWeight: 700, fontSize: '1rem', color: '#f1f5f9' }}>
          Anomaly Feed
        </h3>
        <span style={{ color: '#f87171', fontSize: '0.75rem', fontWeight: 600 }}>
          {anomalies.filter(a => a.status === 'OPEN').length} OPEN
        </span>
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
        {anomalies.map(anomaly => (
          <div
            key={anomaly.id}
            style={{
              background: expanded === anomaly.id ? SEVERITY_BG[anomaly.severity] : '#1e293b',
              border: `1px solid ${SEVERITY_COLOR[anomaly.severity]}44`,
              borderRadius: 10,
              overflow: 'hidden',
              transition: 'background 0.2s',
            }}
          >
            {/* Header row */}
            <div
              onClick={() => handleExpand(anomaly.id)}
              style={{ padding: '14px 16px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 12 }}
            >
              <span style={{
                background: SEVERITY_COLOR[anomaly.severity] + '22',
                color: SEVERITY_COLOR[anomaly.severity],
                borderRadius: 6,
                padding: '2px 10px',
                fontSize: '0.72rem',
                fontWeight: 700,
                flexShrink: 0,
              }}>
                {anomaly.severity}
              </span>
              <div style={{ flex: 1 }}>
                <div style={{ color: '#e2e8f0', fontWeight: 600, fontSize: '0.88rem' }}>
                  {anomaly.process_name} — {anomaly.anomaly_type.replace('_', ' ')}
                </div>
                <div style={{ color: '#64748b', fontSize: '0.75rem', marginTop: 2 }}>
                  Confidence {(anomaly.confidence * 100).toFixed(0)}% •{' '}
                  {anomaly.deviation_sigma != null && `${anomaly.deviation_sigma.toFixed(1)}σ deviation •`}{' '}
                  {new Date(anomaly.detected_at).toLocaleString()}
                </div>
              </div>
              <span style={{ color: '#475569', fontSize: '0.8rem' }}>
                {expanded === anomaly.id ? '▲' : '▼'}
              </span>
            </div>

            {/* Expanded detail */}
            {expanded === anomaly.id && (
              <div style={{ padding: '0 16px 16px' }}>
                <p style={{ color: '#94a3b8', fontSize: '0.83rem', margin: '0 0 12px' }}>
                  {anomaly.description}
                </p>

                {/* Root causes */}
                {anomaly.root_causes.length > 0 && (
                  <div style={{ marginBottom: 14 }}>
                    <div style={{ color: '#64748b', fontSize: '0.72rem', fontWeight: 600, marginBottom: 8 }}>
                      ROOT CAUSE HYPOTHESES
                    </div>
                    {anomaly.root_causes.map(rc => (
                      <div key={rc.rank} style={{
                        background: '#0f172a',
                        borderRadius: 6,
                        padding: '10px 12px',
                        marginBottom: 6,
                        display: 'flex',
                        alignItems: 'flex-start',
                        gap: 10,
                      }}>
                        <span style={{
                          background: '#1e3a5f',
                          color: '#60a5fa',
                          borderRadius: '50%',
                          width: 22,
                          height: 22,
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          fontWeight: 700,
                          fontSize: '0.75rem',
                          flexShrink: 0,
                        }}>
                          {rc.rank}
                        </span>
                        <div style={{ flex: 1 }}>
                          <div style={{ color: '#e2e8f0', fontSize: '0.82rem' }}>{rc.description}</div>
                          <div style={{ color: '#64748b', fontSize: '0.72rem', marginTop: 3 }}>
                            Confidence {(rc.confidence * 100).toFixed(0)}% · {rc.hypothesis_type}
                            {rc.review_outcome && ` · ${rc.review_outcome}`}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}

                {/* Analysis result */}
                {analysisResults[anomaly.id] && (
                  <div style={{ background: '#0f172a', borderRadius: 6, padding: '10px 12px', marginBottom: 12 }}>
                    <div style={{ color: '#a78bfa', fontSize: '0.75rem', fontWeight: 600, marginBottom: 6 }}>
                      FRESH ANALYSIS
                    </div>
                    <pre style={{ color: '#94a3b8', fontSize: '0.72rem', margin: 0, whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>
                      {JSON.stringify(analysisResults[anomaly.id], null, 2)}
                    </pre>
                  </div>
                )}

                {/* Actions */}
                <div style={{ display: 'flex', gap: 8 }}>
                  <button
                    onClick={() => handleAnalyse(anomaly.id)}
                    disabled={analysing === anomaly.id}
                    style={{
                      padding: '7px 14px',
                      background: '#1e3a5f',
                      border: 'none',
                      borderRadius: 6,
                      color: '#60a5fa',
                      fontSize: '0.8rem',
                      cursor: analysing === anomaly.id ? 'not-allowed' : 'pointer',
                      fontWeight: 600,
                    }}
                  >
                    {analysing === anomaly.id ? 'Analysing…' : '🔍 Re-Analyse'}
                  </button>

                  {canApprove && anomaly.status === 'OPEN' && (
                    <button
                      onClick={() => handleAcknowledge(anomaly.id)}
                      disabled={ackLoading === anomaly.id}
                      style={{
                        padding: '7px 14px',
                        background: '#14532d',
                        border: 'none',
                        borderRadius: 6,
                        color: '#4ade80',
                        fontSize: '0.8rem',
                        cursor: ackLoading === anomaly.id ? 'not-allowed' : 'pointer',
                        fontWeight: 600,
                      }}
                    >
                      {ackLoading === anomaly.id ? 'Acknowledging…' : '✅ Acknowledge'}
                    </button>
                  )}
                </div>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};

export default AnomalyFeed;
