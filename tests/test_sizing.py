from math import log, log1p

import numpy as np
import pytest

from experiments import sizing as experiment
from trader import lmsr
from trader.sizing import best_buy, best_sale, small_edge_stake, textbook_kelly

YES = [True, False]


def stake(p, q, wealth, b, kappa=1.0):
    return best_buy([p, 1 - p], [q, 1 - q], YES, b, wealth, [0, 0], 0.999 * wealth, kappa)[0]


def growth(p, q, wealth, b, m):
    return q * log1p((lmsr.shares_bought(p, m, b) - m) / wealth) + (1 - q) * log1p(-m / wealth)


@pytest.mark.parametrize("p, q", [(0.2, 0.3), (0.5, 0.55), (0.7, 0.95)])
def test_textbook_kelly_when_the_price_does_not_move(p, q):
    assert stake(p, q, 100, 1e8) == pytest.approx(textbook_kelly(p, q, 100), abs=1e-2)
    assert stake(p, q, 100, 1e8, kappa=0.5) == pytest.approx(textbook_kelly(p, q, 100) / 2, abs=1e-2)


@pytest.mark.parametrize("p", [0.1, 0.4, 0.8])
@pytest.mark.parametrize("ratio", [0.3, 1.0, 2.5])
def test_small_edge_formulas(p, ratio):
    b, w, q = 1000.0, 1000.0 * ratio, p + 1e-4
    m = stake(p, q, w, b)
    assert m == pytest.approx(small_edge_stake(p, q, w, b), rel=0.02)
    moved = lmsr.price_after_buying(p, m, b) - p
    assert moved == pytest.approx(1e-4 * w / (w + b), rel=0.02)
    lost = growth(p, q, w, b, textbook_kelly(p, q, w)) / growth(p, q, w, b, m)
    assert lost == pytest.approx(1 - ratio ** 2, abs=0.02)


def test_first_order_condition():
    p, q, w, b = 0.35, 0.5, 140.0, 100.0
    m = stake(p, q, w, b)
    new = lmsr.price_after_buying(p, m, b)
    assert q * (1 - new) * (w - m) == pytest.approx((1 - q) * new * (w - m + lmsr.shares_bought(p, m, b)), rel=1e-4)


def test_the_most_one_market_can_pay():
    p, q, b = 0.4, 0.5, 100.0
    kl = q * log(q / p) + (1 - q) * log((1 - q) / (1 - p))
    m = lmsr.amount_to_reach(p, q, b)
    assert q * lmsr.shares_bought(p, m, b) - m == pytest.approx(b * kl)


def test_a_bet_held_on_the_other_side_makes_the_stake_larger():
    alone = best_buy([0.4, 0.6], [0.5, 0.5], YES, 100, 100, [0, 0], 90)[0]
    hedge = best_buy([0.4, 0.6], [0.5, 0.5], YES, 100, 100, [0, 40], 90)[0]
    assert hedge > alone


def test_sale_of_an_overpriced_bet():
    s, gain = best_sale([0.7, 0.3], [0.5, 0.5], YES, 100, 100, [40, 0], 40)
    assert 0 < s <= 40 and gain > 0
    assert best_sale([0.4, 0.6], [0.5, 0.5], YES, 100, 100, [10, 0], 10) == (0.0, 0.0)


def test_the_experiment_uses_the_same_stake_as_the_bot():
    p, q, w = np.array([0.2, 0.4, 0.7]), np.array([0.3, 0.5, 0.8]), np.array([50.0, 137.0, 400.0])
    assert experiment.optimum(p, q, w) == pytest.approx([stake(*x, experiment.B) for x in zip(p, q, w)], abs=1e-3)
