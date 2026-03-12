"""
Economic calendar events with impact levels, forecast vs actual data.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional

import httpx

from backend.config import settings

logger = logging.getLogger(__name__)


class CalendarClient:
    """Fetches economic calendar events from Finnhub."""

    def __init__(self) -> None:
        self._api_key = settings.finnhub_api_key
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url="https://finnhub.io/api/v1",
                params={"token": self._api_key},
                timeout=10.0,
            )
        return self._client

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    async def get_events(
        self,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
    ) -> List[Dict]:
        """Return upcoming economic events within the specified date range."""
        if not from_date:
            from_date = datetime.utcnow().strftime("%Y-%m-%d")
        if not to_date:
            to_date = (datetime.utcnow() + timedelta(days=7)).strftime("%Y-%m-%d")

        try:
            client = await self._get_client()
            resp = await client.get(
                "/calendar/economic",
                params={"from": from_date, "to": to_date},
            )
            resp.raise_for_status()
            events = resp.json().get("economicCalendar", [])
            return [_format_event(e) for e in events]
        except Exception as exc:
            logger.error("Error fetching economic calendar: %s", exc)
            return _mock_events()


def _format_event(event: Dict) -> Dict:
    """Normalise a Finnhub calendar event."""
    impact_map = {"1": "LOW", "2": "MEDIUM", "3": "HIGH"}
    return {
        "title": event.get("event", ""),
        "country": event.get("country", ""),
        "currency": _country_to_currency(event.get("country", "")),
        "impact": impact_map.get(str(event.get("impact", "1")), "LOW"),
        "forecast": str(event.get("estimate", "")),
        "previous": str(event.get("prev", "")),
        "actual": str(event.get("actual", "")),
        "event_time": event.get("time", ""),
    }


def _country_to_currency(country: str) -> str:
    mapping = {
        "US": "USD", "EU": "EUR", "GB": "GBP", "JP": "JPY",
        "AU": "AUD", "CA": "CAD", "CH": "CHF", "NZ": "NZD",
        "DE": "EUR", "FR": "EUR",
    }
    return mapping.get(country.upper(), country)


def _mock_events() -> List[Dict]:
    base = datetime.utcnow()
    return [
        {
            "title": "US Non-Farm Payrolls",
            "country": "US", "currency": "USD", "impact": "HIGH",
            "forecast": "185K", "previous": "199K", "actual": "",
            "event_time": (base + timedelta(days=1)).isoformat(),
        },
        {
            "title": "ECB Interest Rate Decision",
            "country": "EU", "currency": "EUR", "impact": "HIGH",
            "forecast": "4.50%", "previous": "4.50%", "actual": "",
            "event_time": (base + timedelta(days=2)).isoformat(),
        },
        {
            "title": "UK CPI y/y",
            "country": "GB", "currency": "GBP", "impact": "MEDIUM",
            "forecast": "2.2%", "previous": "2.5%", "actual": "",
            "event_time": (base + timedelta(days=3)).isoformat(),
        },
        {
            "title": "BOJ Policy Rate",
            "country": "JP", "currency": "JPY", "impact": "HIGH",
            "forecast": "0.10%", "previous": "0.10%", "actual": "",
            "event_time": (base + timedelta(days=4)).isoformat(),
        },
        {
            "title": "US Initial Jobless Claims",
            "country": "US", "currency": "USD", "impact": "MEDIUM",
            "forecast": "215K", "previous": "220K", "actual": "",
            "event_time": (base + timedelta(days=1, hours=2)).isoformat(),
        },
    ]


# Module-level singleton
calendar_client = CalendarClient()
