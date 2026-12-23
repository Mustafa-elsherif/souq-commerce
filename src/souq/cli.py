"""souq fetch | check | top | customer ID | recommend ID, as of any day."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

from . import clean, data
from . import customers as c
from . import recommend as rec
from .model import Probabilistic

DEFAULT_DAY = "2011-09-10"


def open_db(folder: Path):
    db = data.connect(folder)
    report = clean.build(db)
    return db, report


def forecast(db, day: str):
    s = c.snapshot(db, day)
    m = Probabilistic(s)
    return s, m.bg.alive(*m._xtT(s)), m.returning(s), m.spend(s)


def check(args, out) -> int:
    _, report = open_db(args.data)
    if args.first_edition:
        db = data.connect(args.data)
        second = Counter(
            (inv, code, qty, t.strftime("%Y-%m-%d %H:%M"))
            for inv, code, qty, t in db.execute(
                "SELECT invoice, stock_code, quantity, time FROM raw WHERE line >= ?",
                [data.FIRST_SHEET],
            ).fetchall()
        )
        first = Counter(data.first_edition())
        report["compared_with_first_edition"] = {
            "lines_only_in_this_edition": sum((second - first).values()),
            "lines_only_in_the_first": sum((first - second).values()),
        }
    print(json.dumps(report, indent=2), file=out)
    return 0


def top(args, out) -> int:
    db, _ = open_db(args.data)
    s, alive, back, spend = forecast(db, args.day)
    order = np.argsort(-spend, kind="stable")[: args.top]
    print(f"Customers expected to spend most in the 90 days from {args.day}:", file=out)
    print(f"{'customer':>8} {'alive':>6} {'back':>6} {'spend':>9} {'last seen':>10}", file=out)
    for k in order:
        print(
            f"{s.customer[k]:>8} {alive[k]:6.0%} {back[k]:6.0%} {spend[k]:9,.0f} "
            f"{s.column('recency')[k]:7.0f} d",
            file=out,
        )
    return 0


def customer(args, out) -> int:
    db, _ = open_db(args.data)
    s, alive, back, spend = forecast(db, args.day)
    hit = np.flatnonzero(s.customer == args.id)
    if not len(hit):
        print(f"souq: customer {args.id} had bought nothing before {args.day}", file=sys.stderr)
        return 1
    k = hit[0]
    facts = {name: round(float(s.x[k, i]), 2) for i, name in enumerate(c.NAMES)}
    print(
        json.dumps(
            {
                "customer": args.id,
                "as_of": args.day,
                "chance_still_a_customer": round(float(alive[k]), 3),
                "chance_of_buying_in_90_days": round(float(back[k]), 3),
                "expected_spend_90_days": round(float(spend[k]), 2),
                "rank_by_expected_spend": int((spend > spend[k]).sum()) + 1,
                "facts": facts,
            },
            indent=2,
        ),
        file=out,
    )
    return 0


def recommend(args, out) -> int:
    db, _ = open_db(args.data)
    b = rec.baskets(db, args.day)
    hit = np.flatnonzero(b.customers == args.id)
    if not len(hit):
        print(f"souq: customer {args.id} had bought nothing before {args.day}", file=sys.stderr)
        return 1
    rows = hit[:1]
    model = rec.ALS.fit(b.bought)
    picks = rec.top(model.scores(rows), b, rows, k=args.top)[0]
    later = b.new.get(int(rows[0]), set())
    print(f"For customer {args.id}, products not yet bought, as of {args.day}:", file=out)
    owned = b.bought[rows[0]].indices
    for j in picks:
        mark = "  (bought in the next 90 days)" if j in later else ""
        reason = b.names.get(b.products[model.because(owned, j)], "").title()
        print(f"  {b.products[j]:>8}  {b.names.get(b.products[j], '')}{mark}", file=out)
        print(f"            because they bought: {reason}", file=out)
    return 0


def main(argv: list[str] | None = None, out=sys.stdout) -> int:
    parser = argparse.ArgumentParser(prog="souq", description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"), help="folder of the file")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("fetch", help="download, check and convert the pinned file")
    chk = commands.add_parser("check", help="what cleaning found")
    chk.add_argument(
        "--first-edition",
        action="store_true",
        help="also compare with the dataset's first edition (needs openpyxl)",
    )
    for name, text in (
        ("top", "customers expected to spend most"),
        ("customer", "one customer's forecast and facts"),
        ("recommend", "products to show one customer"),
    ):
        cmd = commands.add_parser(name, help=text)
        if name != "top":
            cmd.add_argument("id", type=int)
        cmd.add_argument("--day", default=DEFAULT_DAY, help="as of this day, YYYY-MM-DD")
        if name != "customer":
            cmd.add_argument("--top", type=int, default=10)
    args = parser.parse_args(argv)
    try:
        if args.action == "fetch":
            print(data.fetch(args.data), file=out)
            return 0
        if args.action != "check":
            np.datetime64(args.day, "D")  # refuse anything that is not a date
        return {"check": check, "top": top, "customer": customer, "recommend": recommend}[
            args.action
        ](args, out)
    except (FileNotFoundError, ValueError) as error:
        print(f"souq: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
