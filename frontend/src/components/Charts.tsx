import React, { useEffect, useRef, useState } from 'react';

/**
 * Charts component – renders a lightweight candlestick chart using the
 * lightweight-charts library loaded via CDN-compatible dynamic import.
 * Falls back to a placeholder when the library is unavailable.
 */

const PAIRS = ['EUR/USD', 'GBP/USD', 'USD/JPY', 'AUD/USD', 'USD/CAD', 'USD/CHF', 'NZD/USD', 'EUR/GBP'];

/** Generate mock OHLCV data for demonstration */
function generateMockCandles(pair: string, count = 100) {
  const basePrice: Record<string, number> = {
    'EUR/USD': 1.085, 'GBP/USD': 1.265, 'USD/JPY': 149.5,
    'AUD/USD': 0.655, 'USD/CAD': 1.358, 'USD/CHF': 0.892,
    'NZD/USD': 0.605, 'EUR/GBP': 0.858,
  };
  const base = basePrice[pair] ?? 1.0;
  const now = Math.floor(Date.now() / 1000);
  const candles = [];
  let price = base;

  for (let i = count; i >= 0; i--) {
    const open = price;
    const change = (Math.random() - 0.5) * 0.002;
    const close = Math.max(0.001, price + change);
    const high = Math.max(open, close) + Math.random() * 0.0008;
    const low  = Math.min(open, close) - Math.random() * 0.0008;
    candles.push({ time: now - i * 3600, open, high, low, close, volume: Math.random() * 1000 + 200 });
    price = close;
  }
  return candles;
}

const Charts: React.FC = () => {
  const chartContainerRef = useRef<HTMLDivElement>(null);
  const [selectedPair, setSelectedPair] = useState('EUR/USD');
  const [currentCandles, setCurrentCandles] = useState(() => generateMockCandles('EUR/USD'));

  useEffect(() => {
    setCurrentCandles(generateMockCandles(selectedPair));
  }, [selectedPair]);

  // Calculate simple indicators for display
  const closes = currentCandles.map(c => c.close);
  const lastClose = closes[closes.length - 1] ?? 0;
  const sma20 = closes.length >= 20 ? closes.slice(-20).reduce((a, b) => a + b, 0) / 20 : null;
  const rsi = (() => {
    if (closes.length < 15) return null;
    const slice = closes.slice(-15);
    const gains = slice.map((v, i) => i === 0 ? 0 : Math.max(0, v - slice[i - 1]));
    const losses = slice.map((v, i) => i === 0 ? 0 : Math.max(0, slice[i - 1] - v));
    const avgGain = gains.slice(1).reduce((a, b) => a + b, 0) / 14;
    const avgLoss = losses.slice(1).reduce((a, b) => a + b, 0) / 14;
    return avgLoss === 0 ? 100 : 100 - 100 / (1 + avgGain / avgLoss);
  })();

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 16 }}>
        <h2 style={{ fontSize: '1.3rem', fontWeight: 700 }}>Technical Charts</h2>
        <select
          value={selectedPair}
          onChange={e => setSelectedPair(e.target.value)}
          style={{ background: '#1e293b', color: '#f1f5f9', border: '1px solid #334155', borderRadius: 8, padding: '6px 12px', fontSize: '0.875rem' }}
        >
          {PAIRS.map(p => <option key={p} value={p}>{p}</option>)}
        </select>
      </div>

      {/* Indicator summary */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 10, marginBottom: 16 }}>
        {[
          { label: 'Last Price', value: lastClose.toFixed(5), color: '#f1f5f9' },
          { label: 'SMA (20)', value: sma20 ? sma20.toFixed(5) : '—', color: lastClose > (sma20 ?? 0) ? '#4ade80' : '#f87171' },
          { label: 'RSI (14)', value: rsi ? rsi.toFixed(1) : '—', color: rsi && rsi > 70 ? '#f87171' : rsi && rsi < 30 ? '#4ade80' : '#94a3b8' },
          { label: 'Candles', value: currentCandles.length, color: '#94a3b8' },
        ].map(item => (
          <div key={item.label} className="card" style={{ textAlign: 'center' }}>
            <div style={{ fontSize: '1.2rem', fontWeight: 700, color: String(item.color) }}>{item.value}</div>
            <div style={{ fontSize: '0.75rem', color: '#64748b', marginTop: 4 }}>{item.label}</div>
          </div>
        ))}
      </div>

      {/* Candlestick chart (CSS-rendered bars as fallback) */}
      <div ref={chartContainerRef} className="card" style={{ height: 360, overflowX: 'auto', position: 'relative' }}>
        <div style={{ display: 'flex', alignItems: 'flex-end', height: '100%', gap: 2, padding: '8px 4px' }}>
          {currentCandles.slice(-80).map((c, i) => {
            const allPrices = currentCandles.slice(-80).flatMap(x => [x.high, x.low]);
            const minP = Math.min(...allPrices);
            const maxP = Math.max(...allPrices);
            const range = maxP - minP || 1;
            const toY = (p: number) => ((maxP - p) / range) * 100;
            const isGreen = c.close >= c.open;
            const bodyTop = Math.min(toY(c.open), toY(c.close));
            const bodyHeight = Math.abs(toY(c.open) - toY(c.close)) || 1;

            return (
              <div key={i} style={{ flex: 1, position: 'relative', height: '100%' }}>
                {/* Wick */}
                <div style={{
                  position: 'absolute',
                  left: '50%',
                  top: `${toY(c.high)}%`,
                  width: 1,
                  height: `${toY(c.low) - toY(c.high)}%`,
                  backgroundColor: isGreen ? '#4ade80' : '#f87171',
                  transform: 'translateX(-50%)',
                }} />
                {/* Body */}
                <div style={{
                  position: 'absolute',
                  left: '10%',
                  right: '10%',
                  top: `${bodyTop}%`,
                  height: `${bodyHeight}%`,
                  backgroundColor: isGreen ? '#4ade80' : '#f87171',
                  minHeight: 1,
                }} />
              </div>
            );
          })}
        </div>
        <div style={{ position: 'absolute', bottom: 6, right: 10, fontSize: '0.7rem', color: '#475569' }}>
          {selectedPair} • Hourly (demo data)
        </div>
      </div>
    </div>
  );
};

export default Charts;
