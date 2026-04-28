import React from 'react';
import { HealthScorecard } from './bpmnTypes';

interface Props {
  scorecard: HealthScorecard;
}

const Metric: React.FC<{ label: string; value: string | number; sub?: string; color?: string }> = ({
  label, value, sub, color = '#f1f5f9',
}) => (
  <div style={{
    background: '#1e293b',
    borderRadius: 10,
    padding: '18px 20px',
    flex: 1,
    minWidth: 130,
  }}>
    <div style={{ color: '#64748b', fontSize: '0.72rem', fontWeight: 600, textTransform: 'uppercase', marginBottom: 6 }}>
      {label}
    </div>
    <div style={{ color, fontSize: '1.8rem', fontWeight: 800, lineHeight: 1 }}>{value}</div>
    {sub && <div style={{ color: '#475569', fontSize: '0.75rem', marginTop: 4 }}>{sub}</div>}
  </div>
);

const ProcessHealthScorecard: React.FC<Props> = ({ scorecard }) => {
  const slaColor = scorecard.sla_compliance_pct >= 95
    ? '#4ade80'
    : scorecard.sla_compliance_pct >= 80
    ? '#facc15'
    : '#f87171';

  const anomalyColor = scorecard.open_anomalies === 0
    ? '#4ade80'
    : scorecard.critical_anomalies > 0
    ? '#f87171'
    : '#facc15';

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 14 }}>
        <h3 style={{ margin: 0, fontWeight: 700, fontSize: '1rem', color: '#f1f5f9' }}>
          Process Health Scorecard
        </h3>
        <span style={{ color: '#475569', fontSize: '0.72rem' }}>
          Updated {new Date(scorecard.last_updated).toLocaleTimeString()}
        </span>
      </div>

      <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
        <Metric label="Total Processes" value={scorecard.total_processes} />
        <Metric label="Running Now" value={scorecard.active_instances} color="#60a5fa" />
        <Metric label="Completed Today" value={scorecard.completed_today} color="#4ade80" />
        <Metric
          label="Failed Today"
          value={scorecard.failed_today}
          color={scorecard.failed_today > 0 ? '#f87171' : '#4ade80'}
        />
        <Metric
          label="Open Anomalies"
          value={scorecard.open_anomalies}
          sub={scorecard.critical_anomalies > 0 ? `${scorecard.critical_anomalies} critical` : undefined}
          color={anomalyColor}
        />
        <Metric
          label="Avg Cycle Time"
          value={`${scorecard.avg_cycle_time_minutes.toFixed(0)}m`}
          color="#a78bfa"
        />
        <Metric
          label="SLA Compliance"
          value={`${scorecard.sla_compliance_pct.toFixed(1)}%`}
          color={slaColor}
        />
      </div>
    </div>
  );
};

export default ProcessHealthScorecard;
