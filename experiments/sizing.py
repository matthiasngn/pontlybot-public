"""What the price impact does to Kelly betting.

python -m experiments.sizing writes results/sizing.json and docs/img/sizing.png.
"""
import json
from pathlib import Path

import numpy as np

from experiments.style import BLUE, GREY, INK, ORANGE, plt
from trader.sizing import small_edge_stake

ROOT = Path(__file__).resolve().parents[1]
B = 100.0
rng = np.random.default_rng(2026)


def shares(p, m):
    return B * np.log((np.exp(m / B) - 1 + p) / p)


def growth(p, q, w, m):
    """Expected growth of log wealth when m is spent on a bet priced p and worth q."""
    return q * np.log1p((shares(p, m) - m) / w) + (1 - q) * np.log1p(-m / w)


def textbook(p, q, w):
    return w * (q - p) / (1 - p)


def optimum(p, q, w):
    """Stake with impact: zero of the derivative of growth(), by bisection on arrays."""
    lo = np.zeros(np.broadcast(p, q, w).shape)
    hi = np.minimum(textbook(p, q, w), B * np.log((1 - p) / (1 - q))) + lo
    for _ in range(50):
        m = (lo + hi) / 2
        new = 1 - (1 - p) * np.exp(-m / B)
        up = q * (1 - new) * (w - m) > (1 - q) * new * (w - m + shares(p, m))
        lo, hi = np.where(up, m, lo), np.where(up, hi, m)
    return (lo + hi) / 2


def season(rule, noise, paths=4000, bets=300, start=50.0, edge=0.10):
    """Wealth after each of `bets` independent markets. The true probability of the bet is
    `edge` above its price; the trader sees it with an error `noise` in log-odds."""
    w = np.full(paths, start)
    out = [w]
    for _ in range(bets):
        p = rng.uniform(0.15, 0.75, paths)
        q = p + edge
        seen = q if noise == 0 else 1 / (1 + np.exp(-np.log(q / (1 - q)) - noise * rng.standard_normal(paths)))
        m = np.where(seen > p, rule(p, np.maximum(seen, p + 1e-9), w), 0.0)
        won = rng.random(paths) < q
        w = w - m + np.where(won, shares(p, m), 0.0)
        out.append(w)
    return np.array(out)


RULES = {
    "textbook Kelly": textbook,
    "half of textbook Kelly": lambda p, q, w: textbook(p, q, w) / 2,
    "Kelly with impact": optimum,
    "half Kelly with impact": lambda p, q, w: optimum(p, p + (q - p) / 2, w),
}


def draw(medians):
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.4, 2.7), gridspec_kw={"wspace": 0.42})
    ratio = np.linspace(0.01, 2.5, 200)
    p, q, w = 0.4, 0.5, ratio * B
    best = growth(p, q, w, optimum(p, q, w))
    a.plot(ratio, np.ones_like(ratio), color=BLUE)
    a.plot(ratio, growth(p, q, w, textbook(p, q, w)) / best, color=ORANGE)
    a.plot(ratio, 1 - ratio ** 2, color=INK, lw=0.9, ls=(0, (1, 1.5)))
    a.axhline(0, color=GREY, lw=0.8)
    a.set(xlim=(0, 2.5), ylim=(-2, 1.3), xlabel="wealth $W$ / liquidity $b$",
          title="(a) Growth rate, relative to the best stake")
    a.text(2.48, 1.07, "Kelly with impact", ha="right", color=INK)
    a.text(1.80, -0.42, "textbook Kelly,\n10-point edge", color=INK, va="center")
    a.text(1.52, -1.62, "$1-(W/b)^2$", ha="right", color=INK)

    for name, m in medians.items():
        b.plot(m, color=BLUE if "impact" in name else ORANGE, ls=(0, (4, 2)) if "half" in name else "-")
        b.text(len(m) + 4, m[-1], name.replace("half of", "half"), va="center", color=INK)
    b.axhline(B, color=GREY, lw=0.8, zorder=1)
    b.text(4, B + 12, "$b$", color=GREY)
    b.set(xlim=(0, 300), ylim=(0, 660), xlabel="number of bets", title="(b) Median wealth in simulation, from 50")
    fig.savefig(ROOT / "docs/img/sizing.png")


def main():
    res = {"liquidity": B, "one_bet": [], "season": {}}
    for ratio in (0.5, 1.0, 1.3, 2.0):
        w, p, q = ratio * B, 0.4, 0.5
        best = optimum(p, q, w)
        res["one_bet"].append({
            "wealth_over_b": ratio, "price": p, "belief": q,
            "textbook": round(textbook(p, q, w), 2), "with_impact": round(float(best), 2),
            "small_edge_formula": round(small_edge_stake(p, q, w, B), 2),
            "textbook_growth_over_best": round(float(growth(p, q, w, textbook(p, q, w)) / growth(p, q, w, best)), 2),
        })

    medians = {}
    for name, rule in RULES.items():
        res["season"][name] = {}
        for label, noise in (("exact beliefs", 0.0), ("noisy beliefs", 0.3)):
            w = season(rule, noise)
            if noise == 0:
                medians[name] = np.median(w, axis=1)
            res["season"][name][label] = {"median": round(float(np.median(w[-1]))),
                                          "one in twenty below": round(float(np.quantile(w[-1], 0.05)))}
    draw(medians)
    (ROOT / "results/sizing.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
