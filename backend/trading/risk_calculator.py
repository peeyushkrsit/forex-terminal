"""
Position sizing and risk/reward analysis for forex trades.
"""

from typing import Dict, Optional


def calculate_position_size(
    account_balance: float,
    risk_percent: float,
    entry_price: float,
    stop_loss_price: float,
    pip_value: float = 10.0,
    lot_size_units: float = 100000.0,
) -> Dict:
    """
    Compute lot size based on account risk parameters.

    Parameters
    ----------
    account_balance  : total account equity
    risk_percent     : percentage of account to risk (e.g. 1.0 for 1 %)
    entry_price      : planned entry price
    stop_loss_price  : stop loss price
    pip_value        : value of 1 pip per standard lot in account currency
    lot_size_units   : units per standard lot (default 100 000)

    Returns
    -------
    dict with lot_size, risk_amount, pip_distance, position_units
    """
    risk_amount = account_balance * (risk_percent / 100.0)
    pip_distance = abs(entry_price - stop_loss_price) / 0.0001
    if pip_distance == 0:
        return {"error": "stop_loss cannot equal entry_price"}

    lot_size = risk_amount / (pip_distance * pip_value)
    position_units = lot_size * lot_size_units

    return {
        "lot_size": round(lot_size, 2),
        "risk_amount": round(risk_amount, 2),
        "pip_distance": round(pip_distance, 1),
        "position_units": round(position_units, 0),
        "risk_percent": risk_percent,
    }


def calculate_risk_reward(
    entry_price: float,
    stop_loss_price: float,
    take_profit_price: float,
) -> Dict:
    """
    Calculate the risk/reward ratio for a trade setup.

    Returns
    -------
    dict with risk_pips, reward_pips, rr_ratio, is_valid (rr >= 1.5)
    """
    risk_pips = abs(entry_price - stop_loss_price) / 0.0001
    reward_pips = abs(take_profit_price - entry_price) / 0.0001
    if risk_pips == 0:
        return {"error": "risk_pips cannot be zero"}

    rr_ratio = reward_pips / risk_pips
    return {
        "risk_pips": round(risk_pips, 1),
        "reward_pips": round(reward_pips, 1),
        "rr_ratio": round(rr_ratio, 2),
        "is_valid": rr_ratio >= 1.5,
    }


def validate_stop_loss(
    direction: str,
    entry_price: float,
    stop_loss_price: float,
    max_pips: float = 100.0,
) -> Dict:
    """
    Ensure stop loss is on the correct side of the entry and within limits.

    Returns
    -------
    dict with is_valid, reason, pip_distance
    """
    pip_distance = abs(entry_price - stop_loss_price) / 0.0001

    if direction.upper() == "BUY" and stop_loss_price >= entry_price:
        return {"is_valid": False, "reason": "SL must be below entry for BUY", "pip_distance": pip_distance}
    if direction.upper() == "SELL" and stop_loss_price <= entry_price:
        return {"is_valid": False, "reason": "SL must be above entry for SELL", "pip_distance": pip_distance}
    if pip_distance > max_pips:
        return {
            "is_valid": False,
            "reason": f"SL distance {pip_distance:.1f} pips exceeds maximum {max_pips} pips",
            "pip_distance": pip_distance,
        }

    return {"is_valid": True, "reason": "OK", "pip_distance": round(pip_distance, 1)}
