"""Tiingo news adapter.

Endpoint (confirmed against Tiingo's news docs):
  GET https://api.tiingo.com/tiingo/news
      ?tickers=AAPL&startDate=YYYY-MM-DD&endDate=YYYY-MM-DD
      &sortBy=publishedDate&limit=100&token=...

Response: JSON array of articles with fields:
  title, url, source, description, tags, tickers, publishedDate, crawlDate, id

Mapped to our NewsItem. Uses the same Tiingo token as prices, so the platform
needs only ONE market-data key (PRICE_API_KEY) for both prices and news.
"""
from __future__ import annotations

from datetime import date

import httpx

from .base import NewsAdapter, NewsItem, require_env

NEWS_URL = "https://api.tiingo.com/tiingo/news"


class TiingoNewsAdapter(NewsAdapter):
    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key or require_env("PRICE_API_KEY")
        self._client = httpx.Client(
            headers={"Content-Type": "application/json"},
            timeout=30.0,
        )

    def get_company_news(
        self, ticker: str, start: date, end: date, limit: int = 100
    ) -> list[NewsItem]:
        resp = self._client.get(NEWS_URL, params={
            "tickers": ticker.lower(),
            "startDate": start.isoformat(),
            "endDate": end.isoformat(),
            "sortBy": "publishedDate",
            "limit": limit,
            "token": self.api_key,
        })
        resp.raise_for_status()
        items: list[NewsItem] = []
        for a in resp.json():
            items.append(NewsItem(
                headline=a["title"],
                url=a["url"],
                source=a.get("source"),
                published_at=a["publishedDate"],
                body=a.get("description"),
            ))
        return items

    def close(self) -> None:
        self._client.close()
