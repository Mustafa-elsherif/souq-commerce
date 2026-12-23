"""What to show each customer next: products they have not bought yet.

Three ways to rank them: what has sold to most customers lately; products bought by the
same customers as the ones this customer bought (item-to-item cosine); and implicit
alternating least squares (Hu, Koren and Volinsky, 2008), which learns a short vector of
tastes for every customer and product.
"""

from __future__ import annotations

from dataclasses import dataclass

import duckdb
import numpy as np
from scipy import sparse


@dataclass
class Baskets:
    """Who bought what before a cutoff, and what they went on to buy for the first time."""

    customers: np.ndarray
    products: np.ndarray
    names: dict[str, str]
    bought: sparse.csr_matrix  # customers x products: purchase days before the cutoff
    recent: np.ndarray  # customers who bought each product in the 90 days before the cutoff
    new: dict[int, set[int]]  # customer row -> product columns first bought in the window


def baskets(db: duckdb.DuckDBPyConnection, cutoff: str, window: int = 90) -> Baskets:
    past = db.execute(
        """
        SELECT customer, stock_code, count(DISTINCT day), max(day) >= ?::DATE - 90
        FROM lines WHERE kind = 'sale' AND customer IS NOT NULL AND day < ?::DATE
        GROUP BY 1, 2""",
        [cutoff, cutoff],
    ).fetchall()
    customers = np.array(sorted({r[0] for r in past}))
    products = np.array(sorted({r[1] for r in past}))
    row = {c: i for i, c in enumerate(customers)}
    col = {p: j for j, p in enumerate(products)}
    i = np.array([row[r[0]] for r in past])
    j = np.array([col[r[1]] for r in past])
    bought = sparse.csr_matrix(
        (np.array([r[2] for r in past], float), (i, j)), shape=(len(customers), len(products))
    )
    recent = np.bincount(j[np.array([r[3] for r in past])], minlength=len(products))
    future = db.execute(
        """
        SELECT DISTINCT customer, stock_code FROM lines
        WHERE kind = 'sale' AND customer IS NOT NULL AND day >= ?::DATE
          AND day < ?::DATE + ?::INTEGER""",
        [cutoff, cutoff, window],
    ).fetchall()
    new: dict[int, set[int]] = {}
    for c, p in future:
        if c in row and p in col and bought[row[c], col[p]] == 0:
            new.setdefault(row[c], set()).add(col[p])
    names = dict(
        db.execute("""SELECT stock_code, mode(description) FROM lines
                               WHERE kind = 'sale' AND description IS NOT NULL
                               GROUP BY 1""").fetchall()
    )
    return Baskets(customers, products, names, bought, recent, new)


def popular(b: Baskets, rows: np.ndarray) -> np.ndarray:
    return np.tile(b.recent.astype(float), (len(rows), 1))


def cosine(b: Baskets, rows: np.ndarray) -> np.ndarray:
    """Score each product by its similarity to the products the customer has bought."""
    binary = (b.bought > 0).astype(float)
    norms = np.sqrt(np.asarray(binary.sum(axis=0))).ravel()
    norms[norms == 0] = 1
    scaled = binary @ sparse.diags(1 / norms)
    similar = (scaled.T @ scaled).tocsr()
    similar.setdiag(0)
    return np.asarray((binary[rows] @ similar).todense())


@dataclass
class ALS:
    customer: np.ndarray
    product: np.ndarray

    @classmethod
    def fit(
        cls,
        bought: sparse.csr_matrix,
        factors: int = 64,
        reg: float = 5.0,
        alpha: float = 5.0,
        rounds: int = 12,
        seed: int = 0,
    ) -> ALS:
        """Confidence 1 + alpha * log(1 + purchase days) on every product bought."""
        rng = np.random.default_rng(seed)
        conf = bought.copy()
        conf.data = alpha * np.log1p(conf.data)
        users = rng.normal(0, 0.01, (bought.shape[0], factors))
        items = rng.normal(0, 0.01, (bought.shape[1], factors))
        by_item = conf.T.tocsr()
        for _ in range(rounds):
            users = cls._solve(conf, items, reg)
            items = cls._solve(by_item, users, reg)
        return cls(users, items)

    @staticmethod
    def _solve(conf: sparse.csr_matrix, fixed: np.ndarray, reg: float) -> np.ndarray:
        gram = fixed.T @ fixed + reg * np.eye(fixed.shape[1])
        out = np.zeros((conf.shape[0], fixed.shape[1]))
        for u in range(conf.shape[0]):
            start, end = conf.indptr[u], conf.indptr[u + 1]
            idx, c = conf.indices[start:end], conf.data[start:end]
            if not len(idx):
                continue
            y = fixed[idx]
            a = gram + (y.T * c) @ y
            out[u] = np.linalg.solve(a, (y.T * (1 + c)).sum(axis=1))
        return out

    def scores(self, rows: np.ndarray) -> np.ndarray:
        return self.customer[rows] @ self.product.T

    def because(self, owned: np.ndarray, pick: int) -> int:
        """Of the products a customer owns, the one whose taste vector is closest to the
        pick: a short, honest reason to show beside it."""
        vectors = self.product[owned]
        target = self.product[pick]
        norms = np.linalg.norm(vectors, axis=1) * np.linalg.norm(target)
        return int(owned[np.argmax(vectors @ target / np.where(norms == 0, 1, norms))])


def top(scores: np.ndarray, b: Baskets, rows: np.ndarray, k: int = 10) -> np.ndarray:
    """The k best products per customer, never one they have already bought."""
    s = scores.copy()
    seen = b.bought[rows]
    s[seen.nonzero()] = -np.inf
    return np.argsort(-s, axis=1, kind="stable")[:, :k]


def evaluate(picks: np.ndarray, b: Baskets, rows: np.ndarray) -> dict:
    hits = [len(set(p) & b.new[r]) for p, r in zip(picks, rows, strict=True)]
    wanted = [len(b.new[r]) for r in rows]
    k = picks.shape[1]
    return {
        "customers": int(len(rows)),
        f"hit_rate_at_{k}": round(float(np.mean(np.array(hits) > 0)), 4),
        f"precision_at_{k}": round(float(np.mean(hits) / k), 4),
        f"recall_at_{k}": round(float(np.mean(np.array(hits) / np.array(wanted))), 4),
    }
