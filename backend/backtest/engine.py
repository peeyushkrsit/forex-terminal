"""
Backtesting engine using a pure-Python implementation.
Supports simple moving-average cross strategy with walk-forward analysis.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class Trade:
    direction: str
    entry_price: float
    entry_idx: int
    exit_price: float = 0.0
    exit_idx: int = 0
    pnl: float = 0.0
    status: str = "OPEN"


@dataclass
class BacktestConfig:
    pair: str = "EUR/USD"
    timeframe: str = "D1"
    initial_capital: float = 10000.0
    risk_percent: float = 1.0
    fast_period: int = 10
    slow_period: int = 30
    start_date: Optional[str] = None
    end_date: Optional[str] = None


@dataclass
class BacktestResult:
    strategy_name: str
    pair: str
    timeframe: str
    initial_capital: float
    final_value: float
    total_return: float
    sharpe_ratio: float
    max_drawdown: float
    win_rate: float
    total_trades: int
    trades: List[Trade] = field(default_factory=list)
    equity_curve: List[float] = field(default_factory=list)


def _sma(values: List[float], period: int) -> List[Optional[float]]:
    result: List[Optional[float]] = [None] * (period - 1)
    for i in range(period - 1, len(values)):
        result.append(sum(values[i - period + 1: i + 1]) / period)
    return result


def _calculate_metrics(equity_curve: List[float], trades: List[Trade]) -> Dict:
    if len(equity_curve) < 2:
        return {"sharpe": 0.0, "max_drawdown": 0.0, "win_rate": 0.0}

    returns = [(equity_curve[i] - equity_curve[i - 1]) / equity_curve[i - 1] for i in range(1, len(equity_curve))]
    avg_ret = sum(returns) / len(returns)
    std_ret = (sum((r - avg_ret) ** 2 for r in returns) / max(len(returns) - 1, 1)) ** 0.5
    sharpe = (avg_ret / std_ret * (252 ** 0.5)) if std_ret > 0 else 0.0

    peak, max_dd = equity_curve[0], 0.0
    for eq in equity_curve:
        if eq > peak:
            peak = eq
        dd = (peak - eq) / peak * 100 if peak > 0 else 0.0
        if dd > max_dd:
            max_dd = dd

    closed = [t for t in trades if t.status == "CLOSED"]
    wins = [t for t in closed if t.pnl > 0]
    win_rate = len(wins) / len(closed) * 100 if closed else 0.0

    return {
        "sharpe": round(sharpe, 3),
        "max_drawdown": round(max_dd, 2),
        "win_rate": round(win_rate, 2),
    }


def run_backtest(closes: List[float], config: Optional[BacktestConfig] = None) -> BacktestResult:
    """
    Run a simple EMA-cross backtest on a list of closing prices.

    Parameters
    ----------
    closes : list of float close prices (oldest first)
    config : BacktestConfig (uses defaults if None)
    """
    if config is None:
        config = BacktestConfig()

    fast_sma = _sma(closes, config.fast_period)
    slow_sma = _sma(closes, config.slow_period)

    capital = config.initial_capital
    position: Optional[Trade] = None
    trades: List[Trade] = []
    equity_curve: List[float] = [capital]
    pip_multiplier = 0.0001 if "JPY" not in config.pair else 0.01

    for i in range(1, len(closes)):
        f_prev, f_curr = fast_sma[i - 1], fast_sma[i]
        s_prev, s_curr = slow_sma[i - 1], slow_sma[i]
        price = closes[i]

        if f_prev is None or f_curr is None or s_prev is None or s_curr is None:
            equity_curve.append(capital)
            continue

        # Exit logic
        if position is not None:
            exit_signal = (
                position.direction == "BUY" and f_curr < s_curr
            ) or (
                position.direction == "SELL" and f_curr > s_curr
            )
            if exit_signal:
                if position.direction == "BUY":
                    pnl_pips = (price - position.entry_price) / pip_multiplier
                else:
                    pnl_pips = (position.entry_price - price) / pip_multiplier

                lot = (capital * config.risk_percent / 100) / (20 * 10)
                pnl = pnl_pips * lot * 10
                position.exit_price = price
                position.exit_idx = i
                position.pnl = round(pnl, 2)
                position.status = "CLOSED"
                capital += pnl
                trades.append(position)
                position = None

        # Entry logic (no re-entry on same bar)
        if position is None:
            if f_prev <= s_prev and f_curr > s_curr:
                position = Trade(direction="BUY", entry_price=price, entry_idx=i)
            elif f_prev >= s_prev and f_curr < s_curr:
                position = Trade(direction="SELL", entry_price=price, entry_idx=i)

        equity_curve.append(capital)

    # Force-close open position at end of data
    if position is not None:
        price = closes[-1]
        if position.direction == "BUY":
            pnl_pips = (price - position.entry_price) / pip_multiplier
        else:
            pnl_pips = (position.entry_price - price) / pip_multiplier
        lot = (capital * config.risk_percent / 100) / (20 * 10)
        pnl = pnl_pips * lot * 10
        position.exit_price = price
        position.exit_idx = len(closes) - 1
        position.pnl = round(pnl, 2)
        position.status = "CLOSED"
        capital += pnl
        trades.append(position)
        equity_curve.append(capital)

    metrics = _calculate_metrics(equity_curve, trades)
    total_return = (capital - config.initial_capital) / config.initial_capital * 100

    return BacktestResult(
        strategy_name=f"SMA_Cross_{config.fast_period}_{config.slow_period}",
        pair=config.pair,
        timeframe=config.timeframe,
        initial_capital=config.initial_capital,
        final_value=round(capital, 2),
        total_return=round(total_return, 2),
        sharpe_ratio=metrics["sharpe"],
        max_drawdown=metrics["max_drawdown"],
        win_rate=metrics["win_rate"],
        total_trades=len(trades),
        trades=trades,
        equity_curve=equity_curve,
    )
