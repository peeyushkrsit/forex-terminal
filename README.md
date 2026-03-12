# 💹 Forex Trading Terminal

A production-ready **Forex Trading Terminal** built with **FastAPI + React/TypeScript**, featuring real-time quotes, ML-powered signals, technical indicators, backtesting, and trade management.

---

## ✨ Features

| Category | Features |
|---|---|
| **Real-time Data** | 8 major forex pairs via Finnhub WebSocket stream |
| **ML Signals** | FinBERT sentiment, XGBoost direction prediction |
| **Technical Analysis** | RSI, MACD, Bollinger Bands, ATR, SMA, EMA |
| **Volume Profile** | POC, Value Area High/Low calculation |
| **MTF Signals** | Multi-timeframe confluence (M15/H1/H4/D1) |
| **Risk Management** | Position sizing, R/R ratio, SL validation |
| **Trade Journal** | Full CRUD + performance statistics |
| **Backtesting** | SMA-cross engine with Sharpe, drawdown metrics |
| **Economic Calendar** | Upcoming events with impact levels |
| **News Feed** | Sentiment-tagged financial headlines |
| **WebSocket** | Live quote streaming to React frontend |
| **Docker** | Single-command deployment |

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- (Optional) Docker & Docker Compose

### Option A – Docker (recommended)

```bash
# Clone the repo
git clone https://github.com/peeyushkrsit/forex-terminal.git
cd forex-terminal

# Copy and configure environment
cp backend/.env.example backend/.env
# Edit backend/.env with your API keys

# Start everything
docker-compose up --build
```

Access:
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

---

### Option B – Manual Setup

#### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # Add your API keys
cd ..
python -m uvicorn backend.main:app --reload --port 8000
```

#### Frontend

```bash
cd frontend
npm install
REACT_APP_API_URL=http://localhost:8000 npm start
```

---

## ⚙️ Configuration

Edit `backend/.env`:

| Variable | Description | Default |
|---|---|---|
| `FINNHUB_API_KEY` | Finnhub API key (free at finnhub.io) | — |
| `NEWS_API_KEY` | NewsAPI key (free at newsapi.org) | — |
| `ACCOUNT_BALANCE` | Trading account balance | 10000.0 |
| `DEFAULT_RISK_PERCENT` | Default risk per trade (%) | 1.0 |
| `DATABASE_URL` | SQLAlchemy DB URL | sqlite:///./data/forex_terminal.db |

> **Note:** The terminal works without API keys using built-in mock data.

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/quotes` | All forex quotes |
| GET | `/api/quotes/{pair}` | Single pair quote |
| GET | `/api/candles/{pair}` | OHLCV candle data |
| GET | `/api/news` | News with sentiment |
| POST | `/api/sentiment` | Analyse text sentiment |
| GET | `/api/calendar` | Economic calendar |
| POST | `/api/indicators` | RSI/MACD/BB/ATR |
| POST | `/api/volume-profile` | POC / VAH / VAL |
| POST | `/api/signals/mtf` | MTF confluence signal |
| POST | `/api/predict` | Price direction ML |
| POST | `/api/risk/position-size` | Lot size calculator |
| POST | `/api/risk/reward-ratio` | R/R ratio |
| POST | `/api/risk/validate-sl` | SL validation |
| GET/POST | `/api/trades` | Trade journal |
| PUT | `/api/trades/{id}/close` | Close trade |
| GET | `/api/statistics` | Performance stats |
| POST | `/api/backtest` | Run backtest |
| WS | `/ws/quotes` | Live quote stream |

---

## 🗂️ Project Structure

```
forex-terminal/
├── backend/
│   ├── main.py              # FastAPI app – all endpoints & WebSocket
│   ├── config.py            # Pydantic settings
│   ├── requirements.txt
│   ├── .env.example
│   ├── api/
│   │   ├── finnhub.py       # Real-time forex quotes
│   │   ├── news.py          # NewsAPI integration
│   │   └── calendar.py      # Economic calendar
│   ├── ml/
│   │   ├── sentiment.py     # FinBERT sentiment analyser
│   │   ├── indicators.py    # RSI, MACD, BB, ATR, SMA, EMA
│   │   ├── volume_profile.py# POC & Value Area
│   │   ├── mtf_signals.py   # Multi-timeframe signals
│   │   └── predictor.py     # XGBoost price predictor
│   ├── data/
│   │   ├── models.py        # SQLAlchemy ORM models
│   │   └── storage.py       # DB init & session management
│   ├── trading/
│   │   ├── risk_calculator.py
│   │   └── journal.py       # Trade CRUD & statistics
│   └── backtest/
│       └── engine.py        # SMA-cross backtesting engine
├── frontend/
│   ├── public/index.html
│   ├── src/
│   │   ├── App.tsx          # Main app with tab navigation
│   │   ├── App.css
│   │   ├── components/
│   │   │   ├── Dashboard.tsx
│   │   │   ├── Charts.tsx
│   │   │   ├── Signals.tsx
│   │   │   ├── Analytics.tsx
│   │   │   ├── EconomicCalendar.tsx
│   │   │   └── NewsPanel.tsx
│   │   ├── hooks/
│   │   │   ├── useApi.ts
│   │   │   └── useWebSocket.ts
│   │   └── services/api.ts
│   ├── package.json
│   └── tsconfig.json
├── docker-compose.yml
├── Dockerfile
├── .gitignore
└── LICENSE
```

---

## 🛠️ Technology Stack

**Backend:** Python 3.11, FastAPI, SQLAlchemy, Pandas, NumPy, XGBoost, HuggingFace Transformers (FinBERT), httpx, uvicorn

**Frontend:** React 18, TypeScript, Axios, Tailwind CSS

**Infrastructure:** Docker, Docker Compose, SQLite

---

## 📄 License

This project is licensed under the MIT License – see [LICENSE](LICENSE) for details.
