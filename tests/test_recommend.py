import numpy as np
from scipy import sparse

from souq import recommend as r


def toy():
    """Two groups of customers with their own tastes; customer 0 has not seen product 2."""
    rows = [[3, 2, 0, 0, 0], [2, 3, 1, 0, 0], [1, 1, 2, 0, 0], [0, 0, 0, 2, 3], [0, 0, 0, 3, 1]]
    bought = sparse.csr_matrix(np.array(rows, float))
    return r.Baskets(
        np.arange(5), np.array(list("ABCDE")), {}, bought, np.array([1, 1, 3, 9, 9]), {0: {2}}
    )


def test_cosine_prefers_what_similar_customers_bought():
    b = toy()
    picks = r.top(r.cosine(b, np.array([0])), b, np.array([0]), k=1)
    assert picks[0, 0] == 2


def test_popularity_ignores_taste_and_never_repeats():
    b = toy()
    picks = r.top(r.popular(b, np.array([0])), b, np.array([0]), k=3)
    assert set(picks[0]) == {2, 3, 4} and 0 not in picks[0]


def test_als_learns_the_two_groups():
    b = toy()
    model = r.ALS.fit(b.bought, factors=4, reg=0.1, alpha=5, rounds=20)
    s = model.scores(np.array([0]))[0]
    assert s[2] > s[3] and s[2] > s[4]


def test_scores_for_evaluation():
    b = toy()
    out = r.evaluate(np.array([[2, 3]]), b, np.array([0]))
    assert out == {"customers": 1, "hit_rate_at_2": 1.0, "precision_at_2": 0.5, "recall_at_2": 1.0}


def test_because_names_an_owned_product_of_the_same_taste():
    b = toy()
    model = r.ALS.fit(b.bought, factors=4, reg=0.1, alpha=5, rounds=20)
    owned = b.bought[0].indices
    assert model.because(owned, 2) in set(owned) and model.because(owned, 2) in (0, 1)
