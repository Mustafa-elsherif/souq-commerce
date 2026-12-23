"""The page's data: weekly sales, the customers worth most attention in the test window,
what to show each of them, and the backtest figures."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from souq import clean, data
from souq import customers as c
from souq.model import Probabilistic

ROOT = Path(__file__).resolve().parent.parent
TEST = "2011-09-10"
LIST = 120
SAMPLE = 700


def main() -> dict:
    db = data.connect(data.fetch(ROOT / "data"))
    clean.build(db)
    results = json.loads((ROOT / "docs" / "results.json").read_text(encoding="utf-8"))
    saved = np.load(ROOT / "data" / "test_predictions.npz")
    weeks = db.execute("""
        SELECT date_trunc('week', day) AS week,
               sum(value) FILTER (WHERE kind = 'sale') AS clean,
               sum(value) FILTER (WHERE kind IN ('sale', 'overlap', 'duplicate')) AS raw,
               count(DISTINCT customer) FILTER (WHERE kind = 'sale') AS customers
        FROM lines GROUP BY 1 ORDER BY 1""").fetchall()
    s = c.snapshot(db, TEST)
    if not np.array_equal(s.customer, saved["customer"]):
        raise SystemExit("the saved predictions are out of date; run scripts/evaluate.py")
    m = Probabilistic(s)
    alive = m.bg.alive(*m._xtT(s))
    p, expected = saved["p"], saved["expected"]
    months = [
        str(v)[:7]
        for (v,) in db.execute(
            "SELECT DISTINCT date_trunc('month', day) FROM lines WHERE day < ?::DATE ORDER BY 1",
            [TEST],
        ).fetchall()
    ]
    history: dict[int, dict[str, float]] = {}
    for cust, month, value in db.execute(
        """
            SELECT customer, strftime(date_trunc('month', day), '%Y-%m'), sum(value)
            FROM lines WHERE kind = 'sale' AND customer IS NOT NULL AND day < ?::DATE
            GROUP BY 1, 2""",
        [TEST],
    ).fetchall():
        history.setdefault(cust, {})[month] = value
    names = dict(
        db.execute("""SELECT stock_code, mode(description) FROM lines
                               WHERE kind = 'sale' AND description IS NOT NULL
                               GROUP BY 1""").fetchall()
    )
    rec_row = {int(cu): i for i, cu in enumerate(saved["rec_customers"])}
    new = dict(
        zip(
            saved["new_rows"].tolist(),
            [set(map(int, v.split(","))) for v in saved["new_items"]],
            strict=True,
        )
    )
    products = saved["rec_products"]
    top = np.argsort(-expected, kind="stable")[:LIST]
    listed = []
    for k in top:
        cust = int(s.customer[k])
        row = rec_row[cust]
        later = new.get(row, set())
        picks = saved["picks"][row][:6]
        why = saved["reasons"][row]
        listed.append(
            {
                "id": cust,
                "alive": round(float(alive[k]), 3),
                "back": round(float(p[k]), 3),
                "expected": round(float(expected[k])),
                "spent": round(float(s.spend[k])),
                "recency": int(s.column("recency")[k]),
                "orders": int(s.column("purchase_days")[k]),
                "sales": round(float(s.column("sales")[k])),
                "outside_uk": bool(s.column("outside_uk")[k]),
                "history": [round(history.get(cust, {}).get(mo, 0.0)) for mo in months],
                "picks": [
                    {
                        "name": names.get(products[j], products[j]).title(),
                        "because": names.get(products[w], products[w]).title(),
                        "bought": int(j) in later,
                    }
                    for j, w in zip(picks, why, strict=True)
                ],
                "new_products_bought": len(later),
            }
        )
    rng = np.random.default_rng(0)
    sample = rng.choice(len(p), size=min(SAMPLE, len(p)), replace=False)
    page = {
        "test_start": TEST,
        "weeks": [
            {"week": str(w)[:10], "clean": round(cl or 0), "raw": round(r or 0), "customers": n}
            for w, cl, r, n in weeks
        ],
        "months": months,
        "customers": listed,
        "scatter": [
            [round(float(p[k]), 3), round(float(expected[k])), int(s.returned[k])] for k in sample
        ],
        "chosen": results["chosen_on_validation"],
        "models": {
            name: {
                "auc": v["returning"]["auc"],
                "ratio": v["spend"]["total_ratio"],
                "capture": v["spend"]["top_tenth_capture"],
                "forecast": v["spend"]["forecast_total"],
            }
            for name, v in results["test"]["models"].items()
        },
        "actual_total": results["test"]["models"][results["chosen_on_validation"]]["spend"][
            "actual_total"
        ],
        "returning": results["test"]["models"][results["chosen_on_validation"]]["returning"],
        "recommendations": results["recommendations"]["test"],
        "cleaning": results["cleaning"],
        "customers_total": int(len(p)),
    }
    (ROOT / "docs" / "data.json").write_text(
        json.dumps(page, separators=(",", ":")) + "\n", encoding="utf-8"
    )
    return page


if __name__ == "__main__":
    page = main()
    print(len(page["customers"]), page["customers"][0]["picks"][:2], len(page["weeks"]))
