"""Scores for a ranking of customers and for a forecast of what they will spend."""

from __future__ import annotations

import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score


def calibration_error(y: np.ndarray, p: np.ndarray, bins: int = 10) -> float:
    parts = np.array_split(np.argsort(p), bins)
    return float(sum(len(b) * abs(p[b].mean() - y[b].mean()) for b in parts) / len(y))


def bootstrap(stat, *arrays, rounds: int = 500, seed: int = 3):
    rng = np.random.default_rng(seed)
    n = len(arrays[0])
    draws = [stat(*(a[i] for a in arrays)) for i in (rng.integers(0, n, n) for _ in range(rounds))]
    low, high = np.percentile(draws, [2.5, 97.5])
    return [round(float(low), 4), round(float(high), 4)]


def returning(y: np.ndarray, p: np.ndarray) -> dict:
    return {
        "auc": round(float(roc_auc_score(y, p)), 4),
        "auc_ci95": bootstrap(lambda a, b: roc_auc_score(a, b), y, p),
        "brier": round(float(np.mean((p - y) ** 2)), 4),
        "calibration_error": round(calibration_error(y, p), 4),
        "mean_forecast": round(float(p.mean()), 4),
        "actual_share": round(float(y.mean()), 4),
    }


def capture(actual: np.ndarray, forecast: np.ndarray, share: float = 0.1) -> float:
    """Share of all spend that came from the customers forecast to spend most."""
    k = max(1, int(round(share * len(actual))))
    return float(actual[np.argsort(-forecast, kind="stable")[:k]].sum() / actual.sum())


def spending(actual: np.ndarray, forecast: np.ndarray) -> dict:
    return {
        "forecast_total": round(float(forecast.sum()), 2),
        "actual_total": round(float(actual.sum()), 2),
        "total_ratio": round(float(forecast.sum() / actual.sum()), 4),
        "mean_abs_error": round(float(np.mean(np.abs(forecast - actual))), 2),
        "spearman": round(float(spearmanr(forecast, actual).statistic), 4),
        "top_tenth_capture": round(capture(actual, forecast), 4),
        "top_tenth_capture_ci95": bootstrap(capture, actual, forecast),
    }
