import React from 'react';
import { useApi } from '../hooks/useApi';
import { api, TradeStats } from '../services/api';

function StatCard({ label, value, color = '#f1f5f9', sub = '' }: {
  label: string; value: string | number; color?: string; sub?: string;
}) {
  return (
    <div className="card" style={{ textAlign: 'center' }}>
      <div style={{ fontSize: '1.5rem', fontWeight: 800, color }}>{value}</div>
      <div style={{ fontSize: '0.78rem', color: '#94a3b8', marginTop: 4 }}>{label}</div>
      {sub && <div style={{ fontSize: '0.7rem', color: '#64748b', marginTop: 2 }}>{sub}</div>}
    </div>
  );
}

function meter(value: number, max: number, color: string) {
  const pct = Math.min(100, (value / max) * 100);
  return (
    <div style={{ height: 6, background: '#0f172a', borderRadius: 3, overflow: 'hidden', marginTop: 4 }}>
      <div style={{ height: '100%', width: `${pct}%`, background: color, borderRadius: 3, transition: 'width 0.4s' }} />
    </div>
  );
}

const Analytics: React.FC = () => {
  const { data: stats, loading, refetch } = useApi<TradeStats>(() => api.getStatistics(), []);
  const { data: tradeData } = useApi(() => api.getTrades(), []);

  const recentTrades = tradeData?.trades?.slice(0, 10) ?? [];

  if (loading) return <div style={{ padding: 40, textAlign: 'center' }}><div className="spinner" /></div>;
  if (!stats) return <div className="card" style={{ textAlign: 'center', color: '#64748b', padding: 40 }}>No statistics available. Open some trades first.</div>;

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 16 }}>
        <h2 style={{ fontSize: '1.3rem', fontWeight: 700 }}>Trade Analytics</h2>
        <button className="btn btn-secondary" onClick={refetch}>Refresh</button>
      </div>

      {/* Key metrics */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(150px, 1fr))', gap: 10, marginBottom: 20 }}>
        <StatCard label="Total Trades" value={stats.total_trades} />
        <StatCard label="Win Rate" value={`${stats.win_rate}%`} color={stats.win_rate >= 50 ? '#4ade80' : '#f87171'} />
        <StatCard label="Total PnL" value={`$${stats.total_pnl.toFixed(2)}`} color={stats.total_pnl >= 0 ? '#4ade80' : '#f87171'} />
        <StatCard label="Profit Factor" value={stats.profit_factor === Infinity ? '∞' : stats.profit_factor.toFixed(2)} color={stats.profit_factor >= 1.5 ? '#4ade80' : '#f87171'} />
        <StatCard label="Sharpe Ratio" value={stats.sharpe_ratio.toFixed(3)} color={stats.sharpe_ratio >= 1 ? '#4ade80' : '#94a3b8'} />
        <StatCard label="Max Drawdown" value={`${stats.max_drawdown_pct.toFixed(1)}%`} color={stats.max_drawdown_pct <= 10 ? '#4ade80' : '#f87171'} />
      </div>

      {/* Win/Loss meters */}
      <div className="card" style={{ marginBottom: 16 }}>
        <div style={{ fontWeight: 600, marginBottom: 12 }}>Win / Loss Breakdown</div>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.82rem', color: '#94a3b8' }}>
              <span>Winning Trades</span><span style={{ color: '#4ade80' }}>{stats.winning_trades}</span>
            </div>
            {meter(stats.winning_trades, stats.total_trades || 1, '#4ade80')}
          </div>
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.82rem', color: '#94a3b8' }}>
              <span>Losing Trades</span><span style={{ color: '#f87171' }}>{stats.losing_trades}</span>
            </div>
            {meter(stats.losing_trades, stats.total_trades || 1, '#f87171')}
          </div>
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.82rem', color: '#94a3b8' }}>
              <span>Avg Win</span><span style={{ color: '#4ade80' }}>${stats.avg_win.toFixed(2)}</span>
            </div>
          </div>
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.82rem', color: '#94a3b8' }}>
              <span>Avg Loss</span><span style={{ color: '#f87171' }}>${stats.avg_loss.toFixed(2)}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Recent trades table */}
      {recentTrades.length > 0 && (
        <div className="card">
          <div style={{ fontWeight: 600, marginBottom: 12 }}>Recent Trades</div>
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.8rem' }}>
              <thead>
                <tr style={{ color: '#64748b', borderBottom: '1px solid #334155' }}>
                  {['ID', 'Pair', 'Dir', 'Entry', 'Exit', 'Lots', 'PnL', 'Status'].map(h => (
                    <th key={h} style={{ padding: '6px 8px', textAlign: 'left', fontWeight: 600 }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {recentTrades.map(t => (
                  <tr key={t.id} style={{ borderBottom: '1px solid #1e293b' }}>
                    <td style={{ padding: '6px 8px', color: '#64748b' }}>{t.id}</td>
                    <td style={{ padding: '6px 8px', fontWeight: 600 }}>{t.pair}</td>
                    <td style={{ padding: '6px 8px', color: t.direction === 'BUY' ? '#4ade80' : '#f87171', fontWeight: 600 }}>{t.direction}</td>
                    <td style={{ padding: '6px 8px' }}>{t.entry_price.toFixed(5)}</td>
                    <td style={{ padding: '6px 8px' }}>{t.exit_price?.toFixed(5) ?? '—'}</td>
                    <td style={{ padding: '6px 8px' }}>{t.lot_size}</td>
                    <td style={{ padding: '6px 8px', color: t.pnl >= 0 ? '#4ade80' : '#f87171', fontWeight: 600 }}>${t.pnl.toFixed(2)}</td>
                    <td style={{ padding: '6px 8px' }}>
                      <span className={`badge ${t.status === 'OPEN' ? 'badge-positive' : 'badge-neutral'}`}>{t.status}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};

export default Analytics;
