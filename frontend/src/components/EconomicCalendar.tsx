import React, { useState } from 'react';
import { useApi } from '../hooks/useApi';
import { api, EconomicEvent } from '../services/api';

const IMPACT_CLASS: Record<string, string> = {
  HIGH: 'badge-high',
  MEDIUM: 'badge-medium',
  LOW: 'badge-low',
};

const EconomicCalendar: React.FC = () => {
  const [filter, setFilter] = useState<'ALL' | 'HIGH' | 'MEDIUM' | 'LOW'>('ALL');

  const { data: events, loading, error, refetch } = useApi<EconomicEvent[]>(
    () => api.getCalendar(),
    [],
  );

  const filtered = (events ?? []).filter(e => filter === 'ALL' || e.impact === filter);

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 16 }}>
        <h2 style={{ fontSize: '1.3rem', fontWeight: 700 }}>Economic Calendar</h2>
        <div style={{ display: 'flex', gap: 8 }}>
          {(['ALL', 'HIGH', 'MEDIUM', 'LOW'] as const).map(f => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`btn ${filter === f ? 'btn-primary' : 'btn-secondary'}`}
              style={{ fontSize: '0.75rem', padding: '4px 10px' }}
            >
              {f}
            </button>
          ))}
          <button className="btn btn-secondary" onClick={refetch} style={{ fontSize: '0.75rem' }}>↻</button>
        </div>
      </div>

      {loading && <div style={{ padding: 40, textAlign: 'center' }}><div className="spinner" /></div>}
      {error && <div className="card" style={{ color: '#f87171', textAlign: 'center' }}>{error}</div>}

      {!loading && filtered.length === 0 && (
        <div className="card" style={{ textAlign: 'center', color: '#64748b', padding: 40 }}>
          No events found for the selected filter.
        </div>
      )}

      <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
        {filtered.map((event, idx) => (
          <div key={idx} className="card" style={{ display: 'flex', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
            {/* Impact badge */}
            <span className={`badge ${IMPACT_CLASS[event.impact]}`} style={{ minWidth: 60, justifyContent: 'center' }}>
              {event.impact}
            </span>

            {/* Event info */}
            <div style={{ flex: 1, minWidth: 200 }}>
              <div style={{ fontWeight: 600, fontSize: '0.9rem' }}>{event.title}</div>
              <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: 2 }}>
                {event.currency} &bull; {new Date(event.event_time).toLocaleString()}
              </div>
            </div>

            {/* Forecast / Previous / Actual */}
            <div style={{ display: 'flex', gap: 16, fontSize: '0.8rem' }}>
              <div style={{ textAlign: 'center' }}>
                <div style={{ color: '#64748b', fontSize: '0.7rem' }}>Forecast</div>
                <div>{event.forecast || '—'}</div>
              </div>
              <div style={{ textAlign: 'center' }}>
                <div style={{ color: '#64748b', fontSize: '0.7rem' }}>Previous</div>
                <div>{event.previous || '—'}</div>
              </div>
              <div style={{ textAlign: 'center' }}>
                <div style={{ color: '#64748b', fontSize: '0.7rem' }}>Actual</div>
                <div style={{ fontWeight: 700, color: event.actual ? '#4ade80' : '#64748b' }}>
                  {event.actual || 'Pending'}
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default EconomicCalendar;
