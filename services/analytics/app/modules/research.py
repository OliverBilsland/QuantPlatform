"""LLM research layer — projects #1, #3, #7, #10.

One service powers four features because they are all "structured text in,
structured judgment out":
  * #1 AI Stock Research  -> bull/bear case from financials + filing + news
  * #3 SEC Filing Analyzer -> risks / opportunities / financial insights from a 10-K/10-Q
  * #7 News Summarizer     -> market-moving digest with sentiment
  * #10 Trading Journal    -> feedback on execution, psychology, risk, recurring mistakes

Design rules that keep this honest and cheap:
  1. CACHING. Every call is keyed by sha256(kind + exact input text). Identical
     input never costs a second API call — it reads from ai_summaries. The 10-K
     of a megacap is huge; re-summarizing it on every page load would be absurd.
  2. STRUCTURED OUTPUT. The model is instructed to return strict JSON matching a
     schema per kind, and we parse it. No free-text blobs the frontend has to
     regex.
  3. NO SILENT FAILURE. Missing API key raises; a malformed model response
     raises. We never invent a summary.
  4. GROUNDING. Prompts forbid the model from inventing figures not present in
     the supplied text. We can't make the model perfect, but we can constrain it
     and we label output as model-generated.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from enum import Enum
from typing import Any, Protocol

from app.adapters.base import require_env


class SummaryKind(str, Enum):
    FILING = "filing"
    NEWS_DIGEST = "news_digest"
    BULL_BEAR = "bull_bear"
    TRADE_REVIEW = "trade_review"


def content_hash(kind: SummaryKind, text: str) -> str:
    h = hashlib.sha256()
    h.update(kind.value.encode())
    h.update(b"\x00")
    h.update(text.encode())
    return h.hexdigest()


# --- Cache protocol: the DB layer implements this -------------------------

class SummaryCache(Protocol):
    def get(self, kind: str, source_hash: str) -> dict | None: ...
    def put(self, kind: str, source_hash: str, model: str,
            company_id: int | None, content: dict) -> None: ...


# --- LLM client protocol: lets us swap providers / mock in tests ----------

class LLMClient(Protocol):
    def complete_json(self, system: str, user: str) -> dict:
        """Return parsed JSON from the model. Raises on malformed output."""
        ...


# Per-kind system prompts. Each demands strict JSON and forbids fabrication.

_SCHEMAS: dict[SummaryKind, str] = {
    SummaryKind.FILING: (
        "You analyze SEC filings. Return ONLY valid JSON with keys: "
        '"key_risks" (array of strings), "growth_opportunities" (array of strings), '
        '"financial_insights" (array of strings), "summary" (string). '
        "Use ONLY information present in the provided filing text. "
        "Do not invent figures. If something is not in the text, omit it."
    ),
    SummaryKind.NEWS_DIGEST: (
        "You summarize financial news. Return ONLY valid JSON with keys: "
        '"market_moving_events" (array of {headline, why_it_matters}), '
        '"overall_sentiment" (one of "bullish","bearish","neutral"), '
        '"summary" (string). Base sentiment only on the supplied articles.'
    ),
    SummaryKind.BULL_BEAR: (
        "You are an equity analyst. Return ONLY valid JSON with keys: "
        '"bull_case" (array of strings), "bear_case" (array of strings), '
        '"key_metrics" (object), "summary" (string). '
        "Ground every point in the supplied financials, filing excerpts, and news. "
        "Do not fabricate numbers. This is analysis, not investment advice."
    ),
    SummaryKind.TRADE_REVIEW: (
        "You are a trading coach reviewing a trader's logged trades. Return ONLY "
        'valid JSON with keys: "execution_feedback" (array), "psychology_notes" '
        '(array), "risk_management" (array), "recurring_mistakes" (array), '
        '"summary" (string). Be specific and reference the trades provided. '
        "Be constructive and honest; do not encourage reckless risk-taking."
    ),
}


@dataclass
class ResearchService:
    llm: LLMClient
    cache: SummaryCache
    model_name: str

    def summarize(
        self,
        kind: SummaryKind,
        text: str,
        company_id: int | None = None,
    ) -> dict[str, Any]:
        key = content_hash(kind, text)
        cached = self.cache.get(kind.value, key)
        if cached is not None:
            return {"cached": True, "content": cached}

        system = _SCHEMAS[kind]
        result = self.llm.complete_json(system=system, user=text)
        # Persist for reuse. The DB layer is responsible for the UNIQUE
        # (kind, source_hash) upsert.
        self.cache.put(kind.value, key, self.model_name, company_id, result)
        return {"cached": False, "content": result}


# --- A concrete Anthropic-backed LLM client -------------------------------

class AnthropicJSONClient:
    """Calls the Anthropic Messages API and parses a JSON object from the reply.

    Reads ANTHROPIC_API_KEY from the environment. Raises MissingCredential if
    absent. Strips markdown fences before parsing, and raises ValueError if the
    model did not return parseable JSON — never returns a fabricated dict.
    """

    def __init__(self, model: str = "claude-sonnet-4-6") -> None:
        self.api_key = require_env("ANTHROPIC_API_KEY")
        self.model = model
        # Imported lazily so the module loads without the SDK installed.
        from anthropic import Anthropic
        self._client = Anthropic(api_key=self.api_key)

    def complete_json(self, system: str, user: str) -> dict:
        msg = self._client.messages.create(
            model=self.model,
            max_tokens=2000,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        text = "".join(
            block.text for block in msg.content if getattr(block, "type", "") == "text"
        )
        cleaned = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError as e:
            raise ValueError(
                f"Model did not return valid JSON: {e}. Raw: {text[:200]}"
            )
        if not isinstance(parsed, dict):
            raise ValueError("Model returned JSON but not an object")
        return parsed
