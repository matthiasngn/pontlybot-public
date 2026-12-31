"""Is the draw model right? Test on the five big European football leagues.

The bot prices a draw from two numbers: how the wins split between the teams, and the
expected goals. Here the split comes from Elo ratings, since the data has no odds.
Everything is fitted on 2012-2019 and judged on 2019-2026.

python -m experiments.draws writes results/draws.json and docs/img/draws.png.
"""
import csv
import io
import json
from pathlib import Path
from urllib.request import urlopen

import numpy as np

from experiments.style import BLUE, INK, ORANGE, plt
from trader.fair import bisect, football

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ("https://raw.githubusercontent.com/datasets/football-datasets/"
          "16e062d0ce9c78034578bc319a8859abcbfc22db/datasets/{}/season-{:02d}{:02d}.csv")
LEAGUES = ["premier-league", "la-liga", "serie-a", "bundesliga", "ligue-1"]
FIRST, TRAIN, TEST, LAST = 10, 12, 19, 25      # seasons, by the year they start in
K, HOME = 20, 60                               # Elo update, home advantage in Elo points


def load(league, year):
    path = ROOT / "data" / f"{league}-{year}.csv"
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(urlopen(SOURCE.format(league, year, year + 1), timeout=60).read())
    rows = csv.DictReader(io.StringIO(path.read_text(encoding="utf-8")))
    return [(r["HomeTeam"], r["AwayTeam"], int(r["FTHG"]), int(r["FTAG"])) for r in rows if r["FTHG"]]


def matches():
    """One row per match: league, season, Elo gap before the match, goals of each team."""
    out = []
    for i, league in enumerate(LEAGUES):
        elo = {}
        for year in range(FIRST, LAST + 1):
            for home, away, gh, ga in load(league, year):
                for team in (home, away):
                    elo.setdefault(team, 1500 if year == FIRST else 1400)
                gap = elo[home] - elo[away]
                out.append((i, year, gap, gh, ga))
                expected = 1 / (1 + 10 ** (-(gap + HOME) / 400))
                move = K * ((gh > ga) + (gh == ga) / 2 - expected)
                elo[home] += move
                elo[away] -= move
    return np.array(out, dtype=float)


def fit_split(gap, home_win, n=30):
    """Logistic regression of the home wins on the Elo gap, by Newton's method."""
    x = np.column_stack([np.ones_like(gap), gap / 400])
    beta = np.zeros(2)
    for _ in range(n):
        p = 1 / (1 + np.exp(-x @ beta))
        beta += np.linalg.solve((x.T * (p * (1 - p))) @ x, x.T @ (home_win - p))
    return beta


def draw(grid, curve, factor, bins):
    fig, ax = plt.subplots(figsize=(4.6, 2.7))
    odds = factor * curve / (1 - curve)
    ax.plot(grid, 100 * odds / (1 + odds), color=BLUE, label=f"model, draw odds × {factor:.2f}")
    ax.plot(grid, 100 * curve, color=ORANGE, ls=(0, (4, 2)), label="model")
    ax.errorbar([k["split"] for k in bins], [100 * k["observed"] for k in bins], [100 * k["ci95"] for k in bins],
                fmt="o", ms=4, color=INK, elinewidth=0.9, label="observed, 95% interval")
    ax.set(xlim=(0.1, 1), ylim=(10, 35), xlabel="P(home side wins | no draw), from Elo ratings",
           title="Matches drawn, 2019 to 2026 (%)")
    ax.legend(loc="lower left", fontsize=8)
    fig.savefig(ROOT / "docs/img/draws.png")


def main():
    m = matches()
    league, year, gap, gh, ga = m.T
    train, test = (year >= TRAIN) & (year < TEST), year >= TEST
    drawn = gh == ga

    a, c = fit_split(gap[train & ~drawn], (gh > ga)[train & ~drawn])
    split = 1 / (1 + np.exp(-(a + c * gap / 400)))
    goals = [float((gh + ga)[train & (league == i)].mean()) for i in range(len(LEAGUES))]

    grid = np.linspace(0.02, 0.98, 97)
    curves = np.array([[football(s, g)[1] for s in grid] for g in goals])
    model = np.array([np.interp(s, grid, curves[int(i)]) for s, i in zip(split, league)])

    odds = model / (1 - model)
    factor = bisect(lambda f: float((f * odds / (1 + f * odds))[train].sum() - drawn[train].sum()), 0.5, 2.0)
    fixed = factor * odds / (1 + factor * odds)

    def logloss(p):
        p = np.broadcast_to(p, drawn.shape)[test]
        return float(-np.where(drawn[test], np.log(p), np.log(1 - p)).mean())

    base = float(drawn[train].mean())
    res = {
        "matches_train": int(train.sum()), "matches_test": int(test.sum()),
        "goals_per_match": dict(zip(LEAGUES, [round(g, 2) for g in goals])),
        "home_share_of_wins": {"train": round(float((gh > ga)[train & ~drawn].mean()), 3),
                               "test": round(float((gh > ga)[test & ~drawn].mean()), 3)},
        "draws_observed_test": round(float(drawn[test].mean()), 4),
        "draws_model_test": round(float(model[test].mean()), 4),
        "draws_corrected_test": round(float(fixed[test].mean()), 4),
        "odds_factor": round(float(factor), 3),
        "logloss_test": {"constant": round(logloss(base), 5), "model": round(logloss(model), 5),
                         "corrected": round(logloss(fixed), 5)},
        "bins": [],
    }
    edges = np.quantile(split[test], np.linspace(0, 1, 11))
    for lo, hi in zip(edges[:-1], edges[1:]):
        k = test & (split >= lo) & (split <= hi)
        f, n = float(drawn[k].mean()), int(k.sum())
        res["bins"].append({"split": round(float(split[k].mean()), 3), "n": n, "observed": round(f, 4),
                            "ci95": round(1.96 * (f * (1 - f) / n) ** 0.5, 4),
                            "model": round(float(model[k].mean()), 4), "corrected": round(float(fixed[k].mean()), 4)})
    share = np.bincount(league[test].astype(int)) / test.sum()
    draw(grid, share @ curves, factor, res["bins"])
    (ROOT / "results/draws.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
