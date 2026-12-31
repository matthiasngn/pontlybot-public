"""Kelly stake against an LMSR maker, price impact included."""
from math import exp, log, sqrt

from . import lmsr


def argmax(f, lo, hi, tol=1e-6):
    """Maximum of a concave function on [lo, hi], by golden section."""
    g = (sqrt(5) - 1) / 2
    c, d = hi - g * (hi - lo), lo + g * (hi - lo)
    fc, fd = f(c), f(d)
    while hi - lo > tol:
        if fc < fd:
            lo, c, fc = c, d, fd
            d = lo + g * (hi - lo)
            fd = f(d)
        else:
            hi, d, fd = d, c, fc
            c = hi - g * (hi - lo)
            fc = f(c)
    return (lo + hi) / 2


def log_wealth(fair, wealth):
    if min(wealth) <= 0:
        return float("-inf")
    return sum(q * log(w) for q, w in zip(fair, wealth))


def shrink(fair, prices, kappa):
    """Fractional Kelly: bet as if the edge were kappa times what we believe."""
    return [kappa * q + (1 - kappa) * p for q, p in zip(fair, prices)]


def best_buy(prices, fair, covers, b, cash, payoff, cap, kappa=1.0):
    """Amount in [0, cap] that maximises expected log wealth, and what it is worth.

    cash is the wealth outside this market. payoff[i] is what the shares already held in
    the market pay if outcome i happens, so that existing bets count as hedges.
    Returns (amount, gain), the gain being a certainty equivalent.
    """
    if cap <= 0:
        return 0.0, 0.0
    p = lmsr.bet_price(prices, covers)
    belief = shrink(fair, prices, kappa)

    def utility(m):
        s = lmsr.shares_bought(p, m, b)
        return log_wealth(belief, [cash - m + x + (s if c else 0) for x, c in zip(payoff, covers)])

    m = argmax(utility, 0.0, cap)
    gain = exp(utility(m)) - exp(utility(0.0))
    return (m, gain) if gain > 0 else (0.0, 0.0)


def best_sale(prices, fair, covers, b, cash, payoff, held, kappa=1.0):
    """Number of shares to sell among the `held` ones, and what the sale is worth."""
    p = lmsr.bet_price(prices, covers)
    belief = shrink(fair, prices, kappa)

    def utility(s):
        r = -lmsr.cost(p, -s, b)
        return log_wealth(belief, [cash + r + x - (s if c else 0) for x, c in zip(payoff, covers)])

    s = argmax(utility, 0.0, held)
    gain = exp(utility(s)) - exp(utility(0.0))
    return (s, gain) if gain > 0 else (0.0, 0.0)


def textbook_kelly(p, q, wealth):
    """Kelly stake on a bet bought at a fixed price p."""
    return wealth * max(q - p, 0) / (1 - p)


def small_edge_stake(p, q, wealth, b):
    """First-order stake with impact: the textbook one with bankroll wealth * b / (wealth + b)."""
    return textbook_kelly(p, q, wealth * b / (wealth + b))
