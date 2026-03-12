import axios from 'axios';

const BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

const client = axios.create({ baseURL: BASE_URL, timeout: 15000 });

// ---- Types ----------------------------------------------------------------

export interface Quote {
  pair: string;
  bid: number;
  ask: number;
  mid: number;
  open: number;
  high: number;
  low: number;
  prev_close: number;
  timestamp: string;
}

export interface NewsArticle {
  title: string;
  description: string;
  url: string;
  source: string;
  currency: string | null;
  published_at: string;
  sentiment: string | null;
  sentiment_score: number;
}

export interface EconomicEvent {
  title: string;
  country: string;
  currency: string;
  impact: 'HIGH' | 'MEDIUM' | 'LOW';
  forecast: string;
  previous: string;
  actual: string;
  event_time: string;
}

export interface Trade {
  id: number;
  pair: string;
  direction: string;
  entry_price: number;
  exit_price: number | null;
  stop_loss: number | null;
  take_profit: number | null;
  lot_size: number;
  pnl: number;
  status: string;
  strategy: string | null;
  notes: string | null;
  opened_at: string;
  closed_at: string | null;
}

export interface TradeStats {
  total_trades: number;
  winning_trades: number;
  losing_trades: number;
  win_rate: number;
  total_pnl: number;
  avg_win: number;
  avg_loss: number;
  profit_factor: number;
  sharpe_ratio: number;
  max_drawdown_pct: number;
}

export interface MTFSignal {
  direction: 'BUY' | 'SELL' | 'NEUTRAL';
  confidence: number;
  signal_score: number;
  timeframe_details: Record<string, { signal: number; rsi: number | null; macd: number | null }>;
}

export interface BacktestResult {
  strategy_name: string;
  pair: string;
  timeframe: string;
  initial_capital: number;
  final_value: number;
  total_return: number;
  sharpe_ratio: number;
  max_drawdown: number;
  win_rate: number;
  total_trades: number;
  equity_curve: number[];
}

// ---- API methods -----------------------------------------------------------

export const api = {
  // Quotes
  getQuotes: () => client.get<Quote[]>('/api/quotes').then(r => r.data),
  getQuote: (pair: string) => client.get<Quote>(`/api/quotes/${pair}`).then(r => r.data),

  // News
  getNews: (currency?: string) =>
    client.get<NewsArticle[]>('/api/news', { params: currency ? { currency } : {} }).then(r => r.data),

  // Calendar
  getCalendar: (from?: string, to?: string) =>
    client.get<EconomicEvent[]>('/api/calendar', { params: { from_date: from, to_date: to } }).then(r => r.data),

  // Signals
  getMTFSignals: (closes_by_timeframe: Record<string, number[]>) =>
    client.post<MTFSignal>('/api/signals/mtf', { closes_by_timeframe }).then(r => r.data),

  // Statistics
  getStatistics: () => client.get<TradeStats>('/api/statistics').then(r => r.data),

  // Trades
  getTrades: (status?: string, pair?: string) =>
    client.get<{ trades: Trade[]; statistics: TradeStats }>('/api/trades', {
      params: { status, pair },
    }).then(r => r.data),
  openTrade: (data: Omit<Trade, 'id' | 'pnl' | 'status' | 'opened_at' | 'closed_at' | 'exit_price'>) =>
    client.post<Trade>('/api/trades', data).then(r => r.data),
  closeTrade: (id: number, exit_price: number) =>
    client.put<Trade>(`/api/trades/${id}/close`, { exit_price }).then(r => r.data),
  deleteTrade: (id: number) => client.delete(`/api/trades/${id}`).then(r => r.data),

  // Backtest
  runBacktest: (data: {
    closes: number[];
    pair?: string;
    timeframe?: string;
    initial_capital?: number;
    risk_percent?: number;
    fast_period?: number;
    slow_period?: number;
  }) => client.post<BacktestResult>('/api/backtest', data).then(r => r.data),
};

export default api;
