import random

import pytest

from trader import lmsr
from trader.bot import LIMITS, bets, next_order, opposite, payoff
from trader.fair import football
from trader.paper import PaperMarket, trade_until_idle

OPENING = [0.41, 0.31, 0.28]
FAIR = football(0.41 / 0.69, 4.5)


def random_law(rng, n):
    w = [rng.random() + 0.02 for _ in range(n)]
    return [x / sum(w) for x in w]


def test_bets_of_a_market():
    assert set(bets(2)) == {(0, "yes"), (1, "yes")}
    assert len(bets(3)) == 6
    assert payoff({(1, "no"): 10, (0, "yes"): 5}, 3) == [15, 0, 10]


def test_bets_against_an_overpriced_draw():
    order = next_order(OPENING, FAIR, 100, 137)
    assert (order["side"], order["bet"]) == ("buy", (1, "no"))
    assert order["edge"] >= LIMITS["min_edge"]


def test_does_nothing_without_an_edge():
    assert next_order(OPENING, OPENING, 100, 137) is None


def test_smaller_stakes_then_none_after_a_loss():
    free = {"min_gain": 0}
    before = next_order(OPENING, FAIR, 100, 115, limits=free)["amount"]
    halved = next_order(OPENING, FAIR, 100, 115, start=137, limits=free)["amount"]
    assert halved == pytest.approx(before / 2, rel=0.1)
    assert next_order(OPENING, FAIR, 100, 100, start=137, limits=free) is None


def test_sells_what_has_become_too_expensive():
    order = next_order([0.8, 0.2], [0.6, 0.4], 100, 100, shares={(0, "yes"): 50})
    assert order["side"] == "sell" and order["shares"] <= 50


@pytest.mark.parametrize("n", [2, 4])
def test_selling_a_bet_is_buying_its_opposite(n):
    for name, covers in bets(n).items():
        assert [a != b for a, b in zip(covers, bets(n)[opposite(name, n)])] == [True] * n
    # 20 shares of each side always pay 20, so both trades leave the same wealth everywhere
    assert lmsr.cost(0.7, 20, 100) - 20 == pytest.approx(lmsr.cost(0.3, -20, 100))


@pytest.mark.parametrize("seed", range(40))
def test_limits_hold_in_random_markets(seed):
    rng = random.Random(seed)
    n = rng.randint(2, 6)
    prices, fair = random_law(rng, n), random_law(rng, n)
    start = rng.uniform(80, 400)
    market = PaperMarket(prices, 100)
    cash, shares, orders = trade_until_idle(market, fair, start)
    assert sum(market.prices) == pytest.approx(1)
    assert cash >= 0 and all(s >= -1e-9 for s in shares.values())
    if orders:
        assert orders[0]["amount"] <= LIMITS["max_order"] * start + 1e-6
    pays = payoff(shares, n)
    # the cost function is convex, so the bets are worth more than they cost at the last prices
    assert cash + sum(p * x for p, x in zip(market.prices, pays)) >= start - 1e-6
    assert sum(q * (cash + x) for q, x in zip(fair, pays)) >= start - 1e-6
    worst = min(cash + x for q, x in zip(fair, pays) if q >= LIMITS["ignore_below"])
    assert worst >= (1 - LIMITS["max_loss"]) * start - 1e-6
