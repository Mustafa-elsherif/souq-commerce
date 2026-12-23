"""What the shop knew about each customer on a given day, and what they did next.

Only purchases before the cutoff day are used for the facts. The outcome is what the
customer bought in the 90 days from the cutoff. A purchase is one day on which a customer
had at least one invoice of goods.
"""

from __future__ import annotations

from dataclasses import dataclass

import duckdb
import numpy as np

WINDOW = 90
NAMES = (
    "recency",
    "repeat_days",
    "span",
    "age",
    "purchase_days",
    "sales",
    "mean_order",
    "largest_order",
    "return_share",
    "products",
    "lines_per_order",
    "sales_last_30",
    "sales_last_90",
    "sales_last_180",
    "days_last_90",
    "same_window_last_year",
    "days_between",
    "months_active",
    "outside_uk",
)

QUERY = """
WITH orders AS (
    SELECT customer, day, sum(value) AS value, count(*) AS lines,
           any_value(country) AS country
    FROM lines WHERE kind = 'sale' AND customer IS NOT NULL
    GROUP BY 1, 2
),
returns AS (
    SELECT customer, -sum(value) AS returned
    FROM lines WHERE kind = 'return' AND customer IS NOT NULL AND day < ?::DATE
    GROUP BY 1
),
products AS (
    SELECT customer, count(DISTINCT stock_code) AS products
    FROM lines WHERE kind = 'sale' AND customer IS NOT NULL AND day < ?::DATE
    GROUP BY 1
),
past AS (
    SELECT customer,
           min(day) AS first_day, max(day) AS last_day, count(*) AS purchase_days,
           sum(value) AS sales, avg(value) AS mean_order, max(value) AS largest_order,
           sum(lines) / count(*) AS lines_per_order,
           sum(value) FILTER (WHERE day >= ?::DATE - 30) AS last_30,
           sum(value) FILTER (WHERE day >= ?::DATE - 90) AS last_90,
           sum(value) FILTER (WHERE day >= ?::DATE - 180) AS last_180,
           count(*) FILTER (WHERE day >= ?::DATE - 90) AS days_90,
           sum(value) FILTER (WHERE day >= ?::DATE - 365 AND day < ?::DATE - 365 + 90)
               AS last_year,
           count(DISTINCT date_trunc('month', day)) AS months,
           bool_or(country <> 'United Kingdom') AS outside_uk
    FROM orders WHERE day < ?::DATE
    GROUP BY 1
),
future AS (
    SELECT customer, count(*) AS days, sum(value) AS spend
    FROM orders WHERE day >= ?::DATE AND day < ?::DATE + 90
    GROUP BY 1
)
SELECT p.customer, ?::DATE - p.last_day, p.purchase_days - 1, p.last_day - p.first_day,
       ?::DATE - p.first_day, p.purchase_days, p.sales, p.mean_order, p.largest_order,
       coalesce(r.returned, 0) / p.sales, coalesce(d.products, 0), p.lines_per_order,
       coalesce(p.last_30, 0), coalesce(p.last_90, 0), coalesce(p.last_180, 0), p.days_90,
       p.last_year, (p.last_day - p.first_day) / nullif(p.purchase_days - 1, 0), p.months,
       p.outside_uk, coalesce(f.days, 0), coalesce(f.spend, 0)
FROM past p
LEFT JOIN returns r USING (customer)
LEFT JOIN products d USING (customer)
LEFT JOIN future f USING (customer)
ORDER BY p.customer
"""


@dataclass
class Snapshot:
    cutoff: str
    customer: np.ndarray
    x: np.ndarray
    future_days: np.ndarray  # purchase days in the next 90 days
    spend: np.ndarray  # value bought in the next 90 days

    @property
    def returned(self) -> np.ndarray:
        return (self.future_days > 0).astype(int)

    def column(self, name: str) -> np.ndarray:
        return self.x[:, NAMES.index(name)]


def snapshot(db: duckdb.DuckDBPyConnection, cutoff: str) -> Snapshot:
    """Every customer who had bought anything before `cutoff` (a date, 'YYYY-MM-DD')."""
    rows = db.execute(QUERY, [cutoff] * 13).fetchall()
    data = np.array([[np.nan if v is None else float(v) for v in r] for r in rows])
    return Snapshot(cutoff, data[:, 0].astype(int), data[:, 1:-2], data[:, -2], data[:, -1])


def stack(snapshots: list[Snapshot]) -> Snapshot:
    return Snapshot(
        ",".join(s.cutoff for s in snapshots),
        np.concatenate([s.customer for s in snapshots]),
        np.concatenate([s.x for s in snapshots]),
        np.concatenate([s.future_days for s in snapshots]),
        np.concatenate([s.spend for s in snapshots]),
    )
