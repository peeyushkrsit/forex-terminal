"""
Forex Trading Terminal – FastAPI Backend
Provides WebSocket streaming, REST endpoints for quotes, sentiment,
economic calendar, technicals, risk management, trades, and backtesting.
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.config import settings
from backend.data.storage import get_db, init_db
from backend.bpmn import models as _bpmn_models  # noqa: F401 – registers ORM models
from backend.bpmn.router import router as bpmn_router
from backend.api.finnhub import finnhub_client
from backend.api.news import news_client
from backend.api.calendar import calendar_client
from backend.ml.indicators import calculate_all
from backend.ml.sentiment import sentiment_analyzer
from backend.ml.mtf_signals import generate_mtf_signals
from backend.ml.volume_profile import calculate_volume_profile
from backend.ml.predictor import predictor
from backend.trading.risk_calculator import (
    calculate_position_size,
    calculate_risk_reward,
    validate_stop_loss,
)
from backend.trading.journal import (
    create_trade,
    close_trade,
    get_trades,
    get_trade,
    delete_trade,
    calculate_statistics,
)
from backend.backtest.engine import run_backtest, BacktestConfig

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Production-ready Forex Trading Terminal with ML & real-time analytics",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount BPMN Dashboard router
app.include_router(bpmn_router)


# ---------------------------------------------------------------------------
# Startup / shutdown
# ---------------------------------------------------------------------------

@app.on_event("startup")
async def startup_event() -> None:
    init_db()
    logger.info("Database initialised.")
    # Seed BPMN demo data
    try:
        from backend.bpmn.ingestion import seed_demo_data
        from backend.data.storage import db_session
        with db_session() as db:
            seed_demo_data(db)
    except Exception as exc:
        logger.error("BPMN demo data seed failed: %s", exc)


@app.on_event("shutdown")
async def shutdown_event() -> None:
    await finnhub_client.close()
    await news_client.close()
    await calendar_client.close()


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------

class TradeRequest(BaseModel):
    pair: str
    direction: str
    entry_price: float
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    lot_size: float = 0.01
    strategy: Optional[str] = None
    notes: Optional[str] = None


class CloseTradeRequest(BaseModel):
    exit_price: float


class PositionSizeRequest(BaseModel):
    account_balance: float
    risk_percent: float
    entry_price: float
    stop_loss_price: float
    pip_value: float = 10.0


class RiskRewardRequest(BaseModel):
    entry_price: float
    stop_loss_price: float
    take_profit_price: float


class SentimentRequest(BaseModel):
    texts: List[str]


class BacktestRequest(BaseModel):
    closes: List[float]
    pair: str = "EUR/USD"
    timeframe: str = "D1"
    initial_capital: float = 10000.0
    risk_percent: float = 1.0
    fast_period: int = 10
    slow_period: int = 30


class MTFSignalRequest(BaseModel):
    closes_by_timeframe: Dict[str, List[float]]


# ---------------------------------------------------------------------------
# REST Endpoints
# ---------------------------------------------------------------------------

@app.get("/", tags=["Health"])
async def root() -> Dict:
    return {"name": settings.app_name, "version": settings.app_version, "status": "running"}


@app.get("/health", tags=["Health"])
async def health() -> Dict:
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}


# --- Quotes ---

@app.get("/api/quotes", tags=["Quotes"])
async def get_all_quotes() -> List[Dict]:
    """Fetch real-time quotes for all configured forex pairs."""
    return await finnhub_client.get_all_quotes()


@app.get("/api/quotes/{pair:path}", tags=["Quotes"])
async def get_quote(pair: str) -> Dict:
    """Fetch real-time quote for a single forex pair (e.g. EUR/USD)."""
    quote = await finnhub_client.get_forex_quote(pair)
    if not quote:
        raise HTTPException(status_code=404, detail=f"Pair '{pair}' not found")
    return quote


@app.get("/api/candles/{pair:path}", tags=["Quotes"])
async def get_candles(
    pair: str,
    resolution: str = Query(default="D", description="Candle resolution: 1,5,15,30,60,D,W,M"),
    from_ts: int = Query(default=0),
    to_ts: int = Query(default=0),
) -> Dict:
    """Fetch OHLCV candle data for a forex pair."""
    data = await finnhub_client.get_candles(pair, resolution, from_ts, to_ts)
    if not data:
        raise HTTPException(status_code=404, detail="Candle data unavailable")
    return data


# --- News & Sentiment ---

@app.get("/api/news", tags=["News"])
async def get_news(currency: Optional[str] = Query(default=None)) -> List[Dict]:
    """Fetch financial news optionally filtered by currency code (e.g. USD)."""
    articles = await news_client.get_forex_news(currency)
    # Enrich with sentiment
    texts = [a["title"] for a in articles]
    sentiments = sentiment_analyzer.analyze_batch(texts)
    for article, sent in zip(articles, sentiments):
        article["sentiment"] = sent["sentiment"]
        article["sentiment_score"] = sent["score"]
    return articles


@app.post("/api/sentiment", tags=["News"])
async def analyze_sentiment(request: SentimentRequest) -> List[Dict]:
    """Analyse sentiment for a list of text strings."""
    return sentiment_analyzer.analyze_batch(request.texts)


# --- Economic Calendar ---

@app.get("/api/calendar", tags=["Calendar"])
async def get_calendar(
    from_date: Optional[str] = Query(default=None, description="YYYY-MM-DD"),
    to_date: Optional[str] = Query(default=None, description="YYYY-MM-DD"),
) -> List[Dict]:
    """Fetch upcoming economic calendar events."""
    return await calendar_client.get_events(from_date, to_date)


# --- Technical Indicators ---

@app.post("/api/indicators", tags=["Technicals"])
async def get_indicators(
    closes: List[float],
    highs: Optional[List[float]] = None,
    lows: Optional[List[float]] = None,
) -> Dict:
    """Calculate RSI, MACD, Bollinger Bands, ATR, SMA, EMA from OHLC data."""
    if len(closes) < 2:
        raise HTTPException(status_code=400, detail="At least 2 close prices required")
    return calculate_all(closes, highs, lows)


# --- Volume Profile ---

@app.post("/api/volume-profile", tags=["Technicals"])
async def get_volume_profile(
    prices: List[float],
    volumes: List[float],
    num_bins: int = Query(default=50, ge=10, le=200),
) -> Dict:
    """Calculate Volume Profile with POC, VAH, and VAL."""
    result = calculate_volume_profile(prices, volumes, num_bins)
    if not result:
        raise HTTPException(status_code=400, detail="Invalid price/volume data")
    return result


# --- MTF Signals ---

@app.post("/api/signals/mtf", tags=["Signals"])
async def get_mtf_signals(request: MTFSignalRequest) -> Dict:
    """Generate multi-timeframe confluence signals."""
    return generate_mtf_signals(request.closes_by_timeframe)


# --- Price Prediction ---

@app.post("/api/predict", tags=["Signals"])
async def predict_direction(closes: List[float]) -> Dict:
    """Predict the next price direction using ML model or EMA cross fallback."""
    return predictor.predict(closes)


# --- Risk Management ---

@app.post("/api/risk/position-size", tags=["Risk"])
async def position_size(request: PositionSizeRequest) -> Dict:
    """Calculate lot size based on account balance and risk parameters."""
    return calculate_position_size(
        request.account_balance,
        request.risk_percent,
        request.entry_price,
        request.stop_loss_price,
        request.pip_value,
    )


@app.post("/api/risk/reward-ratio", tags=["Risk"])
async def risk_reward_ratio(request: RiskRewardRequest) -> Dict:
    """Calculate risk/reward ratio for a trade setup."""
    return calculate_risk_reward(
        request.entry_price,
        request.stop_loss_price,
        request.take_profit_price,
    )


@app.post("/api/risk/validate-sl", tags=["Risk"])
async def validate_sl(
    direction: str,
    entry_price: float,
    stop_loss_price: float,
    max_pips: float = 100.0,
) -> Dict:
    """Validate stop loss placement."""
    return validate_stop_loss(direction, entry_price, stop_loss_price, max_pips)


# --- Trade Journal ---

@app.post("/api/trades", tags=["Trades"])
async def open_trade(request: TradeRequest, db: Session = Depends(get_db)) -> Dict:
    """Open a new trade and record it in the journal."""
    trade = create_trade(db, request.model_dump())
    return _trade_to_dict(trade)


@app.get("/api/trades", tags=["Trades"])
async def list_trades(
    status: Optional[str] = Query(default=None),
    pair: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> Dict:
    """Retrieve trade journal entries with optional filters."""
    trades = get_trades(db, status, pair, limit)
    return {
        "trades": [_trade_to_dict(t) for t in trades],
        "statistics": calculate_statistics(trades),
    }


@app.get("/api/trades/{trade_id}", tags=["Trades"])
async def get_single_trade(trade_id: int, db: Session = Depends(get_db)) -> Dict:
    trade = get_trade(db, trade_id)
    if not trade:
        raise HTTPException(status_code=404, detail="Trade not found")
    return _trade_to_dict(trade)


@app.put("/api/trades/{trade_id}/close", tags=["Trades"])
async def close_trade_endpoint(
    trade_id: int,
    request: CloseTradeRequest,
    db: Session = Depends(get_db),
) -> Dict:
    """Close an open trade at the specified exit price."""
    trade = close_trade(db, trade_id, request.exit_price)
    if not trade:
        raise HTTPException(status_code=404, detail="Trade not found or already closed")
    return _trade_to_dict(trade)


@app.delete("/api/trades/{trade_id}", tags=["Trades"])
async def remove_trade(trade_id: int, db: Session = Depends(get_db)) -> Dict:
    if not delete_trade(db, trade_id):
        raise HTTPException(status_code=404, detail="Trade not found")
    return {"message": "Trade deleted", "id": trade_id}


@app.get("/api/statistics", tags=["Trades"])
async def get_statistics(db: Session = Depends(get_db)) -> Dict:
    """Return aggregate trade statistics."""
    trades = get_trades(db, limit=1000)
    return calculate_statistics(trades)


# --- Backtesting ---

@app.post("/api/backtest", tags=["Backtesting"])
async def backtest(request: BacktestRequest) -> Dict:
    """Run a backtest on the provided close price series."""
    if len(request.closes) < 50:
        raise HTTPException(status_code=400, detail="At least 50 close prices required")

    config = BacktestConfig(
        pair=request.pair,
        timeframe=request.timeframe,
        initial_capital=request.initial_capital,
        risk_percent=request.risk_percent,
        fast_period=request.fast_period,
        slow_period=request.slow_period,
    )
    result = run_backtest(request.closes, config)
    return {
        "strategy_name": result.strategy_name,
        "pair": result.pair,
        "timeframe": result.timeframe,
        "initial_capital": result.initial_capital,
        "final_value": result.final_value,
        "total_return": result.total_return,
        "sharpe_ratio": result.sharpe_ratio,
        "max_drawdown": result.max_drawdown,
        "win_rate": result.win_rate,
        "total_trades": result.total_trades,
        "equity_curve": result.equity_curve,
    }


# ---------------------------------------------------------------------------
# WebSocket
# ---------------------------------------------------------------------------

class ConnectionManager:
    def __init__(self) -> None:
        self.active: List[WebSocket] = []

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self.active.append(ws)
        logger.info("WS client connected. Total: %d", len(self.active))

    def disconnect(self, ws: WebSocket) -> None:
        self.active.remove(ws)
        logger.info("WS client disconnected. Total: %d", len(self.active))

    async def broadcast(self, message: str) -> None:
        dead = []
        for ws in self.active:
            try:
                await ws.send_text(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.active.remove(ws)


manager = ConnectionManager()


@app.websocket("/ws/quotes")
async def websocket_quotes(websocket: WebSocket) -> None:
    """Stream real-time forex quotes to connected clients."""
    await manager.connect(websocket)
    try:
        while True:
            quotes = await finnhub_client.get_all_quotes()
            payload = json.dumps({
                "type": "quotes",
                "data": quotes,
                "timestamp": datetime.utcnow().isoformat(),
            })
            await manager.broadcast(payload)
            await asyncio.sleep(settings.quote_update_interval)
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as exc:
        logger.error("WS error: %s", exc)
        manager.disconnect(websocket)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _trade_to_dict(trade: Any) -> Dict:
    return {
        "id": trade.id,
        "pair": trade.pair,
        "direction": trade.direction,
        "entry_price": trade.entry_price,
        "exit_price": trade.exit_price,
        "stop_loss": trade.stop_loss,
        "take_profit": trade.take_profit,
        "lot_size": trade.lot_size,
        "pnl": trade.pnl,
        "status": trade.status,
        "strategy": trade.strategy,
        "notes": trade.notes,
        "opened_at": trade.opened_at.isoformat() if trade.opened_at else None,
        "closed_at": trade.closed_at.isoformat() if trade.closed_at else None,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.host, port=settings.port, reload=settings.debug)
