"""Who comes back within 90 days, and how much they spend: trees against simple rules."""

from __future__ import annotations

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor

from .bgnbd import BGNBD, GammaGamma
from .customers import WINDOW, Snapshot


def cutoffs(first: str, last: str, step: int = 30) -> list[str]:
    out, day = [], np.datetime64(first)
    while day <= np.datetime64(last):
        out.append(str(day))
        day = day + np.timedelta64(step, "D")
    return out


def with_season(s: Snapshot) -> np.ndarray:
    """The facts plus the day of the year the 90-day window starts."""
    day = np.datetime64(s.cutoff) - np.datetime64(s.cutoff[:4] + "-01-01")
    return np.column_stack([s.x, np.full(len(s.x), day.astype(int))])


def returning(seed: int = 0) -> HistGradientBoostingClassifier:
    return HistGradientBoostingClassifier(
        max_iter=300, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=40, random_state=seed
    )


def spending(seed: int = 0) -> HistGradientBoostingRegressor:
    # Poisson loss suits a spend that is zero for most customers and long-tailed for a few.
    return HistGradientBoostingRegressor(
        loss="poisson",
        max_iter=300,
        learning_rate=0.05,
        max_leaf_nodes=31,
        min_samples_leaf=40,
        random_state=seed,
    )


class Probabilistic:
    """BG/NBD for purchases and Gamma-Gamma for order value, fitted on one snapshot."""

    def __init__(self, s: Snapshot):
        self.bg = BGNBD.fit(*self._xtT(s))
        self.gg = GammaGamma.fit(s.column("purchase_days"), s.column("mean_order"))

    @staticmethod
    def _xtT(s: Snapshot):
        return s.column("repeat_days"), s.column("span"), s.column("age")

    def returning(self, s: Snapshot) -> np.ndarray:
        return self.bg.any_purchase(WINDOW, *self._xtT(s))

    def spend(self, s: Snapshot) -> np.ndarray:
        orders = self.bg.expected(WINDOW, *self._xtT(s))
        return orders * self.gg.mean_order(s.column("purchase_days"), s.column("mean_order"))


def naive(s: Snapshot) -> tuple[np.ndarray, np.ndarray]:
    """The next 90 days will look like the last 90."""
    return (s.column("days_last_90") > 0).astype(float), s.column("sales_last_90")
