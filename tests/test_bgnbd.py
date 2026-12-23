import numpy as np
import pytest

from souq import bgnbd, clean
from souq import customers as c

# Fitted on the 2011-06-11 snapshot with the lifetimes package (version 0.11.3), as an
# independent check of the formulas.
LIFETIMES = {"r": 0.68209, "alpha": 66.3964, "a": 0.156772, "b": 3.35403}
GAMMA_GAMMA = {"p": 2.55735, "q": 3.52407, "gamma": 387.927}


def simulate(n=4000, seed=0, r=0.8, alpha=20.0, a=0.6, b=2.5, days=365.0):
    """Customers drawn from the BG/NBD story itself."""
    rng = np.random.default_rng(seed)
    lam = rng.gamma(r, 1 / alpha, n)
    p = rng.beta(a, b, n)
    x = np.zeros(n)
    t_x = np.zeros(n)
    for i in range(n):
        t = 0.0
        while True:
            t += rng.exponential(1 / lam[i])
            if t > days:
                break
            x[i] += 1
            t_x[i] = t
            if rng.random() < p[i]:
                break
    return x, t_x, np.full(n, days)


def test_fit_recovers_simulated_parameters():
    x, t_x, T = simulate()
    m = bgnbd.BGNBD.fit(x, t_x, T)
    assert m.r == pytest.approx(0.8, rel=0.2) and m.alpha == pytest.approx(20, rel=0.25)
    assert m.a == pytest.approx(0.6, rel=0.35) and m.b == pytest.approx(2.5, rel=0.45)


def test_alive_and_expected_behave():
    m = bgnbd.BGNBD(0.7, 60.0, 0.2, 3.0)
    assert m.alive(np.array([0.0]), np.array([0.0]), np.array([300.0]))[0] == 1.0
    recent, stale = m.alive(np.array([5.0, 5.0]), np.array([290.0, 40.0]), np.array([300.0] * 2))
    assert recent > stale
    e = m.expected(90, np.array([5.0]), np.array([290.0]), np.array([300.0]))[0]
    assert 0 < e < 5
    assert m.any_purchase(90, np.array([5.0]), np.array([290.0]), np.array([300.0]))[0] < 1


def test_matches_an_independent_implementation(db):
    clean.build(db)
    s = c.snapshot(db, "2011-06-11")
    m = bgnbd.BGNBD.fit(s.column("repeat_days"), s.column("span"), s.column("age"))
    for k, v in LIFETIMES.items():
        assert getattr(m, k) == pytest.approx(v, rel=2e-3)
    g = bgnbd.GammaGamma.fit(s.column("purchase_days"), s.column("mean_order"))
    for k, v in GAMMA_GAMMA.items():
        assert getattr(g, k) == pytest.approx(v, rel=2e-3)
