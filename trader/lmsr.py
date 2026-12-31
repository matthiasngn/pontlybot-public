"""Prices and costs of a logarithmic market scoring rule (LMSR) maker with liquidity b.

The maker's prices are p_i = exp(s_i / b) / sum_j exp(s_j / b), where s_i is the number
of shares of outcome i in circulation. The cost of a trade depends on the prices only,
so the shares never appear below.

A bet pays 1 if the outcome falls in a given set. Its price p is the sum of the prices
in the set: "yes on i" covers {i}, "no on i" covers every other outcome.
"""
from math import exp, log


def bet_price(prices, covers):
    return sum(p for p, c in zip(prices, covers) if c)


def shares_bought(p, amount, b):
    """Shares received when spending `amount` on a bet priced p."""
    return b * log((exp(amount / b) - 1 + p) / p)


def cost(p, shares, b):
    """Price paid for `shares` of a bet priced p. Minus the proceeds if shares < 0."""
    return b * log(1 - p + p * exp(shares / b))


def price_after_buying(p, amount, b):
    return 1 - (1 - p) * exp(-amount / b)


def amount_to_reach(p, target, b):
    """Amount that moves the price of the bet from p up to target."""
    return b * log((1 - p) / (1 - target))


def prices_after(prices, covers, shares, b):
    """All the prices of the market once `shares` of the bet have been bought."""
    w = [p * exp(shares / b) if c else p for p, c in zip(prices, covers)]
    total = sum(w)
    return [x / total for x in w]
