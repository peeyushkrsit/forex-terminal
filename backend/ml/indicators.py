"""
Technical indicators calculator.
Provides RSI, MACD, Bollinger Bands, ATR, SMA, and EMA for OHLCV data.
"""

from typing import Dict, List, Optional

import numpy as np
import pandas as pd


def calculate_sma(prices: List[float], period: int) -> List[Optional[float]]:
    """Simple Moving Average."""
    series = pd.Series(prices)
    sma = series.rolling(window=period).mean()
    return sma.tolist()


def calculate_ema(prices: List[float], period: int) -> List[Optional[float]]:
    """Exponential Moving Average."""
    series = pd.Series(prices)
    ema = series.ewm(span=period, adjust=False).mean()
    return ema.tolist()


def calculate_rsi(prices: List[float], period: int = 14) -> List[Optional[float]]:
    """Relative Strength Index."""
    series = pd.Series(prices)
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(com=period - 1, min_periods=period).mean()
    avg_loss = loss.ewm(com=period - 1, min_periods=period).mean()
    rs = avg_gain / avg_loss.replace(0, float("nan"))
    rsi = 100.0 - (100.0 / (1.0 + rs))
    return rsi.tolist()


def calculate_macd(
    prices: List[float],
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
) -> Dict[str, List[Optional[float]]]:
    """MACD, signal line, and histogram."""
    series = pd.Series(prices)
    ema_fast = series.ewm(span=fast, adjust=False).mean()
    ema_slow = series.ewm(span=slow, adjust=False).mean()
    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal, adjust=False).mean()
    histogram = macd_line - signal_line
    return {
        "macd": macd_line.tolist(),
        "signal": signal_line.tolist(),
        "histogram": histogram.tolist(),
    }


def calculate_bollinger_bands(
    prices: List[float], period: int = 20, num_std: float = 2.0
) -> Dict[str, List[Optional[float]]]:
    """Bollinger Bands: upper, middle (SMA), lower."""
    series = pd.Series(prices)
    middle = series.rolling(window=period).mean()
    std = series.rolling(window=period).std()
    upper = middle + num_std * std
    lower = middle - num_std * std
    return {
        "upper": upper.tolist(),
        "middle": middle.tolist(),
        "lower": lower.tolist(),
    }


def calculate_atr(
    highs: List[float],
    lows: List[float],
    closes: List[float],
    period: int = 14,
) -> List[Optional[float]]:
    """Average True Range."""
    df = pd.DataFrame({"high": highs, "low": lows, "close": closes})
    prev_close = df["close"].shift(1)
    tr = pd.concat(
        [
            df["high"] - df["low"],
            (df["high"] - prev_close).abs(),
            (df["low"] - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    atr = tr.ewm(com=period - 1, min_periods=period).mean()
    return atr.tolist()


def calculate_all(
    closes: List[float],
    highs: Optional[List[float]] = None,
    lows: Optional[List[float]] = None,
) -> Dict:
    """Calculate all standard indicators and return as a single dict."""
    result: Dict = {
        "sma_20": calculate_sma(closes, 20),
        "sma_50": calculate_sma(closes, 50),
        "ema_12": calculate_ema(closes, 12),
        "ema_26": calculate_ema(closes, 26),
        "rsi": calculate_rsi(closes, 14),
        "macd": calculate_macd(closes),
        "bollinger": calculate_bollinger_bands(closes, 20),
    }
    if highs and lows:
        result["atr"] = calculate_atr(highs, lows, closes, 14)
    return result
