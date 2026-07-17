"""Discounted Cash Flow valuation.

Everything here is deterministic: given the same assumptions you get the same
number, every time. There is no data fetching and no model — this is the math
that project #8 (DCF Valuation Calculator) is built on.

The valuation is only as good as the assumptions the user supplies. That is a
property of DCF itself, not of this code; the UI surfaces every assumption so
"garbage in" is never disguised as precision.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DCFAssumptions:
    base_fcf: float            # most recent free cash flow (currency units)
    growth_rates: list[float]  # explicit-period annual growth, one per year, e.g. [0.12, 0.10, 0.08]
    terminal_growth: float     # perpetual growth after the explicit period (g)
    discount_rate: float       # WACC (r)
    net_debt: float            # total debt minus cash
    shares_outstanding: float

    def __post_init__(self) -> None:
        if self.discount_rate <= self.terminal_growth:
            # Gordon growth diverges when r <= g; reject instead of returning nonsense.
            raise ValueError(
                "discount_rate must exceed terminal_growth for a finite terminal value"
            )
        if self.shares_outstanding <= 0:
            raise ValueError("shares_outstanding must be positive")
        if not self.growth_rates:
            raise ValueError("at least one explicit-period growth rate is required")


@dataclass(frozen=True)
class DCFResult:
    projected_fcf: list[float]
    discounted_fcf: list[float]
    terminal_value: float
    pv_terminal_value: float
    enterprise_value: float
    equity_value: float
    fair_value_per_share: float


def value(a: DCFAssumptions) -> DCFResult:
    """Run a standard two-stage DCF.

    Stage 1: explicit FCF projection, each year discounted at the WACC.
    Stage 2: Gordon-growth terminal value at the end of the explicit period,
             discounted back to today.
    """
    projected: list[float] = []
    fcf = a.base_fcf
    for g in a.growth_rates:
        fcf = fcf * (1.0 + g)
        projected.append(fcf)

    discounted = [
        cf / (1.0 + a.discount_rate) ** (t + 1)
        for t, cf in enumerate(projected)
    ]

    n = len(projected)
    final_fcf = projected[-1]
    # Terminal value at year n, using the first post-horizon cash flow.
    terminal_value = (
        final_fcf * (1.0 + a.terminal_growth)
        / (a.discount_rate - a.terminal_growth)
    )
    pv_terminal = terminal_value / (1.0 + a.discount_rate) ** n

    enterprise_value = sum(discounted) + pv_terminal
    equity_value = enterprise_value - a.net_debt
    fair_value = equity_value / a.shares_outstanding

    return DCFResult(
        projected_fcf=projected,
        discounted_fcf=discounted,
        terminal_value=terminal_value,
        pv_terminal_value=pv_terminal,
        enterprise_value=enterprise_value,
        equity_value=equity_value,
        fair_value_per_share=fair_value,
    )


def sensitivity(
    a: DCFAssumptions,
    discount_rates: list[float],
    terminal_growths: list[float],
) -> list[list[float]]:
    """Fair-value-per-share grid over (discount_rate x terminal_growth).

    Returns a matrix row-indexed by discount_rate, column-indexed by
    terminal_growth. Invalid (r <= g) cells come back as NaN rather than
    raising, so the UI can render them as blank.
    """
    grid: list[list[float]] = []
    for r in discount_rates:
        row: list[float] = []
        for g in terminal_growths:
            try:
                cell = value(
                    DCFAssumptions(
                        base_fcf=a.base_fcf,
                        growth_rates=a.growth_rates,
                        terminal_growth=g,
                        discount_rate=r,
                        net_debt=a.net_debt,
                        shares_outstanding=a.shares_outstanding,
                    )
                ).fair_value_per_share
            except ValueError:
                cell = float("nan")
            row.append(cell)
        grid.append(row)
    return grid
