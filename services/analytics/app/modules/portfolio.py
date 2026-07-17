"""Portfolio risk metrics.

Deterministic statistics behind project #5 (Portfolio Risk Dashboard):
annualized volatility, beta vs a benchmark, sector concentration. Inputs are
return series; this module does not fetch prices.
"""
from __future__ import annotations

import math

TRADING_DAYS = 252


def daily_returns(adj_closes: list[float]) -> list[float]:
    """Simple daily returns from a price series."""
    if len(adj_closes) < 2:
        return []
    return [
        adj_closes[i] / adj_closes[i - 1] - 1.0
        for i in range(1, len(adj_closes))
    ]


def _mean(xs: list[float]) -> float:
    return sum(xs) / len(xs)


def annualized_volatility(returns: list[float]) -> float:
    """Sample-std of daily returns, scaled by sqrt(252)."""
    n = len(returns)
    if n < 2:
        return 0.0
    mu = _mean(returns)
    var = sum((r - mu) ** 2 for r in returns) / (n - 1)  # sample variance
    return math.sqrt(var) * math.sqrt(TRADING_DAYS)


def beta(asset_returns: list[float], benchmark_returns: list[float]) -> float:
    """Beta = cov(asset, benchmark) / var(benchmark), over aligned series."""
    n = min(len(asset_returns), len(benchmark_returns))
    if n < 2:
        return 0.0
    a = asset_returns[-n:]
    b = benchmark_returns[-n:]
    ma, mb = _mean(a), _mean(b)
    cov = sum((a[i] - ma) * (b[i] - mb) for i in range(n)) / (n - 1)
    var_b = sum((b[i] - mb) ** 2 for i in range(n)) / (n - 1)
    if var_b == 0:
        return 0.0
    return cov / var_b


def portfolio_beta(
    weights: list[float], betas: list[float]
) -> float:
    """Weighted-average beta. Weights should sum to ~1."""
    if len(weights) != len(betas):
        raise ValueError("weights and betas length mismatch")
    return sum(w * b for w, b in zip(weights, betas))


def herfindahl(weights: list[float]) -> float:
    """Herfindahl-Hirschman concentration index of position weights.

    1.0 = everything in one name; 1/n = perfectly equal-weighted across n.
    A simple, honest diversification gauge.
    """
    return sum(w * w for w in weights)


def sector_exposure(
    weights: list[float], sectors: list[str]
) -> dict[str, float]:
    """Fraction of portfolio weight in each sector."""
    out: dict[str, float] = {}
    for w, s in zip(weights, sectors):
        out[s] = out.get(s, 0.0) + w
    return out
