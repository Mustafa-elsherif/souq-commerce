"""The classic probability models of repeat buying, written out from the papers.

BG/NBD (Fader, Hardie and Lee, 2005, "Counting your customers the easy way"): while
alive, a customer buys at a steady random rate; after each purchase they may stop for
good. Gamma-Gamma (Fader, Hardie and Lee, 2005, "RFM and CLV"): each customer has their
own typical order value. Neither model knows about seasons.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize
from scipy.special import betaln, gammaln, hyp2f1


@dataclass(frozen=True)
class BGNBD:
    r: float
    alpha: float
    a: float
    b: float

    @staticmethod
    def loglik(params: np.ndarray, x, t_x, T) -> np.ndarray:
        r, alpha, a, b = params
        a1 = gammaln(r + x) - gammaln(r) + r * np.log(alpha)
        a2 = betaln(a, b + x) - betaln(a, b)
        a3 = -(r + x) * np.log(alpha + T)
        a4 = np.log(a) - np.log(b + np.maximum(x, 1) - 1) - (r + x) * np.log(alpha + t_x)
        return a1 + a2 + np.logaddexp(a3, np.where(x > 0, a4, -np.inf))

    @classmethod
    def fit(cls, x, t_x, T) -> BGNBD:
        def cost(logp):
            return -cls.loglik(np.exp(logp), x, t_x, T).sum() / len(x)

        best = minimize(
            cost, np.log([1.0, 30.0, 1.0, 3.0]), method="L-BFGS-B", bounds=[(-8, 8)] * 4
        )
        if not best.success:
            raise RuntimeError(f"BG/NBD did not converge: {best.message}")
        return cls(*np.exp(best.x))

    def _odds_dead(self, x, t_x, T) -> np.ndarray:
        """a/(b+x-1) * ((alpha+T)/(alpha+t_x))^(r+x) for repeat buyers, 0 otherwise."""
        r, alpha, a, b = self.r, self.alpha, self.a, self.b
        log_odds = (
            np.log(a)
            - np.log(b + np.maximum(x, 1) - 1)
            + (r + x) * (np.log(alpha + T) - np.log(alpha + t_x))
        )
        return np.where(x > 0, np.exp(np.minimum(log_odds, 700)), 0.0)

    def alive(self, x, t_x, T) -> np.ndarray:
        return 1 / (1 + self._odds_dead(x, t_x, T))

    def expected(self, t: float, x, t_x, T) -> np.ndarray:
        """Expected purchases in the next `t` days."""
        r, alpha, a, b = self.r, self.alpha, self.a, self.b
        z = t / (alpha + T + t)
        head = (a + b + x - 1) / (a - 1)
        tail = 1 - ((alpha + T) / (alpha + T + t)) ** (r + x) * hyp2f1(
            r + x, b + x, a + b + x - 1, z
        )
        return head * tail / (1 + self._odds_dead(x, t_x, T))

    def any_purchase(self, t: float, x, t_x, T) -> np.ndarray:
        """Chance of at least one purchase in the next `t` days, if still alive at the end
        of the history; it ignores stopping during the window, so it runs a little high."""
        r, alpha = self.r, self.alpha
        quiet = ((alpha + T) / (alpha + T + t)) ** (r + x)
        return self.alive(x, t_x, T) * (1 - quiet)


@dataclass(frozen=True)
class GammaGamma:
    p: float
    q: float
    gamma: float

    @staticmethod
    def loglik(params, n, m) -> np.ndarray:
        p, q, g = params
        return (
            gammaln(p * n + q)
            - gammaln(p * n)
            - gammaln(q)
            + q * np.log(g)
            + (p * n - 1) * np.log(m)
            + p * n * np.log(n)
            - (p * n + q) * np.log(n * m + g)
        )

    @classmethod
    def fit(cls, n, m) -> GammaGamma:
        keep = (n > 0) & (m > 0)

        def cost(logp):
            return -cls.loglik(np.exp(logp), n[keep], m[keep]).sum() / keep.sum()

        best = minimize(cost, np.log([2.0, 3.0, 100.0]), method="L-BFGS-B", bounds=[(-8, 12)] * 3)
        if not best.success:
            raise RuntimeError(f"Gamma-Gamma did not converge: {best.message}")
        return cls(*np.exp(best.x))

    def mean_order(self, n, m) -> np.ndarray:
        """Expected value of a customer's future orders, shrunk towards the average."""
        p, q, g = self.p, self.q, self.gamma
        return (p * (g + n * m)) / (p * n + q - 1)
