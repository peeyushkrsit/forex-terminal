"""
Trade journal CRUD operations, statistics calculation, and performance analytics.
"""

import statistics as stat_lib

from datetime import datetime
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from backend.data.models import Trade


# ---------------------------------------------------------------------------
# CRUD helpers
# ---------------------------------------------------------------------------

def create_trade(db: Session, trade_data: Dict) -> Trade:
    """Persist a new trade to the database and return the ORM object."""
    trade = Trade(
        pair=trade_data["pair"],
        direction=trade_data["direction"],
        entry_price=trade_data["entry_price"],
        stop_loss=trade_data.get("stop_loss"),
        take_profit=trade_data.get("take_profit"),
        lot_size=trade_data.get("lot_size", 0.01),
        strategy=trade_data.get("strategy"),
        notes=trade_data.get("notes"),
        status="OPEN",
    )
    db.add(trade)
    db.commit()
    db.refresh(trade)
    return trade


def close_trade(db: Session, trade_id: int, exit_price: float) -> Optional[Trade]:
    """Close an open trade and calculate PnL."""
    trade = db.query(Trade).filter(Trade.id == trade_id, Trade.status == "OPEN").first()
    if not trade:
        return None

    pip_multiplier = 0.0001 if "JPY" not in trade.pair else 0.01
    if trade.direction == "BUY":
        pnl_pips = (exit_price - trade.entry_price) / pip_multiplier
    else:
        pnl_pips = (trade.entry_price - exit_price) / pip_multiplier

    trade.exit_price = exit_price
    trade.pnl = round(pnl_pips * trade.lot_size * 10, 2)  # approximate USD PnL
    trade.status = "CLOSED"
    trade.closed_at = datetime.utcnow()
    db.commit()
    db.refresh(trade)
    return trade


def get_trades(
    db: Session,
    status: Optional[str] = None,
    pair: Optional[str] = None,
    limit: int = 100,
) -> List[Trade]:
    """Retrieve trades with optional filters."""
    query = db.query(Trade)
    if status:
        query = query.filter(Trade.status == status)
    if pair:
        query = query.filter(Trade.pair == pair)
    return query.order_by(Trade.opened_at.desc()).limit(limit).all()


def get_trade(db: Session, trade_id: int) -> Optional[Trade]:
    return db.query(Trade).filter(Trade.id == trade_id).first()


def delete_trade(db: Session, trade_id: int) -> bool:
    trade = db.query(Trade).filter(Trade.id == trade_id).first()
    if not trade:
        return False
    db.delete(trade)
    db.commit()
    return True


# ---------------------------------------------------------------------------
# Statistics
# ---------------------------------------------------------------------------

def calculate_statistics(trades: List[Trade]) -> Dict:
    """Compute performance statistics from a list of closed trades."""
    closed = [t for t in trades if t.status == "CLOSED" and t.pnl is not None]
    if not closed:
        return _empty_stats()

    pnls = [t.pnl for t in closed]
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p <= 0]

    total_trades = len(closed)
    win_rate = len(wins) / total_trades * 100 if total_trades else 0.0
    total_profit = sum(wins) if wins else 0.0
    total_loss = abs(sum(losses)) if losses else 0.0
    profit_factor = total_profit / total_loss if total_loss > 0 else float("inf")

    # Sharpe ratio (simplified: mean / std of returns)
    avg_pnl = stat_lib.mean(pnls)
    std_pnl = stat_lib.stdev(pnls) if len(pnls) > 1 else 1.0
    sharpe = avg_pnl / std_pnl if std_pnl else 0.0

    # Max drawdown
    equity = 0.0
    peak = 0.0
    max_dd = 0.0
    for p in pnls:
        equity += p
        if equity > peak:
            peak = equity
        dd = (peak - equity) / peak * 100 if peak > 0 else 0.0
        if dd > max_dd:
            max_dd = dd

    return {
        "total_trades": total_trades,
        "winning_trades": len(wins),
        "losing_trades": len(losses),
        "win_rate": round(win_rate, 2),
        "total_pnl": round(sum(pnls), 2),
        "avg_win": round(sum(wins) / len(wins), 2) if wins else 0.0,
        "avg_loss": round(sum(losses) / len(losses), 2) if losses else 0.0,
        "profit_factor": round(profit_factor, 2),
        "sharpe_ratio": round(sharpe, 3),
        "max_drawdown_pct": round(max_dd, 2),
    }


def _empty_stats() -> Dict:
    return {
        "total_trades": 0,
        "winning_trades": 0,
        "losing_trades": 0,
        "win_rate": 0.0,
        "total_pnl": 0.0,
        "avg_win": 0.0,
        "avg_loss": 0.0,
        "profit_factor": 0.0,
        "sharpe_ratio": 0.0,
        "max_drawdown_pct": 0.0,
    }
