"""
Volume Profile analysis: Point of Control (POC) and Value Area calculation.
"""

from typing import Dict, List, Tuple

import numpy as np


def calculate_volume_profile(
    prices: List[float],
    volumes: List[float],
    num_bins: int = 50,
) -> Dict:
    """
    Build a volume profile histogram, then derive:
    - POC (Point of Control): price with highest volume
    - Value Area High (VAH): upper boundary of the 70 % value area
    - Value Area Low (VAL): lower boundary of the 70 % value area
    """
    if not prices or not volumes or len(prices) != len(volumes):
        return {}

    prices_arr = np.array(prices, dtype=float)
    volumes_arr = np.array(volumes, dtype=float)

    price_min, price_max = prices_arr.min(), prices_arr.max()
    if price_max == price_min:
        return {"poc": float(price_min), "vah": float(price_min), "val": float(price_min), "profile": []}

    bin_edges = np.linspace(price_min, price_max, num_bins + 1)
    bin_volumes = np.zeros(num_bins)

    for price, vol in zip(prices_arr, volumes_arr):
        idx = int((price - price_min) / (price_max - price_min) * (num_bins - 1))
        idx = max(0, min(idx, num_bins - 1))
        bin_volumes[idx] += vol

    poc_idx = int(np.argmax(bin_volumes))
    poc_price = float((bin_edges[poc_idx] + bin_edges[poc_idx + 1]) / 2)

    # Value Area: expand from POC until 70 % of total volume is covered
    total_vol = bin_volumes.sum()
    target_vol = total_vol * 0.70
    covered_vol = bin_volumes[poc_idx]
    low_idx, high_idx = poc_idx, poc_idx

    while covered_vol < target_vol:
        can_expand_low = low_idx > 0
        can_expand_high = high_idx < num_bins - 1

        if not can_expand_low and not can_expand_high:
            break

        add_low = bin_volumes[low_idx - 1] if can_expand_low else -1.0
        add_high = bin_volumes[high_idx + 1] if can_expand_high else -1.0

        if add_high >= add_low:
            high_idx += 1
            covered_vol += bin_volumes[high_idx]
        else:
            low_idx -= 1
            covered_vol += bin_volumes[low_idx]

    vah = float((bin_edges[high_idx] + bin_edges[high_idx + 1]) / 2)
    val = float((bin_edges[low_idx] + bin_edges[low_idx + 1]) / 2)

    profile = [
        {
            "price": float((bin_edges[i] + bin_edges[i + 1]) / 2),
            "volume": float(bin_volumes[i]),
        }
        for i in range(num_bins)
    ]

    return {
        "poc": poc_price,
        "vah": vah,
        "val": val,
        "profile": profile,
    }
