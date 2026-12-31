import random
from math import exp, log, sqrt

import numpy as np
import pytest

from trader.fair import football, match_law, pool, rugby


@pytest.mark.parametrize("a, b", [(1.4, 1.1), (3.0, 1.5), (0.3, 2.2)])
def test_draw_is_the_skellam_probability_of_zero(a, b):
    assert match_law(a, b)[1] == pytest.approx(exp(-a - b) * np.i0(2 * sqrt(a * b)), abs=1e-9)


@pytest.mark.parametrize("model, scale", [(football, 2.7), (football, 4.5), (rugby, 17.0)])
@pytest.mark.parametrize("split", [0.1, 0.5, 0.83])
def test_models_keep_the_split_they_are_given(model, scale, split):
    w1, draw, w2 = model(split, scale)
    assert w1 + draw + w2 == pytest.approx(1)
    assert w1 / (w1 + w2) == pytest.approx(split, abs=1e-6)
    assert model(1 - split, scale) == pytest.approx((w2, draw, w1), abs=1e-6)


def test_pool_goes_from_the_price_to_the_opinion():
    opinion, prices = [0.65, 0.22, 0.13], [0.26, 0.50, 0.24]
    assert pool(opinion, prices, 0) == pytest.approx(prices)
    assert pool(opinion, prices, 1) == pytest.approx(opinion)


def test_pool_minimises_the_weighted_divergence():
    opinion, prices, w = [0.65, 0.22, 0.13], [0.26, 0.50, 0.24], 0.4

    def objective(q):
        return sum(x * (w * log(x / a) + (1 - w) * log(x / p)) for x, a, p in zip(q, opinion, prices))
    best = pool(opinion, prices, w)
    rng = random.Random(0)
    for _ in range(200):
        q = [x * exp(rng.gauss(0, 0.2)) for x in best]
        assert objective([x / sum(q) for x in q]) >= objective(best) - 1e-12
