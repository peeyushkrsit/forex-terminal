"""
NewsAPI integration with sentiment-tagged articles and currency filtering.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional

import httpx

from backend.config import settings

logger = logging.getLogger(__name__)

NEWS_API_BASE = "https://newsapi.org/v2"

# Map currency codes to search keywords
CURRENCY_KEYWORDS: Dict[str, List[str]] = {
    "USD": ["US dollar", "Federal Reserve", "Fed", "USD"],
    "EUR": ["Euro", "ECB", "European Central Bank", "EUR"],
    "GBP": ["British pound", "Bank of England", "GBP", "sterling"],
    "JPY": ["Japanese yen", "Bank of Japan", "BOJ", "JPY"],
    "AUD": ["Australian dollar", "RBA", "Reserve Bank Australia", "AUD"],
    "CAD": ["Canadian dollar", "Bank of Canada", "CAD"],
    "CHF": ["Swiss franc", "SNB", "Swiss National Bank", "CHF"],
    "NZD": ["New Zealand dollar", "RBNZ", "NZD"],
}


class NewsClient:
    """Async wrapper around the NewsAPI REST API."""

    def __init__(self) -> None:
        self._api_key = settings.news_api_key
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=NEWS_API_BASE,
                headers={"X-Api-Key": self._api_key},
                timeout=10.0,
            )
        return self._client

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    async def get_forex_news(
        self, currency: Optional[str] = None, page_size: int = 20
    ) -> List[Dict]:
        """Fetch recent forex news, optionally filtered by currency."""
        if currency and currency in CURRENCY_KEYWORDS:
            query = " OR ".join(CURRENCY_KEYWORDS[currency][:2])
        else:
            query = "forex OR currency trading OR central bank"

        from_date = (datetime.utcnow() - timedelta(days=2)).strftime("%Y-%m-%d")

        try:
            client = await self._get_client()
            resp = await client.get(
                "/everything",
                params={
                    "q": query,
                    "from": from_date,
                    "language": "en",
                    "sortBy": "publishedAt",
                    "pageSize": page_size,
                },
            )
            resp.raise_for_status()
            articles = resp.json().get("articles", [])
            return [_format_article(a, currency) for a in articles]
        except Exception as exc:
            logger.error("Error fetching news: %s", exc)
            return _mock_news(currency)


def _format_article(article: Dict, currency: Optional[str]) -> Dict:
    return {
        "title": article.get("title", ""),
        "description": article.get("description", ""),
        "url": article.get("url", ""),
        "source": article.get("source", {}).get("name", ""),
        "currency": currency,
        "published_at": article.get("publishedAt", ""),
        "sentiment": None,  # populated by ML sentiment module
        "sentiment_score": 0.0,
    }


def _mock_news(currency: Optional[str]) -> List[Dict]:
    headlines = [
        ("Fed holds rates steady as inflation cools", "neutral"),
        ("EUR/USD consolidates ahead of ECB meeting", "neutral"),
        ("Strong US jobs data boosts dollar", "positive"),
        ("GBP weakens on soft UK GDP figures", "negative"),
        ("BOJ signals possible rate hike in Q2", "positive"),
        ("AUD rallies on China trade data beat", "positive"),
    ]
    return [
        {
            "title": h,
            "description": h,
            "url": "#",
            "source": "Mock News",
            "currency": currency,
            "published_at": datetime.utcnow().isoformat(),
            "sentiment": s,
            "sentiment_score": 0.5 if s == "positive" else (-0.5 if s == "negative" else 0.0),
        }
        for h, s in headlines
    ]


# Module-level singleton
news_client = NewsClient()
