import numpy as np
import pytest

from souq import model
from souq.customers import NAMES, Snapshot


def fake(n=300, cutoff="2011-09-10", seed=0):
    rng = np.random.default_rng(seed)
    x = np.zeros((n, len(NAMES)))
    x[:, NAMES.index("purchase_days")] = rng.integers(1, 12, n)
    x[:, NAMES.index("repeat_days")] = x[:, NAMES.index("purchase_days")] - 1
    x[:, NAMES.index("age")] = rng.uniform(100, 600, n)
    x[:, NAMES.index("span")] = x[:, NAMES.index("age")] * rng.uniform(0, 1, n)
    x[x[:, NAMES.index("repeat_days")] == 0, NAMES.index("span")] = 0
    x[:, NAMES.index("mean_order")] = rng.gamma(3, 100, n)
    x[:, NAMES.index("sales_last_90")] = rng.gamma(1, 50, n) * (rng.random(n) < 0.4)
    x[:, NAMES.index("days_last_90")] = (x[:, NAMES.index("sales_last_90")] > 0).astype(float)
    days = rng.poisson(1.0, n).astype(float)
    return Snapshot(cutoff, np.arange(n), x, days, days * rng.gamma(3, 100, n))


def test_cutoffs_step_by_thirty_days():
    days = model.cutoffs("2011-01-01", "2011-03-15")
    assert days == ["2011-01-01", "2011-01-31", "2011-03-02"]


def test_season_is_the_day_of_the_year():
    out = model.with_season(fake(cutoff="2011-09-10"))
    assert out.shape[1] == len(NAMES) + 1 and (out[:, -1] == 252).all()


def test_naive_rule_repeats_the_last_90_days():
    s = fake()
    back, spend = model.naive(s)
    assert np.array_equal(back, s.column("days_last_90"))
    assert np.array_equal(spend, s.column("sales_last_90"))


def test_probabilistic_forecasts_are_sensible():
    s = fake()
    m = model.Probabilistic(s)
    back, spend = m.returning(s), m.spend(s)
    assert ((back >= 0) & (back <= 1)).all() and (spend >= 0).all()
    recent = Snapshot(s.cutoff, s.customer[:2], s.x[:2].copy(), s.future_days[:2], s.spend[:2])
    recent.x[:, NAMES.index("repeat_days")] = 5
    recent.x[:, NAMES.index("purchase_days")] = 6
    recent.x[:, NAMES.index("age")] = 400
    recent.x[:, NAMES.index("span")] = [390, 100]  # same history, one has gone quiet
    lively, quiet = m.returning(recent)
    assert lively > quiet


@pytest.mark.parametrize("make", [model.returning, model.spending])
def test_tree_settings_are_fixed(make):
    assert make().random_state == 0 and make().max_iter == 300
