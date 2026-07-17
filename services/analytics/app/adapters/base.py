"""Data adapter layer.

Every external data source is reached through an adapter with a fixed interface,
so the rest of the platform never depends on a specific provider. Swap the
provider by swapping the adapter; nothing downstream changes.

WHAT YOU NEED TO PROVIDE: API keys, set as environment variables (see
docs/SETUP.md for the full list). Each adapter reads its key from the
environment and fails loudly at construction if it is missing — no silent
fallback to fake data, ever.

Adapters are written against each provider's DOCUMENTED response schema. If a
provider changes its format, the adapter's parse step will raise, and you will
see it on the first real call rather than getting silently wrong numbers.
"""
from __future__ import annotations

import os
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date


class MissingCredential(RuntimeError):
    """Raised when a required API key is not configured."""


def require_env(name: str) -> str:
    val = os.environ.get(name)
    if not val:
        raise MissingCredential(
            f"Environment variable {name} is not set. "
            f"See docs/SETUP.md. Adapters never fall back to fake data."
        )
    return val


# --- Normalized data shapes the rest of the app consumes ------------------

@dataclass(frozen=True)
class PriceBar:
    d: date
    open: float
    high: float
    low: float
    close: float
    adj_close: float
    volume: int


@dataclass(frozen=True)
class FilingRef:
    form_type: str
    filed_at: date
    accession_no: str
    source_url: str


@dataclass(frozen=True)
class InsiderTxn:
    insider_name: str
    insider_title: str | None
    transaction_date: date
    code: str
    shares: float
    price: float | None
    accession_no: str


@dataclass(frozen=True)
class NewsItem:
    headline: str
    url: str
    source: str | None
    published_at: str   # ISO 8601 timestamp
    body: str | None


# --- Adapter interfaces ----------------------------------------------------

class PriceAdapter(ABC):
    @abstractmethod
    def get_daily_bars(self, ticker: str, start: date, end: date) -> list[PriceBar]:
        ...


class NewsAdapter(ABC):
    @abstractmethod
    def get_company_news(self, ticker: str, start: date, end: date) -> list[NewsItem]:
        ...


class FilingsAdapter(ABC):
    @abstractmethod
    def list_filings(self, cik: str, forms: list[str]) -> list[FilingRef]:
        ...

    @abstractmethod
    def fetch_filing_text(self, source_url: str) -> str:
        ...


class InsiderAdapter(ABC):
    @abstractmethod
    def list_insider_transactions(self, cik: str) -> list[InsiderTxn]:
        ...
