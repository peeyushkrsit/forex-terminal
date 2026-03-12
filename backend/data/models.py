"""
SQLAlchemy ORM models for the Forex Trading Terminal database.
"""

from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    Float,
    String,
    DateTime,
    Boolean,
    Text,
    ForeignKey,
)
from sqlalchemy.orm import relationship, DeclarativeBase


class Base(DeclarativeBase):
    pass


class Quote(Base):
    """Real-time forex quote storage."""

    __tablename__ = "quotes"

    id = Column(Integer, primary_key=True, index=True)
    pair = Column(String(10), nullable=False, index=True)
    bid = Column(Float, nullable=False)
    ask = Column(Float, nullable=False)
    mid = Column(Float, nullable=False)
    volume = Column(Float, default=0.0)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)


class Trade(Base):
    """Trade journal entry."""

    __tablename__ = "trades"

    id = Column(Integer, primary_key=True, index=True)
    pair = Column(String(10), nullable=False, index=True)
    direction = Column(String(4), nullable=False)  # BUY / SELL
    entry_price = Column(Float, nullable=False)
    exit_price = Column(Float, nullable=True)
    stop_loss = Column(Float, nullable=True)
    take_profit = Column(Float, nullable=True)
    lot_size = Column(Float, nullable=False)
    pnl = Column(Float, default=0.0)
    status = Column(String(10), default="OPEN")  # OPEN / CLOSED
    strategy = Column(String(100), nullable=True)
    notes = Column(Text, nullable=True)
    opened_at = Column(DateTime, default=datetime.utcnow)
    closed_at = Column(DateTime, nullable=True)


class News(Base):
    """Financial news article with sentiment."""

    __tablename__ = "news"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    url = Column(String(1000), nullable=True)
    source = Column(String(100), nullable=True)
    currency = Column(String(10), nullable=True)
    sentiment = Column(String(10), nullable=True)  # positive / negative / neutral
    sentiment_score = Column(Float, default=0.0)
    published_at = Column(DateTime, nullable=True)
    fetched_at = Column(DateTime, default=datetime.utcnow)


class BacktestResult(Base):
    """Stored backtest run results."""

    __tablename__ = "backtest_results"

    id = Column(Integer, primary_key=True, index=True)
    strategy_name = Column(String(100), nullable=False)
    pair = Column(String(10), nullable=False)
    timeframe = Column(String(10), nullable=False)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    initial_capital = Column(Float, nullable=False)
    final_value = Column(Float, nullable=False)
    total_return = Column(Float, nullable=False)
    sharpe_ratio = Column(Float, nullable=True)
    max_drawdown = Column(Float, nullable=True)
    win_rate = Column(Float, nullable=True)
    total_trades = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)


class Alert(Base):
    """Price or indicator alert."""

    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    pair = Column(String(10), nullable=False)
    alert_type = Column(String(20), nullable=False)  # PRICE / RSI / MACD
    condition = Column(String(10), nullable=False)  # ABOVE / BELOW / CROSS
    value = Column(Float, nullable=False)
    triggered = Column(Boolean, default=False)
    active = Column(Boolean, default=True)
    message = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    triggered_at = Column(DateTime, nullable=True)


class EconomicEvent(Base):
    """Economic calendar event."""

    __tablename__ = "economic_events"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500), nullable=False)
    country = Column(String(10), nullable=False)
    currency = Column(String(10), nullable=False)
    impact = Column(String(10), nullable=False)  # HIGH / MEDIUM / LOW
    forecast = Column(String(50), nullable=True)
    previous = Column(String(50), nullable=True)
    actual = Column(String(50), nullable=True)
    event_time = Column(DateTime, nullable=False)
    fetched_at = Column(DateTime, default=datetime.utcnow)
