import random
from math import exp, log

import pytest

from trader import lmsr


def total_cost(s, b):
    return b * log(sum(exp(x / b) for x in s))


def test_order_seen_on_the_exchange():
    # 8 credits on an outcome at 1.6 cents, b = 100: 182 shares at 4.4 cents, new price 9.2 cents
    s = lmsr.shares_bought(0.016, 8, 100)
    assert s == pytest.approx(182, abs=1.5)
    assert 8 / s == pytest.approx(0.044, abs=1e-3)
    assert lmsr.price_after_buying(0.016, 8, 100) == pytest.approx(0.092, abs=1e-3)


def test_cost_is_a_difference_of_the_cost_function():
    rng = random.Random(1)
    for _ in range(100):
        n, b = rng.randint(2, 6), rng.uniform(20, 300)
        s = [rng.uniform(-100, 100) for _ in range(n)]
        covers = [True] + [rng.random() < 0.5 for _ in range(n - 2)] + [False]
        x = rng.uniform(-50, 50)
        total = sum(exp(a / b) for a in s)
        prices = [exp(a / b) / total for a in s]
        after = [a + x if k else a for a, k in zip(s, covers)]
        paid = lmsr.cost(lmsr.bet_price(prices, covers), x, b)
        assert paid == pytest.approx(total_cost(after, b) - total_cost(s, b), abs=1e-9)
        new = lmsr.prices_after(prices, covers, x, b)
        total = sum(exp(a / b) for a in after)
        assert new == pytest.approx([exp(a / b) / total for a in after])


@pytest.mark.parametrize("p, m, b", [(0.05, 3, 100), (0.4, 25, 100), (0.9, 60, 50)])
def test_inverse_and_round_trip(p, m, b):
    s = lmsr.shares_bought(p, m, b)
    assert lmsr.cost(p, s, b) == pytest.approx(m)
    new = lmsr.price_after_buying(p, m, b)
    assert lmsr.cost(new, -s, b) == pytest.approx(-m)      # selling straight back returns the money
    assert lmsr.amount_to_reach(p, new, b) == pytest.approx(m)


def test_no_on_one_outcome_is_yes_on_all_the_others():
    prices, b = [0.41, 0.31, 0.28], 100
    together = lmsr.cost(0.59, 20, b)
    first = lmsr.cost(0.31, 20, b)
    then = lmsr.cost(lmsr.prices_after(prices, [False, True, False], 20, b)[2], 20, b)
    assert first + then == pytest.approx(together)
