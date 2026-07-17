"""Options strategy payoffs and Black-Scholes pricing.

Deterministic math behind project #2 (Options Strategy Builder). This computes
payoff diagrams and theoretical prices/greeks. It does NOT recommend a strategy
as "best" on its own — "best" depends on a market view the user supplies, and
the API layer ranks candidate strategies against that view using these payoffs.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Leg:
    kind: str        # 'call' or 'put'
    direction: str   # 'long' or 'short'
    strike: float
    premium: float   # price paid (long) or received (short), per share
    quantity: int = 1


def _intrinsic(kind: str, strike: float, spot: float) -> float:
    if kind == "call":
        return max(spot - strike, 0.0)
    if kind == "put":
        return max(strike - spot, 0.0)
    raise ValueError(f"unknown option kind: {kind}")


def leg_payoff(leg: Leg, spot_at_expiry: float) -> float:
    """Profit/loss of a single leg at expiry, per share, net of premium."""
    intrinsic = _intrinsic(leg.kind, leg.strike, spot_at_expiry)
    if leg.direction == "long":
        pnl = intrinsic - leg.premium
    elif leg.direction == "short":
        pnl = leg.premium - intrinsic
    else:
        raise ValueError(f"unknown direction: {leg.direction}")
    return pnl * leg.quantity


def strategy_payoff(legs: list[Leg], spots: list[float]) -> list[float]:
    """Total strategy P/L across a range of expiry prices."""
    return [sum(leg_payoff(leg, s) for leg in legs) for s in spots]


def breakevens(legs: list[Leg], lo: float, hi: float, step: float = 0.01) -> list[float]:
    """Find approximate breakeven spot prices by scanning for sign changes."""
    points: list[float] = []
    s = lo
    prev_s = lo
    prev = sum(leg_payoff(leg, lo) for leg in legs)
    s += step
    while s <= hi:
        cur = sum(leg_payoff(leg, s) for leg in legs)
        if prev == 0.0:
            points.append(round(prev_s, 4))
        elif (prev < 0) != (cur < 0):
            # linear interpolation to the zero crossing
            frac = prev / (prev - cur)
            points.append(round(prev_s + frac * step, 4))
        prev, prev_s = cur, s
        s += step
    return points


# --- Black-Scholes (European, no dividends) -------------------------------

def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def black_scholes_price(
    kind: str, spot: float, strike: float, t: float, r: float, sigma: float
) -> float:
    """European option price. t in years, r risk-free rate, sigma annual vol."""
    if t <= 0 or sigma <= 0:
        return _intrinsic(kind, strike, spot)
    d1 = (math.log(spot / strike) + (r + 0.5 * sigma**2) * t) / (sigma * math.sqrt(t))
    d2 = d1 - sigma * math.sqrt(t)
    if kind == "call":
        return spot * _norm_cdf(d1) - strike * math.exp(-r * t) * _norm_cdf(d2)
    if kind == "put":
        return strike * math.exp(-r * t) * _norm_cdf(-d2) - spot * _norm_cdf(-d1)
    raise ValueError(f"unknown option kind: {kind}")
