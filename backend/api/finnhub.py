"""
Async Finnhub API integration for real-time forex quotes and price data.
"""

import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Optional

import httpx

from backend.config import settings

logger = logging.getLogger(__name__)

FINNHUB_BASE_URL = "https://finnhub.io/api/v1"

# Map human-readable pairs to Finnhub symbols
PAIR_TO_SYMBOL: Dict[str, str] = {
    "EUR/USD": "OANDA:EUR_USD",
    "GBP/USD": "OANDA:GBP_USD",
    "USD/JPY": "OANDA:USD_JPY",
    "AUD/USD": "OANDA:AUD_USD",
    "USD/CAD": "OANDA:USD_CAD",
    "USD/CHF": "OANDA:USD_CHF",
    "NZD/USD": "OANDA:NZD_USD",
    "EUR/GBP": "OANDA:EUR_GBP",
}


class FinnhubClient:
    """Async wrapper around the Finnhub REST API."""

    def __init__(self) -> None:
        self._api_key = settings.finnhub_api_key
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=FINNHUB_BASE_URL,
                params={"token": self._api_key},
                timeout=10.0,
            )
        return self._client

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    async def get_forex_quote(self, pair: str) -> Optional[Dict]:
        """Fetch the latest quote for a forex pair."""
        symbol = PAIR_TO_SYMBOL.get(pair)
        if not symbol:
            logger.warning("Unknown pair: %s", pair)
            return None

        try:
            client = await self._get_client()
            resp = await client.get("/quote", params={"symbol": symbol})
            resp.raise_for_status()
            data = resp.json()
            return {
                "pair": pair,
                "bid": data.get("b", data.get("c", 0.0)),
                "ask": data.get("a", data.get("c", 0.0)),
                "mid": data.get("c", 0.0),
                "open": data.get("o", 0.0),
                "high": data.get("h", 0.0),
                "low": data.get("l", 0.0),
                "prev_close": data.get("pc", 0.0),
                "timestamp": datetime.utcnow().isoformat(),
            }
        except Exception as exc:
            logger.error("Error fetching quote for %s: %s", pair, exc)
            return _mock_quote(pair)

    async def get_all_quotes(self) -> List[Dict]:
        """Fetch quotes for all configured forex pairs concurrently."""
        tasks = [self.get_forex_quote(pair) for pair in settings.forex_pairs]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        return [r for r in results if isinstance(r, dict)]

    async def get_candles(
        self,
        pair: str,
        resolution: str = "D",
        from_ts: int = 0,
        to_ts: int = 0,
    ) -> Optional[Dict]:
        """Fetch OHLCV candle data for a forex pair."""
        symbol = PAIR_TO_SYMBOL.get(pair)
        if not symbol:
            return None

        if to_ts == 0:
            to_ts = int(datetime.utcnow().timestamp())
        if from_ts == 0:
            from_ts = to_ts - 86400 * 30  # default 30 days

        try:
            client = await self._get_client()
            resp = await client.get(
                "/forex/candle",
                params={
                    "symbol": symbol,
                    "resolution": resolution,
                    "from": from_ts,
                    "to": to_ts,
                },
            )
            resp.raise_for_status()
            return resp.json()
        except Exception as exc:
            logger.error("Error fetching candles for %s: %s", pair, exc)
            return None


def _mock_quote(pair: str) -> Dict:
    """Return a mock quote when the API is unavailable / key is missing."""
    base_prices = {
        "EUR/USD": 1.0850, "GBP/USD": 1.2650, "USD/JPY": 149.50,
        "AUD/USD": 0.6550, "USD/CAD": 1.3580, "USD/CHF": 0.8920,
        "NZD/USD": 0.6050, "EUR/GBP": 0.8580,
    }
    price = base_prices.get(pair, 1.0)
    spread = 0.0002
    import random
    variation = random.uniform(-0.0010, 0.0010)
    mid = round(price + variation, 5)
    return {
        "pair": pair,
        "bid": round(mid - spread / 2, 5),
        "ask": round(mid + spread / 2, 5),
        "mid": mid,
        "open": price,
        "high": round(mid + 0.0020, 5),
        "low": round(mid - 0.0020, 5),
        "prev_close": price,
        "timestamp": datetime.utcnow().isoformat(),
    }


# Module-level singleton
finnhub_client = FinnhubClient()
