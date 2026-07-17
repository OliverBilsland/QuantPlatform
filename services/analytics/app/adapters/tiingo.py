"""Tiingo end-of-day price adapter.

Endpoint (confirmed against Tiingo's REST docs):
  GET https://api.tiingo.com/tiingo/daily/{ticker}/prices
      ?startDate=YYYY-MM-DD&endDate=YYYY-MM-DD&token=...

Response: JSON array, one object per trading day, with fields:
  date, open, high, low, close, volume,
  adjOpen, adjHigh, adjLow, adjClose, adjVolume, divCash, splitFactor

We map adjClose -> our PriceBar.adj_close (this is the split/dividend-adjusted
series the portfolio and earnings modules need for correct returns). The token
goes in the query string per Tiingo's docs; reads PRICE_API_KEY from the env.
"""
from __future__ import annotations

from datetime import date, datetime

import httpx

from .base import PriceAdapter, PriceBar, require_env

BASE = "https://api.tiingo.com/tiingo/daily/{ticker}/prices"


class TiingoPriceAdapter(PriceAdapter):
    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key or require_env("PRICE_API_KEY")
        self._client = httpx.Client(
            headers={"Content-Type": "application/json"},
            timeout=30.0,
        )

    def get_daily_bars(self, ticker: str, start: date, end: date) -> list[PriceBar]:
        url = BASE.format(ticker=ticker.lower())
        resp = self._client.get(url, params={
            "startDate": start.isoformat(),
            "endDate": end.isoformat(),
            "token": self.api_key,
            "resampleFreq": "daily",
        })
        resp.raise_for_status()
        rows = resp.json()
        bars: list[PriceBar] = []
        for r in rows:
            # date comes as ISO 8601 with time/zone, e.g. "2020-10-23T00:00:00.000Z"
            d = datetime.fromisoformat(r["date"].replace("Z", "+00:00")).date()
            bars.append(PriceBar(
                d=d,
                open=float(r["open"]),
                high=float(r["high"]),
                low=float(r["low"]),
                close=float(r["close"]),
                adj_close=float(r["adjClose"]),
                volume=int(r["volume"]),
            ))
        # Tiingo returns oldest-first already, but sort defensively.
        bars.sort(key=lambda b: b.d)
        return bars

    def close(self) -> None:
        self._client.close()
