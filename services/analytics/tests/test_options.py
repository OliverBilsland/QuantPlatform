"""Verify options payoffs and Black-Scholes against known values."""
import math
import sys
sys.path.insert(0, "/home/claude/quanthub/services/analytics")

from app.modules.options import (
    Leg, leg_payoff, strategy_payoff, breakevens, black_scholes_price,
)


def test_long_call_payoff():
    # Long call, strike 100, premium 5.
    leg = Leg("call", "long", 100.0, 5.0)
    assert math.isclose(leg_payoff(leg, 90.0), -5.0)    # expires worthless, lose premium
    assert math.isclose(leg_payoff(leg, 100.0), -5.0)   # at the money
    assert math.isclose(leg_payoff(leg, 105.0), 0.0)    # breakeven
    assert math.isclose(leg_payoff(leg, 120.0), 15.0)   # 20 intrinsic - 5 premium
    print("PASS long call payoff")


def test_bull_call_spread_breakeven():
    # Long 100 call @5, short 110 call @2. Net debit 3. Breakeven = 103.
    legs = [Leg("call", "long", 100, 5), Leg("call", "short", 110, 2)]
    bes = breakevens(legs, lo=90, hi=120, step=0.01)
    assert any(math.isclose(b, 103.0, abs_tol=0.02) for b in bes), bes
    # Max profit above 110 = (10 spread) - (3 debit) = 7
    payoff = strategy_payoff(legs, [115.0])[0]
    assert math.isclose(payoff, 7.0)
    print("PASS bull call spread breakeven & max profit")


def test_black_scholes_known_value():
    # Standard textbook case: S=100, K=100, t=1, r=0.05, sigma=0.20
    # Call price ~= 10.4506 (widely published reference value)
    price = black_scholes_price("call", 100, 100, 1.0, 0.05, 0.20)
    assert math.isclose(price, 10.4506, abs_tol=1e-3), price
    # Put-call parity: C - P = S - K*e^(-rt)
    put = black_scholes_price("put", 100, 100, 1.0, 0.05, 0.20)
    parity = price - put
    expected = 100 - 100 * math.exp(-0.05 * 1.0)
    assert math.isclose(parity, expected, abs_tol=1e-6)
    print("PASS Black-Scholes value & put-call parity")


if __name__ == "__main__":
    test_long_call_payoff()
    test_bull_call_spread_breakeven()
    test_black_scholes_known_value()
    print("\nAll options tests passed.")
