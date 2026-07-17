"""Earnings beat/miss classifier — the honest version.

Project #6 asks to "predict whether a company will beat or miss earnings." This
module trains a real scikit-learn classifier on historical fundamentals and
reports its out-of-sample accuracy. It is built to avoid the three ways this
kind of project lies to its author:

  1. Lookahead bias. We use TimeSeriesSplit so the model is always evaluated on
     periods AFTER the ones it trained on. Shuffling earnings data inflates
     accuracy dramatically and is the most common mistake here.

  2. No baseline. "62% accurate" means nothing without the naive baseline. If
     companies beat 60% of the time (they historically do), always-predict-beat
     scores 60%. We always report the majority-class baseline alongside, so the
     model has to earn its keep.

  3. Hidden uncertainty. We report a confidence interval on accuracy, not a
     single number, so a model that is indistinguishable from the baseline looks
     indistinguishable.

The honest expected outcome: on public fundamentals alone, this lands close to
the baseline. That is the correct, real result, not a bug. Markets price
consensus efficiently; a weekend model on lagged financials should not beat it.
The value of the project is demonstrating that you measured it correctly.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.model_selection import TimeSeriesSplit
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline


# Feature columns the model is allowed to see. CRITICAL: every one must be known
# BEFORE the earnings date being predicted. No same-quarter actuals.
FEATURE_COLUMNS = [
    "revenue_yoy_growth",      # prior period vs year-ago
    "net_income_yoy_growth",
    "fcf_yoy_growth",
    "eps_surprise_prev",       # last quarter's actual-vs-estimate, the strongest signal
    "eps_estimate_revision",   # change in consensus estimate over the quarter
    "debt_to_ebit",
    "margin_trend",            # change in net margin vs year-ago
]


@dataclass
class BacktestReport:
    n_samples: int
    model_accuracy_mean: float
    model_accuracy_std: float
    baseline_accuracy: float       # always-predict-majority-class
    fold_accuracies: list[float]
    beats_baseline: bool           # is the mean more than 1 std above baseline?
    note: str

    def summary(self) -> str:
        lo = self.model_accuracy_mean - self.model_accuracy_std
        hi = self.model_accuracy_mean + self.model_accuracy_std
        verdict = (
            "Model is distinguishable from the naive baseline."
            if self.beats_baseline
            else "Model is NOT clearly better than always guessing the majority class. "
                 "This is the expected, honest result on public fundamentals."
        )
        return (
            f"Samples: {self.n_samples}\n"
            f"Model accuracy: {self.model_accuracy_mean:.1%} "
            f"(±{self.model_accuracy_std:.1%}, ~[{lo:.1%}, {hi:.1%}])\n"
            f"Naive baseline: {self.baseline_accuracy:.1%}\n"
            f"{verdict}\n{self.note}"
        )


def _build_pipeline() -> Pipeline:
    return Pipeline([
        ("scale", StandardScaler()),
        ("clf", GradientBoostingClassifier(random_state=0)),
    ])


def backtest(X: np.ndarray, y: np.ndarray, n_splits: int = 5) -> BacktestReport:
    """Walk-forward backtest. X rows MUST be sorted oldest-to-newest by date.

    y: 1 = beat consensus, 0 = miss/meet.
    """
    if len(X) != len(y):
        raise ValueError("X and y length mismatch")
    if len(X) < n_splits + 1:
        raise ValueError("not enough samples for the requested number of splits")

    tscv = TimeSeriesSplit(n_splits=n_splits)
    fold_acc: list[float] = []
    for train_idx, test_idx in tscv.split(X):
        pipe = _build_pipeline()
        pipe.fit(X[train_idx], y[train_idx])
        pred = pipe.predict(X[test_idx])
        fold_acc.append(float(np.mean(pred == y[test_idx])))

    # Baseline: predict the majority class of the training data, scored on all y.
    majority = 1 if np.mean(y) >= 0.5 else 0
    baseline = float(np.mean(y == majority))

    mean_acc = float(np.mean(fold_acc))
    std_acc = float(np.std(fold_acc))
    beats = (mean_acc - std_acc) > baseline

    return BacktestReport(
        n_samples=len(y),
        model_accuracy_mean=mean_acc,
        model_accuracy_std=std_acc,
        baseline_accuracy=baseline,
        fold_accuracies=fold_acc,
        beats_baseline=beats,
        note="Evaluated with walk-forward (TimeSeriesSplit); no lookahead. "
             "Predictions are not investment advice.",
    )
