import React, { useState } from 'react';
import './App.css';
import Dashboard from './components/Dashboard';
import Charts from './components/Charts';
import Signals from './components/Signals';
import Analytics from './components/Analytics';
import EconomicCalendar from './components/EconomicCalendar';
import NewsPanel from './components/NewsPanel';
import BPMNDashboard from './components/bpmn/BPMNDashboard';

type Tab = 'dashboard' | 'charts' | 'signals' | 'analytics' | 'calendar' | 'news' | 'bpmn';

const TABS: { id: Tab; label: string; icon: string }[] = [
  { id: 'dashboard', label: 'Dashboard', icon: '📊' },
  { id: 'charts',    label: 'Charts',    icon: '📈' },
  { id: 'signals',   label: 'Signals',   icon: '🎯' },
  { id: 'analytics', label: 'Analytics', icon: '📉' },
  { id: 'calendar',  label: 'Calendar',  icon: '📅' },
  { id: 'news',      label: 'News',      icon: '📰' },
  { id: 'bpmn',      label: 'BPMN',      icon: '⚙️' },
];

const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<Tab>('dashboard');

  return (
    <div style={{ minHeight: '100vh', backgroundColor: '#0f172a', color: '#f1f5f9' }}>
      {/* Top navigation */}
      <header style={{
        backgroundColor: '#0f172a',
        borderBottom: '1px solid #1e293b',
        padding: '12px 20px',
        position: 'sticky',
        top: 0,
        zIndex: 100,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <span style={{ fontSize: '1.4rem' }}>💹</span>
          <span style={{ fontWeight: 800, fontSize: '1.1rem', letterSpacing: '-0.5px' }}>Forex Terminal</span>
        </div>

        {/* Tab bar */}
        <div className="tab-bar" style={{ flex: 1, maxWidth: 700, margin: '0 20px' }}>
          {TABS.map(tab => (
            <button
              key={tab.id}
              className={`tab-btn ${activeTab === tab.id ? 'active' : ''}`}
              onClick={() => setActiveTab(tab.id)}
            >
              <span style={{ marginRight: 4 }}>{tab.icon}</span>
              {tab.label}
            </button>
          ))}
        </div>

        <div style={{ fontSize: '0.75rem', color: '#475569', whiteSpace: 'nowrap' }}>
          {new Date().toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' })}
        </div>
      </header>

      {/* Main content */}
      <main style={{ maxWidth: 1400, margin: '0 auto', padding: '20px 16px' }}>
        {activeTab === 'dashboard' && <Dashboard />}
        {activeTab === 'charts'    && <Charts />}
        {activeTab === 'signals'   && <Signals />}
        {activeTab === 'analytics' && <Analytics />}
        {activeTab === 'calendar'  && <EconomicCalendar />}
        {activeTab === 'news'      && <NewsPanel />}
        {activeTab === 'bpmn'      && <BPMNDashboard />}
      </main>

      {/* Footer */}
      <footer style={{
        textAlign: 'center',
        padding: '16px',
        borderTop: '1px solid #1e293b',
        color: '#475569',
        fontSize: '0.75rem',
        marginTop: 40,
      }}>
        Forex Terminal v1.0.0 &bull; Real-time FX analytics powered by FastAPI + React
      </footer>
    </div>
  );
};

export default App;
