"""Hedge-fund-style screening metrics.

Deterministic financial ratios behind projects #9 (Hedge Fund Screener) and the
fundamental side of #4 (Insider Tracker). These compute the metrics; the SQL
filter layer in the API applies thresholds the user chooses.
"""
from __future__ import annotations

from dataclasses import dataclass


def roic(ebit: float, tax_rate: float, invested_capital: float) -> float | None:
    """Return on invested capital = NOPAT / invested capital.

    NOPAT = EBIT * (1 - tax_rate). Returns None when invested capital is zero
    or negative (ratio is meaningless), so the screener can exclude rather than
    show a spurious number.
    """
    if invested_capital <= 0:
        return None
    nopat = ebit * (1.0 - tax_rate)
    return nopat / invested_capital


def fcf_growth(fcf_series: list[float]) -> float | None:
    """Compound annual growth rate of free cash flow across the series.

    Requires the first value to be positive; FCF that starts at or below zero
    has no meaningful CAGR, so this returns None for the screener to skip.
    """
    if len(fcf_series) < 2 or fcf_series[0] <= 0:
        return None
    periods = len(fcf_series) - 1
    ratio = fcf_series[-1] / fcf_series[0]
    if ratio <= 0:
        return None  # ended negative; CAGR undefined
    return ratio ** (1.0 / periods) - 1.0


def ev_to_ebit(
    market_cap: float, total_debt: float, cash: float, ebit: float
) -> float | None:
    """Enterprise value / EBIT. None when EBIT <= 0 (multiple not meaningful)."""
    if ebit <= 0:
        return None
    ev = market_cap + total_debt - cash
    return ev / ebit


def price_to_fcf(market_cap: float, fcf: float) -> float | None:
    if fcf <= 0:
        return None
    return market_cap / fcf


@dataclass(frozen=True)
class ScreenCriterion:
    """One filter: a metric name, comparison operator, and threshold."""
    metric: str
    op: str       # '>=', '<=', '>', '<', '=='
    value: float


def passes(metric_value: float | None, crit: ScreenCriterion) -> bool:
    """Whether a single metric value satisfies a criterion.

    A None metric (undefined ratio) never passes — we don't guess.
    """
    if metric_value is None:
        return False
    ops = {
        ">=": metric_value >= crit.value,
        "<=": metric_value <= crit.value,
        ">": metric_value > crit.value,
        "<": metric_value < crit.value,
        "==": metric_value == crit.value,
    }
    if crit.op not in ops:
        raise ValueError(f"unknown operator: {crit.op}")
    return ops[crit.op]
