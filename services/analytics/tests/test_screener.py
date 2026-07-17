"""Verify screener ratios against hand calculations."""
import math
import sys
sys.path.insert(0, "/home/claude/quanthub/services/analytics")

from app.modules.screener import (
    roic, fcf_growth, ev_to_ebit, price_to_fcf, ScreenCriterion, passes,
)


def test_roic():
    # EBIT 200, tax 25%, invested capital 1000 -> NOPAT 150 -> 15%
    assert math.isclose(roic(200, 0.25, 1000), 0.15)
    assert roic(200, 0.25, 0) is None       # undefined
    assert roic(200, 0.25, -500) is None
    print("PASS ROIC")


def test_fcf_growth():
    # 100 -> 200 over 1 period = 100% growth
    assert math.isclose(fcf_growth([100, 200]), 1.0)
    # 100 -> 121 over 2 periods = 10% CAGR
    assert math.isclose(fcf_growth([100, 110, 121]), 0.10, rel_tol=1e-9)
    assert fcf_growth([-10, 50]) is None    # starts negative
    assert fcf_growth([100]) is None         # too short
    print("PASS FCF growth CAGR")


def test_ev_multiples():
    # mcap 1000, debt 200, cash 100, ebit 150 -> EV 1100 -> 7.333x
    assert math.isclose(ev_to_ebit(1000, 200, 100, 150), 1100/150, rel_tol=1e-9)
    assert ev_to_ebit(1000, 200, 100, 0) is None
    assert math.isclose(price_to_fcf(1000, 50), 20.0)
    assert price_to_fcf(1000, -5) is None
    print("PASS EV/EBIT and P/FCF")


def test_criteria():
    c = ScreenCriterion("roic", ">=", 0.15)
    assert passes(0.20, c) is True
    assert passes(0.10, c) is False
    assert passes(None, c) is False          # undefined never passes
    print("PASS screen criteria including None handling")


if __name__ == "__main__":
    test_roic()
    test_fcf_growth()
    test_ev_multiples()
    test_criteria()
    print("\nAll screener tests passed.")


def test_screen_endpoint_detail():
    """The enriched /screen endpoint reports per-criterion pass/fail."""
    import sys
    sys.path.insert(0, "/home/claude/quanthub/services/analytics")
    from fastapi.testclient import TestClient
    from app.main import app
    c = TestClient(app)
    r = c.post("/screen", json={
        "universe": [
            {"ticker": "AAA", "roic": 0.22, "fcf_growth": 0.15},
            {"ticker": "BBB", "roic": 0.09, "fcf_growth": 0.20},
        ],
        "criteria": [
            {"metric": "roic", "op": ">=", "value": 0.15},
            {"metric": "fcf_growth", "op": ">=", "value": 0.10},
        ],
    })
    d = r.json()
    assert d["passing_tickers"] == ["AAA"]
    assert d["total"] == 2 and d["count"] == 1
    rows = {row["ticker"]: row for row in d["rows"]}
    assert rows["BBB"]["checks"] == {"roic": False, "fcf_growth": True}
    print("PASS /screen endpoint returns per-criterion detail")
