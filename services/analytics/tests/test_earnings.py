"""Prove the earnings backtester is honest:
- it finds signal when signal genuinely exists
- it reports no edge when labels are random (the realistic case)
- it never evaluates on past data (no lookahead) — implied by TimeSeriesSplit
"""
import sys
sys.path.insert(0, "/home/claude/quanthub/services/analytics")

import numpy as np
from app.modules.earnings import backtest


def test_detects_real_signal():
    # Construct data where the label IS a clear function of features.
    rng = np.random.default_rng(0)
    n = 400
    X = rng.normal(0, 1, (n, 7))
    # y depends strongly on feature 0 -> a real classifier should beat baseline
    y = (X[:, 0] + rng.normal(0, 0.3, n) > 0).astype(int)
    report = backtest(X, y, n_splits=5)
    assert report.beats_baseline, report.summary()
    print("PASS detects real signal when it exists")
    print("  " + report.summary().replace("\n", "\n  "))


def test_reports_no_edge_on_noise():
    # Pure noise: labels independent of features. Honest model should NOT
    # claim to beat the baseline. This is the realistic earnings case.
    rng = np.random.default_rng(1)
    n = 400
    X = rng.normal(0, 1, (n, 7))
    y = rng.integers(0, 2, n)
    report = backtest(X, y, n_splits=5)
    assert not report.beats_baseline, report.summary()
    print("\nPASS reports no edge on noise (the honest earnings result)")
    print("  " + report.summary().replace("\n", "\n  "))


if __name__ == "__main__":
    test_detects_real_signal()
    test_reports_no_edge_on_noise()
    print("\nAll earnings tests passed.")
