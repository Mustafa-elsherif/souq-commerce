"""Sort every line into what it really is, and drop what is counted twice.

The workbook behind the dataset has two yearly sheets that overlap: the first runs to
9 December 2010 and the second starts on 1 December 2010. The 22,523 lines of those nine
days appear in both, line for line. Postage, fees, manual adjustments, bad-debt write-offs
and test products are not sales of goods, and lines with no price are stock moves.
"""

from __future__ import annotations

import duckdb

from .data import FIRST_SHEET

SERVICE = (
    "POST",
    "DOT",
    "M",
    "m",
    "C2",
    "C3",
    "D",
    "S",
    "BANK CHARGES",
    "ADJUST",
    "ADJUST2",
    "AMAZONFEE",
    "PADS",
    "B",
    "CRUK",
    "TEST001",
    "TEST002",
    "GIFT",
)
OVERLAP_START = "2010-12-01"

QUERY = f"""
CREATE OR REPLACE TABLE lines AS
WITH marked AS (
    SELECT *,
           line < {FIRST_SHEET} AND time >= TIMESTAMP '{OVERLAP_START}' AS overlap,
           -- Copies are counted within each side of the overlap, so a line from the first
           -- sheet's last nine days is never kept in place of its copy in the second.
           row_number() OVER (PARTITION BY line < {FIRST_SHEET} AND time >= TIMESTAMP
                              '{OVERLAP_START}', invoice, stock_code, description, quantity,
                              time, price, customer ORDER BY line) AS copy
    FROM raw
)
SELECT line, invoice, stock_code, description, quantity, time, price, customer, country,
       quantity * price AS value, CAST(time AS DATE) AS day,
       CASE
           WHEN overlap THEN 'overlap'
           WHEN copy > 1 THEN 'duplicate'
           WHEN starts_with(invoice, 'A') OR stock_code IN ({", ".join(f"'{c}'" for c in SERVICE)})
                OR starts_with(stock_code, 'gift_') THEN 'service'
           WHEN starts_with(invoice, 'C') THEN 'return'
           WHEN price <= 0 OR quantity <= 0 THEN 'stock move'
           ELSE 'sale'
       END AS kind
FROM marked
"""  # noqa: S608 - built only from the constants above


def build(db: duckdb.DuckDBPyConnection) -> dict:
    """Create the `lines` table and report how many lines of each kind there are."""
    db.execute(QUERY)
    kinds = dict(db.execute("SELECT kind, count(*) FROM lines GROUP BY 1").fetchall())
    value = dict(db.execute("SELECT kind, round(sum(value), 2) FROM lines GROUP BY 1").fetchall())
    usable = db.execute("""SELECT count(*), count(DISTINCT customer), count(DISTINCT stock_code),
                                  count(DISTINCT invoice)
                           FROM lines WHERE kind = 'sale' AND customer IS NOT NULL""").fetchone()
    return {
        "lines": kinds,
        "value": value,
        "sales_with_a_customer": {
            "lines": usable[0],
            "customers": usable[1],
            "products": usable[2],
            "invoices": usable[3],
        },
        "sales_without_a_customer": db.execute(
            "SELECT count(*) FROM lines WHERE kind = 'sale' AND customer IS NULL"
        ).fetchone()[0],
    }
