import React, { useState } from 'react';
import { useApi } from '../hooks/useApi';
import { api, NewsArticle } from '../services/api';

const CURRENCIES = ['', 'USD', 'EUR', 'GBP', 'JPY', 'AUD', 'CAD', 'CHF', 'NZD'];

const sentimentClass = (s: string | null) => {
  if (s === 'positive') return 'badge-positive';
  if (s === 'negative') return 'badge-negative';
  return 'badge-neutral';
};

const sentimentLabel = (s: string | null) => {
  if (s === 'positive') return '▲ Bullish';
  if (s === 'negative') return '▼ Bearish';
  return '● Neutral';
};

const NewsPanel: React.FC = () => {
  const [currency, setCurrency] = useState('');

  const { data: articles, loading, error, refetch } = useApi<NewsArticle[]>(
    () => api.getNews(currency || undefined),
    [currency],
  );

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 16 }}>
        <h2 style={{ fontSize: '1.3rem', fontWeight: 700 }}>Financial News</h2>
        <div style={{ display: 'flex', gap: 8 }}>
          <select
            value={currency}
            onChange={e => setCurrency(e.target.value)}
            style={{ background: '#1e293b', color: '#f1f5f9', border: '1px solid #334155', borderRadius: 8, padding: '6px 12px', fontSize: '0.875rem' }}
          >
            <option value="">All Currencies</option>
            {CURRENCIES.slice(1).map(c => <option key={c} value={c}>{c}</option>)}
          </select>
          <button className="btn btn-secondary" onClick={refetch} style={{ fontSize: '0.75rem' }}>↻</button>
        </div>
      </div>

      {loading && <div style={{ padding: 40, textAlign: 'center' }}><div className="spinner" /></div>}
      {error && <div className="card" style={{ color: '#f87171', textAlign: 'center', padding: 16 }}>{error}</div>}

      <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
        {(articles ?? []).map((article, idx) => (
          <div key={idx} className="card" style={{ display: 'flex', gap: 12, alignItems: 'flex-start' }}>
            {/* Sentiment badge */}
            <span
              className={`badge ${sentimentClass(article.sentiment)}`}
              style={{ minWidth: 80, justifyContent: 'center', marginTop: 2, flexShrink: 0 }}
            >
              {sentimentLabel(article.sentiment)}
            </span>

            {/* Article info */}
            <div style={{ flex: 1 }}>
              <a
                href={article.url}
                target="_blank"
                rel="noopener noreferrer"
                style={{ color: '#f1f5f9', fontWeight: 600, fontSize: '0.9rem', textDecoration: 'none', lineHeight: 1.3 }}
              >
                {article.title}
              </a>
              {article.description && (
                <div style={{ fontSize: '0.78rem', color: '#94a3b8', marginTop: 4, lineHeight: 1.4 }}>
                  {article.description.slice(0, 140)}{article.description.length > 140 ? '…' : ''}
                </div>
              )}
              <div style={{ display: 'flex', gap: 12, marginTop: 6, fontSize: '0.72rem', color: '#64748b' }}>
                <span>{article.source}</span>
                {article.currency && <span>• {article.currency}</span>}
                <span>• {new Date(article.published_at).toLocaleString()}</span>
                {article.sentiment_score !== 0 && (
                  <span>• Score: {article.sentiment_score.toFixed(2)}</span>
                )}
              </div>
            </div>
          </div>
        ))}
        {!loading && (articles ?? []).length === 0 && (
          <div className="card" style={{ textAlign: 'center', color: '#64748b', padding: 40 }}>
            No articles found. Check your API key configuration.
          </div>
        )}
      </div>
    </div>
  );
};

export default NewsPanel;
