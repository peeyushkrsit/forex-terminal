import React, { useState } from 'react';
import { bpmnApi } from './bpmnApi';
import { CurrentUser } from './bpmnTypes';

const DEMO_KEYS = [
  { label: 'Priya (VP Operations)', key: 'priya-demo-key-2026', role: 'VP_OPERATIONS' },
  { label: 'Marcus (Process Engineer)', key: 'marcus-demo-key-2026', role: 'PROCESS_ENGINEER' },
  { label: 'Elena (Business Analyst)', key: 'elena-demo-key-2026', role: 'BUSINESS_ANALYST' },
];

const ROLE_DESCRIPTIONS: Record<string, string> = {
  VP_OPERATIONS: 'Executive dashboard view • Approve recommendations • SLA monitoring',
  PROCESS_ENGINEER: 'Full developer detail • Event logs • Baseline configuration',
  BUSINESS_ANALYST: 'Simplified process view • NLQ chat • Anomaly notifications',
};

interface Props {
  onLogin: (user: CurrentUser, apiKey: string) => void;
}

const BPMNAuth: React.FC<Props> = ({ onLogin }) => {
  const [apiKey, setApiKey] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleLogin = async (key?: string) => {
    const k = key || apiKey;
    if (!k.trim()) {
      setError('Please enter an API key');
      return;
    }
    setLoading(true);
    setError('');
    try {
      const user = await bpmnApi.login(k.trim());
      onLogin(user, k.trim());
    } catch {
      setError('Invalid API key. Try one of the demo keys below.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
      minHeight: '70vh',
      padding: 24,
    }}>
      <div style={{
        background: '#1e293b',
        borderRadius: 12,
        padding: '40px 48px',
        maxWidth: 520,
        width: '100%',
        boxShadow: '0 8px 32px rgba(0,0,0,0.4)',
      }}>
        <div style={{ textAlign: 'center', marginBottom: 32 }}>
          <div style={{ fontSize: '2.5rem', marginBottom: 8 }}>⚙️</div>
          <h2 style={{ margin: 0, color: '#f1f5f9', fontWeight: 800 }}>BPMN Dashboard</h2>
          <p style={{ color: '#94a3b8', marginTop: 8, fontSize: '0.9rem' }}>
            Business Process Observability Platform
          </p>
        </div>

        {/* API Key input */}
        <div style={{ marginBottom: 16 }}>
          <label style={{ display: 'block', color: '#94a3b8', fontSize: '0.8rem', marginBottom: 6 }}>
            API KEY
          </label>
          <input
            type="text"
            value={apiKey}
            onChange={e => setApiKey(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && handleLogin()}
            placeholder="Enter your API key…"
            style={{
              width: '100%',
              padding: '10px 12px',
              background: '#0f172a',
              border: '1px solid #334155',
              borderRadius: 8,
              color: '#f1f5f9',
              fontSize: '0.9rem',
              outline: 'none',
              boxSizing: 'border-box',
            }}
          />
        </div>

        {error && (
          <p style={{ color: '#f87171', fontSize: '0.8rem', marginBottom: 12 }}>{error}</p>
        )}

        <button
          onClick={() => handleLogin()}
          disabled={loading}
          style={{
            width: '100%',
            padding: '11px',
            background: '#3b82f6',
            border: 'none',
            borderRadius: 8,
            color: '#fff',
            fontWeight: 700,
            fontSize: '0.95rem',
            cursor: loading ? 'not-allowed' : 'pointer',
            opacity: loading ? 0.7 : 1,
            marginBottom: 24,
          }}
        >
          {loading ? 'Signing in…' : 'Sign In'}
        </button>

        <div style={{ borderTop: '1px solid #334155', paddingTop: 20 }}>
          <p style={{ color: '#64748b', fontSize: '0.75rem', marginBottom: 12, textAlign: 'center' }}>
            DEMO ACCOUNTS
          </p>
          {DEMO_KEYS.map(demo => (
            <button
              key={demo.key}
              onClick={() => handleLogin(demo.key)}
              style={{
                display: 'block',
                width: '100%',
                textAlign: 'left',
                padding: '10px 14px',
                marginBottom: 8,
                background: '#0f172a',
                border: '1px solid #1e3a5f',
                borderRadius: 8,
                color: '#cbd5e1',
                cursor: 'pointer',
              }}
            >
              <div style={{ fontWeight: 600, fontSize: '0.85rem' }}>{demo.label}</div>
              <div style={{ color: '#64748b', fontSize: '0.75rem', marginTop: 2 }}>
                {ROLE_DESCRIPTIONS[demo.role]}
              </div>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
};

export default BPMNAuth;
