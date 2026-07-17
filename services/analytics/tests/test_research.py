"""Verify the research layer's caching and structuring logic with mocks.

No live API key needed: we inject a fake LLM and an in-memory cache. This tests
the parts WE wrote (cache hit/miss, content hashing, persistence) rather than
the model itself.
"""
import sys
sys.path.insert(0, "/home/claude/quanthub/services/analytics")

from app.modules.research import (
    ResearchService, SummaryKind, content_hash,
)


class FakeLLM:
    def __init__(self):
        self.calls = 0
    def complete_json(self, system, user):
        self.calls += 1
        return {"summary": f"analysis of {user[:10]}", "key_risks": ["r1"]}


class MemoryCache:
    def __init__(self):
        self.store = {}
    def get(self, kind, source_hash):
        return self.store.get((kind, source_hash))
    def put(self, kind, source_hash, model, company_id, content):
        self.store[(kind, source_hash)] = content


def test_cache_miss_then_hit():
    llm, cache = FakeLLM(), MemoryCache()
    svc = ResearchService(llm=llm, cache=cache, model_name="test-model")

    # First call: cache miss, hits the LLM once.
    r1 = svc.summarize(SummaryKind.FILING, "Apple 10-K risk factors ...")
    assert r1["cached"] is False
    assert llm.calls == 1
    assert r1["content"]["key_risks"] == ["r1"]

    # Identical input: cache hit, LLM NOT called again.
    r2 = svc.summarize(SummaryKind.FILING, "Apple 10-K risk factors ...")
    assert r2["cached"] is True
    assert llm.calls == 1, "LLM should not be called on cache hit"
    print("PASS cache miss then hit (LLM called exactly once)")


def test_different_input_misses_cache():
    llm, cache = FakeLLM(), MemoryCache()
    svc = ResearchService(llm=llm, cache=cache, model_name="test-model")
    svc.summarize(SummaryKind.FILING, "text A")
    svc.summarize(SummaryKind.FILING, "text B")
    assert llm.calls == 2
    print("PASS different input -> separate LLM calls")


def test_same_text_different_kind_separate_cache():
    # Same text under two kinds must not collide.
    h1 = content_hash(SummaryKind.FILING, "same text")
    h2 = content_hash(SummaryKind.NEWS_DIGEST, "same text")
    assert h1 != h2
    print("PASS content hash separates kinds")


if __name__ == "__main__":
    test_cache_miss_then_hit()
    test_different_input_misses_cache()
    test_same_text_different_kind_separate_cache()
    print("\nAll research-layer tests passed.")
