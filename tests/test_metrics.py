import numpy as np

from souq import metrics


def test_capture_counts_the_top_tenth():
    actual = np.array([100.0] + [0.0] * 9)
    assert metrics.capture(actual, np.arange(10)[::-1].astype(float)) == 1.0
    assert metrics.capture(actual, np.arange(10).astype(float)) == 0.0


def test_spending_summary():
    actual = np.array([0.0, 10, 20, 70])
    out = metrics.spending(actual, np.array([1.0, 9, 21, 60]))
    assert out["total_ratio"] == 0.91 and out["spearman"] == 1.0
    assert out["mean_abs_error"] == 3.25


def test_returning_summary():
    rng = np.random.default_rng(1)
    p = rng.random(3000)
    y = (rng.random(3000) < p).astype(int)
    out = metrics.returning(y, p)
    assert out["calibration_error"] < 0.03 and 0.78 < out["auc"] < 0.86  # theory: 0.83
    assert out["auc_ci95"][0] < out["auc"] < out["auc_ci95"][1]
