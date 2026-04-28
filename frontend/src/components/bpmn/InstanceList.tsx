import React, { useState } from 'react';
import { ProcessInstance } from './bpmnTypes';
import { bpmnApi } from './bpmnApi';

interface Props {
  instances: ProcessInstance[];
  apiKey: string;
  canViewDetail: boolean;
}

const STATUS_COLORS: Record<string, string> = {
  RUNNING: '#60a5fa',
  COMPLETED: '#4ade80',
  FAILED: '#f87171',
  SUSPENDED: '#facc15',
};

const InstanceList: React.FC<Props> = ({ instances, apiKey, canViewDetail }) => {
  const [selected, setSelected] = useState<ProcessInstance | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);

  const handleRowClick = async (inst: ProcessInstance) => {
    if (!canViewDetail) return;
    setDetailLoading(true);
    try {
      const detail = await bpmnApi.getInstance(apiKey, inst.id);
      setSelected(detail);
    } catch {
      setSelected(inst);
    } finally {
      setDetailLoading(false);
    }
  };

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
        <h3 style={{ margin: 0, fontWeight: 700, fontSize: '1rem', color: '#f1f5f9' }}>
          Process Instances
        </h3>
        <span style={{ color: '#475569', fontSize: '0.75rem' }}>{instances.length} shown</span>
      </div>

      <div style={{ overflowX: 'auto' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.82rem' }}>
          <thead>
            <tr style={{ borderBottom: '1px solid #1e293b' }}>
              {['Process', 'Business Key', 'Status', 'Cycle Time', 'Assignee', 'Started'].map(h => (
                <th key={h} style={{ textAlign: 'left', padding: '8px 10px', color: '#64748b', fontWeight: 600, whiteSpace: 'nowrap' }}>
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {instances.map(inst => (
              <tr
                key={inst.id}
                onClick={() => handleRowClick(inst)}
                style={{
                  borderBottom: '1px solid #0f172a',
                  cursor: canViewDetail ? 'pointer' : 'default',
                  background: selected?.id === inst.id ? '#1e3a5f' : 'transparent',
                }}
                onMouseEnter={e => { if (canViewDetail) (e.currentTarget as HTMLTableRowElement).style.background = '#1e293b'; }}
                onMouseLeave={e => { (e.currentTarget as HTMLTableRowElement).style.background = selected?.id === inst.id ? '#1e3a5f' : 'transparent'; }}
              >
                <td style={{ padding: '8px 10px', color: '#e2e8f0' }}>{inst.process_name}</td>
                <td style={{ padding: '8px 10px', color: '#94a3b8' }}>{inst.business_key || '—'}</td>
                <td style={{ padding: '8px 10px' }}>
                  <span style={{
                    background: STATUS_COLORS[inst.status] + '22',
                    color: STATUS_COLORS[inst.status],
                    borderRadius: 4,
                    padding: '2px 8px',
                    fontWeight: 600,
                    fontSize: '0.75rem',
                  }}>
                    {inst.status}
                  </span>
                </td>
                <td style={{ padding: '8px 10px', color: '#94a3b8' }}>
                  {inst.cycle_time_minutes != null ? `${inst.cycle_time_minutes.toFixed(0)}m` : '—'}
                </td>
                <td style={{ padding: '8px 10px', color: '#94a3b8' }}>{inst.assignee || '—'}</td>
                <td style={{ padding: '8px 10px', color: '#64748b', whiteSpace: 'nowrap' }}>
                  {inst.started_at ? new Date(inst.started_at).toLocaleString() : '—'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Drill-down panel */}
      {selected && (
        <div style={{
          marginTop: 16,
          background: '#1e293b',
          borderRadius: 10,
          padding: 20,
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
            <h4 style={{ margin: 0, color: '#f1f5f9' }}>
              Instance Detail: {selected.instance_key.slice(0, 16)}…
            </h4>
            <button
              onClick={() => setSelected(null)}
              style={{ background: 'none', border: 'none', color: '#64748b', cursor: 'pointer', fontSize: '1.2rem' }}
            >
              ✕
            </button>
          </div>

          <div style={{ display: 'flex', gap: 24, marginBottom: 16, flexWrap: 'wrap' }}>
            {[
              ['Process', selected.process_name],
              ['Business Key', selected.business_key || '—'],
              ['Status', selected.status],
              ['Cycle Time', selected.cycle_time_minutes != null ? `${selected.cycle_time_minutes.toFixed(1)} min` : '—'],
              ['Assignee', selected.assignee || '—'],
            ].map(([l, v]) => (
              <div key={l} style={{ flex: '0 0 auto' }}>
                <div style={{ color: '#64748b', fontSize: '0.72rem', fontWeight: 600 }}>{l}</div>
                <div style={{ color: '#e2e8f0', fontSize: '0.85rem', marginTop: 2 }}>{v}</div>
              </div>
            ))}
          </div>

          {selected.events && selected.events.length > 0 && (
            <>
              <div style={{ color: '#64748b', fontSize: '0.75rem', fontWeight: 600, marginBottom: 8 }}>
                PROCESS STEPS
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                {selected.events.map((ev, idx) => (
                  <div key={idx} style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: 12,
                    padding: '6px 10px',
                    background: '#0f172a',
                    borderRadius: 6,
                    fontSize: '0.8rem',
                  }}>
                    <span style={{
                      width: 8, height: 8, borderRadius: '50%',
                      background: ev.event_type === 'FAIL' ? '#f87171' : '#4ade80',
                      flexShrink: 0,
                    }} />
                    <span style={{ color: '#e2e8f0', flex: 1 }}>{ev.activity_name || ev.event_type}</span>
                    <span style={{ color: '#64748b' }}>
                      {ev.duration_ms != null ? `${(ev.duration_ms / 1000).toFixed(1)}s` : ''}
                    </span>
                  </div>
                ))}
              </div>
            </>
          )}

          {detailLoading && <p style={{ color: '#64748b', fontSize: '0.8rem' }}>Loading detail…</p>}
        </div>
      )}
    </div>
  );
};

export default InstanceList;
