import duckdb
import pytest

from souq import clean
from souq.data import FIRST_SHEET


def tiny(rows):
    db = duckdb.connect()
    db.execute("""CREATE TABLE raw (line BIGINT, invoice VARCHAR, stock_code VARCHAR,
                  description VARCHAR, quantity BIGINT, time TIMESTAMP, price DOUBLE,
                  customer BIGINT, country VARCHAR)""")
    db.executemany("INSERT INTO raw VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
    return db


def line(
    n, invoice="500000", code="85048", qty=2, when="2010-06-01 10:00", price=1.5, customer=12345
):
    return (n, invoice, code, "THING", qty, when, price, customer, "United Kingdom")


def kinds(db):
    clean.build(db)
    return dict(db.execute("SELECT line, kind FROM lines").fetchall())


def test_the_overlap_counts_once():
    late = "2010-12-05 09:00"
    db = tiny([line(10, when=late), line(FIRST_SHEET + 3, when=late)])
    assert kinds(db) == {10: "overlap", FIRST_SHEET + 3: "sale"}


def test_exact_copies_are_dropped_but_the_first_kept():
    db = tiny([line(1), line(2), line(3, qty=5)])
    assert kinds(db) == {1: "sale", 2: "duplicate", 3: "sale"}


@pytest.mark.parametrize(
    "row, kind",
    [
        (line(1, invoice="C500001", qty=-2), "return"),
        (line(1, code="POST"), "service"),
        (line(1, code="gift_0001_20"), "service"),
        (line(1, invoice="A506401", code="B", price=-50.0), "service"),
        (line(1, qty=-4, price=0.0), "stock move"),
        (line(1, code="DCGS0058"), "sale"),
    ],
)
def test_each_kind(row, kind):
    assert kinds(tiny([row])) == {1: kind}


def test_the_real_report(db):
    report = clean.build(db)
    assert report["lines"]["overlap"] == 22_523
    assert report["value"]["overlap"] == 377_488.45
    assert report["sales_with_a_customer"]["customers"] == 5_852
