"""
Multi-timeframe (MTF) confluence signal generator.
Combines RSI, MACD, and EMA signals across several timeframes and computes
a weighted directional bias (BUY / SELL / NEUTRAL).
"""

from typing import Dict, List

from backend.ml.indicators import calculate_rsi, calculate_macd, calculate_ema

# Weight given to each timeframe (higher = more important)
TIMEFRAME_WEIGHTS: Dict[str, float] = {
    "M15": 1.0,
    "H1": 2.0,
    "H4": 3.0,
    "D1": 4.0,
}


def _signal_from_rsi(rsi: float) -> float:
    """Return +1 (buy), -1 (sell), or 0 (neutral) based on RSI."""
    if rsi < 35:
        return 1.0
    if rsi > 65:
        return -1.0
    return 0.0


def _signal_from_macd(macd: float, signal: float) -> float:
    """Return +1 (buy), -1 (sell), or 0 (neutral) based on MACD cross."""
    if macd > signal:
        return 1.0
    if macd < signal:
        return -1.0
    return 0.0


def _signal_from_ema(price: float, ema_fast: float, ema_slow: float) -> float:
    """Bullish when price > EMA fast > EMA slow; bearish when reversed."""
    if price > ema_fast > ema_slow:
        return 1.0
    if price < ema_fast < ema_slow:
        return -1.0
    return 0.0


def _compute_timeframe_signal(closes: List[float]) -> Dict:
    """Derive individual indicator signals from a list of close prices."""
    if len(closes) < 30:
        return {"signal": 0.0, "rsi": None, "macd": None, "ema_trend": None}

    rsi_vals = calculate_rsi(closes)
    macd_vals = calculate_macd(closes)
    ema_fast_vals = calculate_ema(closes, 12)
    ema_slow_vals = calculate_ema(closes, 26)

    last_rsi = next((v for v in reversed(rsi_vals) if v is not None), None)
    last_macd = next((v for v in reversed(macd_vals["macd"]) if v is not None), None)
    last_signal = next((v for v in reversed(macd_vals["signal"]) if v is not None), None)
    last_ema_fast = next((v for v in reversed(ema_fast_vals) if v is not None), None)
    last_ema_slow = next((v for v in reversed(ema_slow_vals) if v is not None), None)

    rsi_sig = _signal_from_rsi(last_rsi) if last_rsi is not None else 0.0
    macd_sig = _signal_from_macd(last_macd, last_signal) if (last_macd is not None and last_signal is not None) else 0.0
    ema_sig = _signal_from_ema(closes[-1], last_ema_fast, last_ema_slow) if (last_ema_fast and last_ema_slow) else 0.0

    combined = (rsi_sig + macd_sig + ema_sig) / 3.0
    return {
        "signal": combined,
        "rsi": last_rsi,
        "macd": last_macd,
        "ema_trend": ema_sig,
    }


def generate_mtf_signals(
    closes_by_timeframe: Dict[str, List[float]],
) -> Dict:
    """
    Compute a weighted confluence signal from multiple timeframes.

    Parameters
    ----------
    closes_by_timeframe : dict mapping timeframe label to list of close prices

    Returns
    -------
    dict with keys: direction, confidence, signal_score, timeframe_details
    """
    weighted_sum = 0.0
    weight_total = 0.0
    details: Dict[str, Dict] = {}

    for tf, closes in closes_by_timeframe.items():
        weight = TIMEFRAME_WEIGHTS.get(tf, 1.0)
        tf_result = _compute_timeframe_signal(closes)
        details[tf] = tf_result
        weighted_sum += tf_result["signal"] * weight
        weight_total += weight

    if weight_total == 0:
        return {"direction": "NEUTRAL", "confidence": 0.0, "signal_score": 0.0, "timeframe_details": details}

    score = weighted_sum / weight_total  # range [-1, +1]
    confidence = round(abs(score), 4)

    if score > 0.15:
        direction = "BUY"
    elif score < -0.15:
        direction = "SELL"
    else:
        direction = "NEUTRAL"

    return {
        "direction": direction,
        "confidence": confidence,
        "signal_score": round(score, 4),
        "timeframe_details": details,
    }
