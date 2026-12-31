"""Fair probabilities: draws in football and rugby, and opinions mixed with the price."""
from math import erf, exp, lgamma, log, sqrt


def poisson(k, lam):
    return exp(k * log(lam) - lam - lgamma(k + 1))


def match_law(lam1, lam2, kmax=25):
    """P(team 1 wins), P(draw), P(team 2 wins) when goals are independent Poisson."""
    p1 = [poisson(k, lam1) for k in range(kmax + 1)]
    p2 = [poisson(k, lam2) for k in range(kmax + 1)]
    win1 = sum(p1[i] * p2[j] for i in range(kmax + 1) for j in range(i))
    draw = sum(p1[i] * p2[i] for i in range(kmax + 1))
    return win1, draw, 1 - win1 - draw


def bisect(f, lo, hi, n=60):
    """Zero of an increasing function on [lo, hi]."""
    for _ in range(n):
        mid = (lo + hi) / 2
        if f(mid) < 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def football(split, goals):
    """Match law from two numbers: split = P(team 1 wins | no draw), read in the market,
    and the expected number of goals in the match. The draw follows from them."""
    def gap(lam1):
        w1, _, w2 = match_law(lam1, goals - lam1)
        return w1 / (w1 + w2) - split
    lam1 = bisect(gap, 1e-6, goals - 1e-6)
    return match_law(lam1, goals - lam1)


def normal_cdf(x):
    return (1 + erf(x / sqrt(2))) / 2


def rugby(split, sigma):
    """Same idea with a normal points difference: a draw is a difference below 1/2."""
    def law(mean):
        w1 = 1 - normal_cdf((0.5 - mean) / sigma)
        w2 = normal_cdf((-0.5 - mean) / sigma)
        return w1, 1 - w1 - w2, w2
    mean = bisect(lambda m: law(m)[0] / (law(m)[0] + law(m)[2]) - split, -5 * sigma, 5 * sigma)
    return law(mean)


def pool(opinion, prices, w):
    """Geometric pool q_i ~ opinion_i^w * price_i^(1 - w): the law that minimises
    w KL(q | opinion) + (1 - w) KL(q | prices)."""
    raw = [a ** w * p ** (1 - w) for a, p in zip(opinion, prices)]
    total = sum(raw)
    return [r / total for r in raw]
