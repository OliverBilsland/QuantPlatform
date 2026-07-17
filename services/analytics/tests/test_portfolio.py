"""Verify portfolio metrics against numpy reference implementations."""
import math
import sys
sys.path.insert(0, "/home/claude/quanthub/services/analytics")

import numpy as np

from app.modules.portfolio import (
    daily_returns, annualized_volatility, beta, portfolio_beta,
    herfindahl, sector_exposure, TRADING_DAYS,
)


def test_volatility_matches_numpy():
    prices = [100, 101, 99, 102, 103, 98, 105, 104]
    rets = daily_returns(prices)
    np_rets = np.diff(prices) / np.array(prices[:-1])
    assert np.allclose(rets, np_rets)
    # numpy sample std (ddof=1) annualized
    expected = np.std(np_rets, ddof=1) * math.sqrt(TRADING_DAYS)
    assert math.isclose(annualized_volatility(rets), expected, rel_tol=1e-12)
    print("PASS annualized volatility matches numpy")


def test_beta_matches_numpy():
    rng = np.random.default_rng(42)
    bench = rng.normal(0, 0.01, 200)
    asset = 1.3 * bench + rng.normal(0, 0.002, 200)
    cov = np.cov(asset, bench, ddof=1)
    expected = cov[0, 1] / cov[1, 1]
    got = beta(list(asset), list(bench))
    assert math.isclose(got, expected, rel_tol=1e-12), (got, expected)
    print(f"PASS beta matches numpy (got {got:.4f}, ~1.3 as constructed)")


def test_portfolio_beta_and_concentration():
    assert math.isclose(portfolio_beta([0.5, 0.5], [1.0, 2.0]), 1.5)
    # equal weight 4 names -> HHI = 4 * 0.25^2 = 0.25
    assert math.isclose(herfindahl([0.25] * 4), 0.25)
    # all in one name -> HHI = 1.0
    assert math.isclose(herfindahl([1.0]), 1.0)
    print("PASS portfolio beta & Herfindahl concentration")


def test_sector_exposure():
    exp = sector_exposure([0.3, 0.3, 0.4], ["Tech", "Tech", "Energy"])
    assert math.isclose(exp["Tech"], 0.6)
    assert math.isclose(exp["Energy"], 0.4)
    print("PASS sector exposure aggregation")


if __name__ == "__main__":
    test_volatility_matches_numpy()
    test_beta_matches_numpy()
    test_portfolio_beta_and_concentration()
    test_sector_exposure()
    print("\nAll portfolio tests passed.")


def test_portfolio_endpoint():
    """End-to-end /portfolio/analyze with hand-checkable constructed betas."""
    import sys
    sys.path.insert(0, "/home/claude/quanthub/services/analytics")
    import numpy as np
    from fastapi.testclient import TestClient
    from app.main import app
    c = TestClient(app)

    rng = np.random.default_rng(7)
    bench_rets = rng.normal(0.0003, 0.01, 60)
    def path(rets, start=100.0):
        p = [start]
        for r in rets:
            p.append(p[-1] * (1 + r))
        return p
    bench = path(bench_rets)
    a = path(bench_rets * 1.0)   # beta exactly 1.0
    b = path(bench_rets * 1.5)   # beta exactly 1.5

    r = c.post("/portfolio/analyze", json={
        "holdings": [
            {"ticker": "AAA", "shares": 100, "price": 50, "sector": "Tech", "price_history": a},
            {"ticker": "BBB", "shares": 50, "price": 100, "sector": "Energy", "price_history": b},
        ],
        "benchmark_history": bench,
    })
    d = r.json()
    assert r.status_code == 200
    betas = [p["beta"] for p in d["positions"]]
    assert abs(betas[0] - 1.0) < 1e-6
    assert abs(betas[1] - 1.5) < 1e-6
    assert abs(d["portfolio_beta"] - 1.25) < 1e-6
    assert abs(d["concentration_hhi"] - 0.5) < 1e-9
    assert abs(d["effective_positions"] - 2.0) < 1e-9
    print("PASS /portfolio/analyze endpoint (betas, weights, HHI verified)")
