import React, { useEffect, useState } from 'react';
import { useApi } from '../hooks/useApi';
import { useWebSocket } from '../hooks/useWebSocket';
import { api, Quote } from '../services/api';

const WS_URL = process.env.REACT_APP_WS_URL || 'ws://localhost:8000/ws/quotes';

const PAIR_FLAGS: Record<string, string> = {
  'EUR/USD': '🇪🇺🇺🇸', 'GBP/USD': '🇬🇧🇺🇸', 'USD/JPY': '🇺🇸🇯🇵',
  'AUD/USD': '🇦🇺🇺🇸', 'USD/CAD': '🇺🇸🇨🇦', 'USD/CHF': '🇺🇸🇨🇭',
  'NZD/USD': '🇳🇿🇺🇸', 'EUR/GBP': '🇪🇺🇬🇧',
};

function priceColor(current: number, prev: number): string {
  if (current > prev) return 'price-up';
  if (current < prev) return 'price-down';
  return 'price-flat';
}

interface QuoteCardProps { quote: Quote; prevMid?: number; }

const QuoteCard: React.FC<QuoteCardProps> = ({ quote, prevMid }) => {
  const change = prevMid ? ((quote.mid - prevMid) / prevMid) * 100 : 0;
  const colorClass = prevMid ? priceColor(quote.mid, prevMid) : 'price-flat';

  return (
    <div className="card" style={{ minWidth: 180 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
        <span style={{ fontWeight: 700, fontSize: '0.95rem' }}>
          {PAIR_FLAGS[quote.pair] ?? ''} {quote.pair}
        </span>
        <span className={`badge ${change >= 0 ? 'badge-positive' : 'badge-negative'}`}>
          {change >= 0 ? '▲' : '▼'} {Math.abs(change).toFixed(4)}%
        </span>
      </div>
      <div className={`${colorClass}`} style={{ fontSize: '1.35rem', fontWeight: 800, letterSpacing: 1 }}>
        {quote.mid.toFixed(5)}
      </div>
      <div style={{ display: 'flex', gap: 12, marginTop: 6, fontSize: '0.78rem', color: '#94a3b8' }}>
        <span>B: {quote.bid.toFixed(5)}</span>
        <span>A: {quote.ask.toFixed(5)}</span>
      </div>
      <div style={{ display: 'flex', gap: 12, marginTop: 4, fontSize: '0.75rem', color: '#64748b' }}>
        <span>H: {quote.high.toFixed(5)}</span>
        <span>L: {quote.low.toFixed(5)}</span>
      </div>
    </div>
  );
};

const Dashboard: React.FC = () => {
  const { data: initialQuotes, loading } = useApi(() => api.getQuotes(), []);
  const [quotes, setQuotes] = useState<Quote[]>([]);
  const [prevQuotes, setPrevQuotes] = useState<Record<string, number>>({});
  const [sentiment, setSentiment] = useState<string>('neutral');

  const { isConnected } = useWebSocket(WS_URL, {
    onMessage: (msg: unknown) => {
      const payload = msg as { type?: string; data?: Quote[] };
      if (payload.type === 'quotes' && Array.isArray(payload.data)) {
        setQuotes(prev => {
          const next: Record<string, number> = {};
          prev.forEach(q => { next[q.pair] = q.mid; });
          setPrevQuotes(next);
          return payload.data as Quote[];
        });
      }
    },
  });

  useEffect(() => {
    if (initialQuotes) setQuotes(initialQuotes);
  }, [initialQuotes]);

  // Derive overall market sentiment from quote movements
  useEffect(() => {
    if (!quotes.length) return;
    const ups = quotes.filter(q => (prevQuotes[q.pair] ?? q.mid) <= q.mid).length;
    const ratio = ups / quotes.length;
    setSentiment(ratio > 0.6 ? 'bullish' : ratio < 0.4 ? 'bearish' : 'neutral');
  }, [quotes, prevQuotes]);

  const sentimentColor = sentiment === 'bullish' ? '#4ade80' : sentiment === 'bearish' ? '#f87171' : '#94a3b8';

  return (
    <div>
      {/* Header row */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 20 }}>
        <h2 style={{ fontSize: '1.3rem', fontWeight: 700 }}>Market Dashboard</h2>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <div
            style={{ width: 10, height: 10, borderRadius: '50%', backgroundColor: isConnected ? '#4ade80' : '#f87171' }}
          />
          <span style={{ fontSize: '0.8rem', color: '#94a3b8' }}>{isConnected ? 'Live' : 'Offline'}</span>
          <span style={{ padding: '3px 10px', borderRadius: 8, backgroundColor: '#1e293b', fontSize: '0.82rem', color: sentimentColor, fontWeight: 600 }}>
            Market: {sentiment.toUpperCase()}
          </span>
        </div>
      </div>

      {loading ? (
        <div style={{ padding: 40, textAlign: 'center' }}><div className="spinner" /></div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))', gap: 12 }}>
          {quotes.map(q => (
            <QuoteCard key={q.pair} quote={q} prevMid={prevQuotes[q.pair]} />
          ))}
        </div>
      )}

      {/* Summary stats */}
      {quotes.length > 0 && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 12, marginTop: 20 }}>
          {[
            { label: 'Pairs Tracked', value: quotes.length },
            { label: 'Rising', value: quotes.filter(q => (prevQuotes[q.pair] ?? q.mid) < q.mid).length },
            { label: 'Falling', value: quotes.filter(q => (prevQuotes[q.pair] ?? q.mid) > q.mid).length },
          ].map(stat => (
            <div key={stat.label} className="card" style={{ textAlign: 'center' }}>
              <div style={{ fontSize: '1.6rem', fontWeight: 800 }}>{stat.value}</div>
              <div style={{ fontSize: '0.8rem', color: '#94a3b8', marginTop: 4 }}>{stat.label}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default Dashboard;
