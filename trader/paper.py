"""A market run by an LMSR maker, in memory, to try the bot without an exchange."""
from . import lmsr
from .bot import bets, next_order


class PaperMarket:
    def __init__(self, prices, b):
        self.prices = list(prices)
        self.b = b

    def trade(self, name, shares):
        """Buys shares of a bet (sells them if negative) and returns what it costs."""
        covers = bets(len(self.prices))[name]
        paid = lmsr.cost(lmsr.bet_price(self.prices, covers), shares, self.b)
        self.prices = lmsr.prices_after(self.prices, covers, shares, self.b)
        return paid


def trade_until_idle(market, fair, cash, other=0.0, start=None, limits=None, max_orders=12):
    """Lets the bot trade alone in a market. Returns its cash, its shares and its orders."""
    shares, orders = {}, []
    start = start or cash + other
    while len(orders) < max_orders:
        order = next_order(market.prices, fair, market.b, cash, other, shares, start, limits)
        if order is None:
            break
        s = order["shares"] if order["side"] == "buy" else -order["shares"]
        cash -= market.trade(order["bet"], s)
        shares[order["bet"]] = shares.get(order["bet"], 0.0) + s
        orders.append(order)
    return cash, shares, orders
