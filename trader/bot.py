"""Picks the next order in a market: which bet, buy or sell, and how much."""
from . import lmsr
from .sizing import best_buy, best_sale

LIMITS = {
    "kappa": 0.5,             # half Kelly
    "min_edge": 0.08,         # edge left once the order has moved the price
    "min_gain": 0.15,         # certainty equivalent, in credits
    "max_order": 0.20,        # share of total wealth spent in one order
    "max_loss": 0.35,         # share of total wealth that one market may lose
    "ignore_below": 0.05,     # outcomes too unlikely to count in max_loss
    "longshot_price": 0.15,   # a bet cheaper than this...
    "longshot_max": 0.05,     # ...never weighs more than this share of wealth
    "halve_below": 0.88,      # stakes are halved under 88% of the starting wealth
    "stop_below": 0.77,       # and buying stops under 77%
}


def bets(n):
    """Every bet of a market with n outcomes, as {(outcome, side): outcomes covered}."""
    out = {}
    for i in range(n):
        out[i, "yes"] = [j == i for j in range(n)]
        if n > 2:                      # with two outcomes, "no" on one is "yes" on the other
            out[i, "no"] = [j != i for j in range(n)]
    return out


def opposite(name, n):
    """The bet that covers the other outcomes."""
    i, side = name
    if n == 2:
        return 1 - i, side
    return i, "no" if side == "yes" else "yes"


def payoff(shares, n):
    """What the shares held pay in each outcome."""
    out = [0.0] * n
    for name, s in shares.items():
        for i, covered in enumerate(bets(n)[name]):
            if covered:
                out[i] += s
    return out


def buy_cap(prices, fair, covers, held, cash, total, pays, lim):
    """Largest amount the limits allow on a bet of which `held` shares are already owned."""
    p = lmsr.bet_price(prices, covers)
    cap = min(cash, lim["max_order"] * total)
    committed = sum(pi * x for pi, x in zip(prices, pays))
    for q, covered, x in zip(fair, covers, pays):
        if not covered and q >= lim["ignore_below"]:
            cap = min(cap, lim["max_loss"] * total - (committed - x))
    if p < lim["longshot_price"]:
        cap = min(cap, lim["longshot_max"] * total - held * p)
    return max(cap, 0.0)


def next_order(prices, fair, b, cash, other=0.0, shares=None, start=None, limits=None):
    """Order worth the most right now, as a dictionary, or None.

    cash is what can be spent, other the value of the bets held in other markets, shares
    the bets held in this one, start the wealth on the first day.
    """
    lim = {**LIMITS, **(limits or {})}
    shares = shares or {}
    n = len(prices)
    pays = payoff(shares, n)
    outside = cash + other
    total = outside + sum(p * x for p, x in zip(prices, pays))
    start = start or total
    kappa = lim["kappa"] / 2 if total < lim["halve_below"] * start else lim["kappa"]

    orders = []
    for name, covers in bets(n).items():
        q, held = lmsr.bet_price(fair, covers), shares.get(name, 0.0)
        # buying the opposite of a bet we hold is the same trade as selling it, but it ties up cash
        if total >= lim["stop_below"] * start and shares.get(opposite(name, n), 0.0) <= 1e-9:
            cap = buy_cap(prices, fair, covers, held, cash, total, pays, lim)
            amount, gain = best_buy(prices, fair, covers, b, outside, pays, cap, kappa)
            if amount > 0:
                s = lmsr.shares_bought(lmsr.bet_price(prices, covers), amount, b)
                orders.append({"side": "buy", "bet": name, "amount": amount, "shares": s,
                               "price": amount / s, "fair": q, "edge": q - amount / s, "gain": gain})
        if held > 1e-9:
            s, gain = best_sale(prices, fair, covers, b, outside, pays, held, kappa)
            if s > 0:
                r = -lmsr.cost(lmsr.bet_price(prices, covers), -s, b)
                orders.append({"side": "sell", "bet": name, "amount": r, "shares": s,
                               "price": r / s, "fair": q, "edge": r / s - q, "gain": gain})
    orders = [o for o in orders if o["edge"] >= lim["min_edge"] and o["gain"] >= lim["min_gain"]]
    return max(orders, key=lambda o: o["gain"], default=None)
