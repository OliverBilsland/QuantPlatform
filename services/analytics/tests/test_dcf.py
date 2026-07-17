"""Verify DCF math against independently hand-computed numbers."""
import math
import sys
sys.path.insert(0, "/home/claude/quanthub/services/analytics")

from app.modules.dcf import DCFAssumptions, value, sensitivity


def test_single_year_dcf_by_hand():
    # One explicit year, simple round numbers we can verify on paper.
    #   base_fcf = 100, growth = [0.10]  -> year1 FCF = 110
    #   r = 0.10, g = 0.02
    #   discounted FCF1 = 110 / 1.10                       = 100.0
    #   terminal value at y1 = 110*(1.02)/(0.10-0.02)
    #                        = 112.2 / 0.08                = 1402.5
    #   PV(terminal)        = 1402.5 / 1.10                = 1275.0
    #   EV                  = 100.0 + 1275.0               = 1375.0
    #   equity = EV - net_debt(375) = 1000 ; /10 shares    = 100.0
    a = DCFAssumptions(
        base_fcf=100.0,
        growth_rates=[0.10],
        terminal_growth=0.02,
        discount_rate=0.10,
        net_debt=375.0,
        shares_outstanding=10.0,
    )
    r = value(a)
    assert math.isclose(r.discounted_fcf[0], 100.0, rel_tol=1e-9)
    assert math.isclose(r.terminal_value, 1402.5, rel_tol=1e-9)
    assert math.isclose(r.pv_terminal_value, 1275.0, rel_tol=1e-9)
    assert math.isclose(r.enterprise_value, 1375.0, rel_tol=1e-9)
    assert math.isclose(r.equity_value, 1000.0, rel_tol=1e-9)
    assert math.isclose(r.fair_value_per_share, 100.0, rel_tol=1e-9)
    print("PASS single-year DCF matches hand calc")


def test_rejects_r_le_g():
    try:
        DCFAssumptions(100, [0.1], terminal_growth=0.10, discount_rate=0.10,
                       net_debt=0, shares_outstanding=1)
    except ValueError:
        print("PASS rejects r <= g")
        return
    raise AssertionError("should have rejected r <= g")


def test_sensitivity_blanks_invalid_cells():
    a = DCFAssumptions(100, [0.1], 0.02, 0.10, 0.0, 1.0)
    grid = sensitivity(a, discount_rates=[0.05], terminal_growths=[0.08])
    # r=0.05 <= g=0.08 -> NaN
    assert math.isnan(grid[0][0])
    print("PASS sensitivity blanks invalid (r<=g) cells")


if __name__ == "__main__":
    test_single_year_dcf_by_hand()
    test_rejects_r_le_g()
    test_sensitivity_blanks_invalid_cells()
    print("\nAll DCF tests passed.")
