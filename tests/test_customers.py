import duckdb
import numpy as np

from souq import customers as c


def tiny():
    db = duckdb.connect()
    db.execute("""CREATE TABLE lines (customer BIGINT, day DATE, value DOUBLE, kind VARCHAR,
                  stock_code VARCHAR, country VARCHAR)""")
    rows = [
        (1, "2011-01-10", 100, "sale", "A", "United Kingdom"),
        (1, "2011-01-10", 50, "sale", "B", "United Kingdom"),
        (1, "2011-03-01", 200, "sale", "A", "United Kingdom"),
        (1, "2011-03-05", -40, "return", "A", "United Kingdom"),
        (1, "2011-07-01", 999, "sale", "C", "United Kingdom"),  # after the cutoff
        (2, "2011-02-01", 80, "sale", "A", "France"),
        (3, "2011-07-02", 70, "sale", "A", "France"),  # first seen after the cutoff
    ]
    db.executemany("INSERT INTO lines VALUES (?, ?, ?, ?, ?, ?)", rows)
    return db


def test_only_the_past_makes_the_facts():
    s = c.snapshot(tiny(), "2011-06-01")
    assert list(s.customer) == [1, 2]
    first = dict(zip(c.NAMES, s.x[0], strict=True))
    assert first["purchase_days"] == 2 and first["repeat_days"] == 1
    assert first["sales"] == 350 and first["mean_order"] == 175
    assert first["span"] == 50 and first["age"] == 142 and first["recency"] == 92
    assert np.isclose(first["return_share"], 40 / 350) and first["products"] == 2
    assert dict(zip(c.NAMES, s.x[1], strict=True))["outside_uk"] == 1


def test_the_next_90_days_are_the_outcome():
    s = c.snapshot(tiny(), "2011-06-01")
    assert list(s.future_days) == [1, 0] and list(s.spend) == [999, 0]
    assert list(s.returned) == [1, 0]


def test_stacking_keeps_rows_in_order():
    a = c.snapshot(tiny(), "2011-06-01")
    b = c.snapshot(tiny(), "2011-08-01")
    both = c.stack([a, b])
    assert len(both.customer) == len(a.customer) + len(b.customer) == 5
