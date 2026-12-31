"""A football match opens with an overpriced draw. What does the bot do with 137 credits?"""
from trader.fair import football
from trader.paper import PaperMarket, trade_until_idle

names = ["home", "draw", "away"]
market = PaperMarket([0.41, 0.31, 0.28], b=100)
fair = football(split=0.41 / (0.41 + 0.28), goals=4.5)


def show(label, law):
    print(f"{label:7}" + "".join(f"{n:>7} {p:.2f}" for n, p in zip(names, law)))


show("prices", market.prices)
show("fair", fair)
cash, shares, orders = trade_until_idle(market, fair, cash=137.0)
for o in orders:
    i, side = o["bet"]
    print(f"{o['side']} {side} on {names[i]}: {o['amount']:.1f} credits at {o['price']:.2f}, worth {o['fair']:.2f}")
show("after", market.prices)
