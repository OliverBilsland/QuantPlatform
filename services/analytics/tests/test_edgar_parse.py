"""Verify EDGAR filing-list parsing against a realistic submissions payload.

Network calls can't run in CI here, so we inject a fake HTTP client whose JSON
matches SEC's documented filings.recent structure (parallel arrays). This tests
the parsing logic — the part most likely to have bugs — without the network.
"""
import sys
from datetime import date
sys.path.insert(0, "/home/claude/quanthub/services/analytics")

from app.adapters import edgar
from app.adapters.edgar import EdgarAdapter, FilingRef


# Realistic shape from data.sec.gov/submissions/CIK##########.json
SAMPLE = {
    "cik": "320193",
    "name": "Apple Inc.",
    "filings": {
        "recent": {
            "accessionNumber": ["0000320193-25-000079", "0000320193-25-000070", "0000320193-25-000055"],
            "filingDate": ["2025-11-01", "2025-08-02", "2025-05-03"],
            "form": ["10-K", "10-Q", "4"],
            "primaryDocument": ["aapl-20250927.htm", "aapl-20250628.htm", "xslF345X05/wk-form4.xml"],
        }
    },
}


class _FakeResp:
    def __init__(self, data): self._data = data
    def raise_for_status(self): pass
    def json(self): return self._data


class _FakeClient:
    def __init__(self, *a, **k): pass
    def get(self, url): return _FakeResp(SAMPLE)
    def close(self): pass


def test_list_filings_parses_parallel_arrays(monkeypatch_env=True):
    # Bypass the env requirement and the real httpx client.
    import os
    os.environ["SEC_USER_AGENT"] = "QuantHub test test@example.com"
    edgar.httpx.Client = _FakeClient  # type: ignore

    a = EdgarAdapter()
    filings = a.list_filings("320193", forms=["10-K", "10-Q"])

    # Should pick up the 10-K and 10-Q, skip the Form 4.
    assert len(filings) == 2
    tenk = filings[0]
    assert tenk.form_type == "10-K"
    assert tenk.filed_at == date(2025, 11, 1)
    assert tenk.accession_no == "0000320193-25-000079"
    # URL: leading zeros stripped from CIK, dashes stripped from accession folder
    assert "edgar/data/320193/000032019325000079/aapl-20250927.htm" in tenk.source_url
    print("PASS EDGAR parses parallel arrays, filters forms, builds correct URL")
    print(f"  {tenk.source_url}")


if __name__ == "__main__":
    test_list_filings_parses_parallel_arrays()
    print("\nEDGAR parsing test passed.")
