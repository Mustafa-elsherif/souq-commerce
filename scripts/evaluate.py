"""Choose on the 90 days from 11 June 2011; test on the 90 days from 10 September 2011.

Writes docs/results.json and the test predictions the page export reads.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

from souq import clean, data, metrics, model
from souq import customers as c
from souq import recommend as rec

ROOT = Path(__file__).resolve().parent.parent
VALID, TEST = "2011-06-11", "2011-09-10"
FIRST = "2010-06-11"  # six months of history before the first training cutoff
EXPLORATORY = "Trees with the window's season"
GRID = [(f, a, 5.0) for f in (32, 64) for a in (5.0, 15.0)]


def customer_models(db, cutoff: str) -> tuple[dict, dict]:
    """Train on every 30-day cutoff whose 90-day window ends by `cutoff`."""
    last = str(np.datetime64(cutoff) - np.timedelta64(c.WINDOW, "D"))
    snaps = [c.snapshot(db, d) for d in model.cutoffs(FIRST, last)]
    train = c.stack(snaps)
    seasoned = np.concatenate([model.with_season(s) for s in snaps])
    target = c.snapshot(db, cutoff)
    probabilistic = model.Probabilistic(snaps[-1])
    forecasts = {
        "Next 90 days like the last 90": model.naive(target),
        "BG/NBD and Gamma-Gamma": (probabilistic.returning(target), probabilistic.spend(target)),
        "Trees": (
            model.returning().fit(train.x, train.returned).predict_proba(target.x)[:, 1],
            model.spending().fit(train.x, train.spend).predict(target.x),
        ),
        "Trees with the window's season": (
            model.returning()
            .fit(seasoned, train.returned)
            .predict_proba(model.with_season(target))[:, 1],
            model.spending().fit(seasoned, train.spend).predict(model.with_season(target)),
        ),
    }
    report = {
        "cutoff": cutoff,
        "training_cutoffs": len(snaps),
        "training_rows": len(train.x),
        "customers": len(target.x),
        "models": {},
    }
    for name, (p, spend) in forecasts.items():
        report["models"][name] = {
            "returning": metrics.returning(target.returned, p),
            "spend": metrics.spending(target.spend, spend),
        }
    report["probabilistic_parameters"] = {
        k: round(float(v), 5)
        for k, v in {**probabilistic.bg.__dict__, **probabilistic.gg.__dict__}.items()
    }
    return report, {"target": target, "forecasts": forecasts}


def recommendations(db) -> tuple[dict, dict]:
    valid = rec.baskets(db, VALID)
    rows = np.array(sorted(valid.new))
    grid = {}
    for f, a, reg in GRID:
        m = rec.ALS.fit(valid.bought, factors=f, alpha=a, reg=reg)
        grid[f"{f} factors, alpha {a:g}"] = rec.evaluate(
            rec.top(m.scores(rows), valid, rows), valid, rows
        )
    best = max(grid, key=lambda k: grid[k]["recall_at_10"])
    f, a, reg = GRID[list(grid).index(best)]
    test = rec.baskets(db, TEST)
    rows = np.array(sorted(test.new))
    als = rec.ALS.fit(test.bought, factors=f, alpha=a, reg=reg)
    everyone = np.arange(len(test.customers))
    picks = {
        "Most bought lately": rec.top(rec.popular(test, rows), test, rows),
        "Bought by similar customers": rec.top(rec.cosine(test, rows), test, rows),
        "Implicit ALS": rec.top(als.scores(rows), test, rows),
    }
    report = {
        "validation_grid": grid,
        "chosen": best,
        "test": {k: rec.evaluate(v, test, rows) for k, v in picks.items()},
        "products": int(len(test.products)),
    }
    picked = rec.top(als.scores(everyone), test, everyone)
    reasons = np.array(
        [[als.because(test.bought[u].indices, j) for j in row[:6]] for u, row in enumerate(picked)]
    )
    return report, {"baskets": test, "picks": picked, "reasons": reasons}


def main() -> dict:
    db = data.connect(data.fetch(ROOT / "data"))
    cleaning = clean.build(db)
    valid, _ = customer_models(db, VALID)
    test, kept = customer_models(db, TEST)
    recs, picks = recommendations(db)
    honest = [k for k in valid["models"] if k != EXPLORATORY]
    chosen = max(honest, key=lambda k: valid["models"][k]["returning"]["auc"])
    report = {
        "cleaning": cleaning,
        "chosen_on_validation": chosen,
        "validation": valid,
        "test": test,
        "recommendations": recs,
        "note": "The season feature was added after a first look at the test window "
        "showed every model forecasting too little; read that row as "
        "exploratory.",
    }
    (ROOT / "docs" / "results.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    t, fc = kept["target"], kept["forecasts"]
    b = picks["baskets"]
    np.savez_compressed(
        ROOT / "data" / "test_predictions.npz",
        customer=t.customer,
        x=t.x,
        returned=t.returned,
        spend=t.spend,
        p=fc[chosen][0],
        expected=fc[chosen][1],
        p_trees=fc["Trees"][0],
        expected_trees=fc["Trees"][1],
        rec_customers=b.customers,
        rec_products=b.products,
        picks=picks["picks"],
        reasons=picks["reasons"],
        new_rows=np.array(sorted(b.new)),
        new_items=np.array([",".join(map(str, sorted(b.new[r]))) for r in sorted(b.new)]),
    )
    return report


if __name__ == "__main__":
    started = time.time()
    r = main()
    for split in ("validation", "test"):
        print(
            split,
            {
                k: (
                    v["returning"]["auc"],
                    v["spend"]["total_ratio"],
                    v["spend"]["top_tenth_capture"],
                )
                for k, v in r[split]["models"].items()
            },
        )
    print(r["recommendations"]["chosen"], r["recommendations"]["test"])
    print(f"{time.time() - started:.0f} s", file=sys.stderr)
