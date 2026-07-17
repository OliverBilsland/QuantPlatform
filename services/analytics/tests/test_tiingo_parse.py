"""Verify Tiingo price parsing against the exact documented response shape."""
import sys
from datetime import date
sys.path.insert(0, "/home/claude/quanthub/services/analytics")

from app.adapters import tiingo as tiingo_mod
from app.adapters.tiingo import TiingoPriceAdapter

# Exact shape from Tiingo's published example response.
SAMPLE = [
    {
        "date": "2020-10-23T00:00:00.000Z",
        "close": 115.04, "high": 116.55, "low": 114.28, "open": 116.39,
        "volume": 82572645, "adjClose": 113.50, "adjHigh": 115.0,
        "adjLow": 112.8, "adjOpen": 114.9, "adjVolume": 82572645,
        "divCash": 0, "splitFactor": 1,
    },
    {
        "date": "2020-10-26T00:00:00.000Z",
        "close": 115.05, "high": 116.0, "low": 112.0, "open": 114.0,
        "volume": 111850700, "adjClose": 113.51, "adjHigh": 114.5,
        "adjLow": 110.5, "adjOpen": 112.5, "adjVolume": 111850700,
        "divCash": 0, "splitFactor": 1,
    },
]


class _FakeResp:
    def __init__(self, data): self._data = data
    def raise_for_status(self): pass
    def json(self): return self._data


class _FakeClient:
    def __init__(self, *a, **k): pass
    def get(self, url, params=None): return _FakeResp(SAMPLE)
    def close(self): pass


def test_tiingo_parses_bars():
    import os
    os.environ["PRICE_API_KEY"] = "test-key"
    tiingo_mod.httpx.Client = _FakeClient  # type: ignore

    a = TiingoPriceAdapter()
    bars = a.get_daily_bars("AAPL", date(2020, 10, 23), date(2020, 10, 26))

    assert len(bars) == 2
    b0 = bars[0]
    assert b0.d == date(2020, 10, 23)
    assert b0.close == 115.04
    # We map adjClose (not close) to adj_close — critical for correct returns.
    assert b0.adj_close == 113.50
    assert b0.volume == 82572645
    # Oldest-first ordering preserved.
    assert bars[0].d < bars[1].d
    print("PASS Tiingo parses bars, maps adjClose correctly, sorts oldest-first")


if __name__ == "__main__":
    test_tiingo_parses_bars()
    print("\nTiingo parser test passed.")
