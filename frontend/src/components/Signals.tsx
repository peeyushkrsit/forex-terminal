import React, { useState } from 'react';
import { useApi } from '../hooks/useApi';
import { api } from '../services/api';

// Demo multi-timeframe close price series
const DEMO_CLOSES: Record<string, number[]> = {
  M15: Array.from({ length: 50 }, (_, i) => 1.085 + Math.sin(i * 0.3) * 0.001 + i * 0.00001),
  H1:  Array.from({ length: 50 }, (_, i) => 1.085 + Math.sin(i * 0.2) * 0.002 + i * 0.00002),
  H4:  Array.from({ length: 50 }, (_, i) => 1.085 + Math.sin(i * 0.1) * 0.003 + i * 0.00003),
  D1:  Array.from({ length: 50 }, (_, i) => 1.085 + Math.sin(i * 0.05) * 0.005 + i * 0.00005),
};

const PAIRS = ['EUR/USD', 'GBP/USD', 'USD/JPY', 'AUD/USD', 'USD/CAD', 'USD/CHF', 'NZD/USD', 'EUR/GBP'];

const directionColor = (d: string) =>
  d === 'BUY' ? '#4ade80' : d === 'SELL' ? '#f87171' : '#94a3b8';

const Signals: React.FC = () => {
  const [selectedPair, setSelectedPair] = useState('EUR/USD');

  const { data: signal, loading, refetch } = useApi(
    () => api.getMTFSignals(DEMO_CLOSES),
    [],
  );

  const timeframes = signal ? Object.entries(signal.timeframe_details) : [];

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 16 }}>
        <h2 style={{ fontSize: '1.3rem', fontWeight: 700 }}>Trading Signals</h2>
        <div style={{ display: 'flex', gap: 8 }}>
          <select
            value={selectedPair}
            onChange={e => setSelectedPair(e.target.value)}
            style={{ background: '#1e293b', color: '#f1f5f9', border: '1px solid #334155', borderRadius: 8, padding: '6px 12px', fontSize: '0.875rem' }}
          >
            {PAIRS.map(p => <option key={p} value={p}>{p}</option>)}
          </select>
          <button className="btn btn-primary" onClick={refetch}>Refresh</button>
        </div>
      </div>

      {loading ? (
        <div style={{ padding: 40, textAlign: 'center' }}><div className="spinner" /></div>
      ) : signal ? (
        <>
          {/* Main signal card */}
          <div className="card" style={{ textAlign: 'center', marginBottom: 16, padding: '2rem' }}>
            <div style={{ fontSize: '0.85rem', color: '#94a3b8', marginBottom: 8 }}>MTF Confluence Signal – {selectedPair}</div>
            <div style={{ fontSize: '3rem', fontWeight: 900, color: directionColor(signal.direction), lineHeight: 1.1 }}>
              {signal.direction}
            </div>
            <div style={{ marginTop: 12 }}>
              <div style={{ fontSize: '0.8rem', color: '#64748b', marginBottom: 4 }}>Confidence</div>
              <div style={{ height: 8, background: '#0f172a', borderRadius: 4, overflow: 'hidden' }}>
                <div style={{
                  height: '100%',
                  width: `${Math.round(signal.confidence * 100)}%`,
                  background: directionColor(signal.direction),
                  borderRadius: 4,
                  transition: 'width 0.4s ease',
                }} />
              </div>
              <div style={{ fontSize: '0.9rem', fontWeight: 700, marginTop: 4, color: directionColor(signal.direction) }}>
                {Math.round(signal.confidence * 100)}%
              </div>
            </div>
            <div style={{ marginTop: 10, fontSize: '0.8rem', color: '#64748b' }}>
              Score: {signal.signal_score.toFixed(4)}
            </div>
          </div>

          {/* Per-timeframe breakdown */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))', gap: 10 }}>
            {timeframes.map(([tf, detail]) => {
              const sig = detail.signal;
              const dir = sig > 0.1 ? 'BUY' : sig < -0.1 ? 'SELL' : 'NEUTRAL';
              return (
                <div key={tf} className="card">
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8 }}>
                    <span style={{ fontWeight: 700 }}>{tf}</span>
                    <span className="badge" style={{ backgroundColor: '#0f172a', color: directionColor(dir) }}>{dir}</span>
                  </div>
                  <div style={{ fontSize: '0.78rem', color: '#94a3b8', display: 'flex', flexDirection: 'column', gap: 2 }}>
                    {detail.rsi !== null && <span>RSI: {detail.rsi.toFixed(1)}</span>}
                    {detail.macd !== null && <span>MACD: {detail.macd.toFixed(5)}</span>}
                    <span>Signal: {sig.toFixed(4)}</span>
                  </div>
                </div>
              );
            })}
          </div>
        </>
      ) : (
        <div className="card" style={{ textAlign: 'center', color: '#64748b', padding: 40 }}>
          Failed to load signals. Check backend connection.
        </div>
      )}
    </div>
  );
};

export default Signals;
