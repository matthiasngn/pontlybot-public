# pontlybot (public version)

[![tests](https://github.com/matthiasngn/pontlybot-public/actions/workflows/tests.yml/badge.svg)](https://github.com/matthiasngn/pontlybot-public/actions/workflows/tests.yml)

pontlybot trades on prediction markets run by an automated market maker, Hanson's logarithmic market scoring rule (LMSR). It estimates a fair probability for each outcome, sizes its orders with the Kelly criterion while counting how far they move the price, and limits what one market can cost.

The bot has traded since 10 December 2026 on a play-money exchange run by students of my school. By the end of the month its account had gone from 136 to 330 credits ([live record](#live-record)). This repository holds its pricing, sizing and risk code, rewritten as a small package, with two experiments that test them. The connector to the exchange and my opinions on its markets are left out, because the exchange is open to students only.

![Growth rate of textbook Kelly against W/b, and median wealth of simulated traders](docs/img/sizing.png)

*(a) A bet priced 0.40 and worth 0.50. (b) Median of 4,000 simulated traders who have a 10-point edge on every bet, with* $b = 100$.

## Results

- Against a maker of liquidity $b$, a trader with wealth $W$ and a small edge should stake the textbook Kelly amount divided by $1 + W/b$. On its first day the bot had 136 credits and $b = 100$, so textbook Kelly would have staked more than twice too much.
- For small edges, the growth rate of textbook Kelly is $1 - (W/b)^2$ times the best one, so it falls to zero when the wealth reaches $b$. In simulation, a trader who starts with 50 credits and knows the true probability of every bet has 107 after 300 bets. With the impact in the formula he has 622.
- Half Kelly protects against wrong beliefs. When they are off by about 7 points, the unluckiest 5% of full Kelly traders finish below 14 credits, and those of half Kelly below 119.
- On 12,459 football matches played since 2019, the draw model gives 22.9% of draws and 25.3% were seen. One factor fitted on earlier seasons brings it to 24.7%.

| Stake | Median, exact beliefs | 5% finish below | Median, noisy beliefs | 5% finish below |
|---|---|---|---|---|
| textbook Kelly | 107 | 8 | 39 | 1 |
| half of textbook Kelly | 338 | 94 | 214 | 37 |
| Kelly with impact | 622 | 163 | 456 | 14 |
| half Kelly with impact, used by the bot | 402 | 176 | 371 | 119 |

## How it decides

### Fair value

In a football match the bot reads how the wins split between the two teams in the market, assumes a number of goals, and deduces the draw. If goals are independent Poisson variables with means $\lambda_1$ and $\lambda_2$, then

$$P(\text{draw}) = e^{-(\lambda_1 + \lambda_2)} I_0\left(2 \sqrt{\lambda_1 \lambda_2}\right).$$

In rugby the points difference is taken as normal. When I have an opinion $a$ on a market priced $p$, the bot mixes the two with a weight $w$:

$$q_i = \frac{a_i^{w} p_i^{1 - w}}{\sum_{j=1}^{n} a_j^{w} p_j^{1 - w}}.$$

This is the law that minimises $w \mathrm{KL}(q \Vert a) + (1 - w) \mathrm{KL}(q \Vert p)$.

### Stake

Spending $m$ on a bet moves its price from $p$ to $1 - (1 - p) e^{-m/b}$. The bot maximises its expected log wealth over $m$ with this impact included, across every outcome of the market, so that the bets it already holds count as hedges. For a small edge $q - p$ the solution is

$$m^\ast \approx \frac{W}{1 + W/b} \cdot \frac{q - p}{1 - p}.$$

The proof takes one page: [`docs/kelly_with_impact.md`](docs/kelly_with_impact.md).

### Limits

An order needs an edge of 8 points once the price has moved. It costs at most 20% of the wealth, and one market can lose at most 35% of it. Stakes are halved when the wealth falls under 88% of what it was on the first day, and buying stops under 77%.

```text
$ python -m examples.match
prices    home 0.41   draw 0.31   away 0.28
fair      home 0.48   draw 0.19   away 0.33
buy no on draw: 12.0 credits at 0.71, worth 0.81
after     home 0.43   draw 0.28   away 0.29
```

## Testing the draw model

<img src="docs/img/draws.png" width="520" alt="Share of matches drawn against the split of the wins: model, corrected model and observed frequencies">

The five big European leagues, with nothing fitted after 2019. The shape is right, from 16% of draws in one-sided matches to 30% in balanced ones. The level is too low, a known weakness of independent Poisson goals (Dixon and Coles, 1997), and multiplying the odds of a draw by 1.11 corrects most of it. This is close enough for the exchange, where I have seen a football draw quoted at 2% and a rugby draw at 41%.

## Live record

Between 10 and 31 December 2026 the account went from 136 to 330 credits and the bot sent 107 orders. Each order is scored against the outcome if the market has been resolved, and against the price six hours later otherwise. A sale gains when the bet is worth less afterwards.

| Orders | Number | Credits traded | Gain |
|---|---|---|---|
| on my own opinions | 58 | 620 | +179 |
| from the rugby model | 3 | 58 | +1 |
| sales that fund another bet | 31 | 345 | −50 |
| other rules | 15 | 135 | +4 |

The gain comes from my own opinions, which the bot sized and timed. It says little about the match models: the rugby one sent three orders and the football one none. The bets sold to fund others were worth 50 credits more later, a cost to set against what the others earned. These sales and the other rules belong to the live bot and are not in this repository.

The table does not add up to the 194 credits gained. It leaves out the bets already held on 10 December, a few orders placed by hand, and what happened after six hours in the markets still open.

## What this does not show

- The simulations take the edge as given. Seventeen markets had been resolved by 31 December, too few to tell whether my probabilities beat those of the other traders.
- The formulas hold for an LMSR maker. On an order book, the impact depends on the depth of the book.
- The data on past matches has no odds, so the split comes from Elo ratings. Home teams won 61% of the decisive matches before 2019 and 58% since, which is why the observed draws peak to the right of the model.
- The rugby model has not been tested on real matches.

## Run it

Python 3.10 or later.

```bash
git clone https://github.com/matthiasngn/pontlybot-public.git
cd pontlybot-public
pip install -r requirements.txt

python -m pytest                 # closed forms, first-order conditions, limits on random markets
python -m experiments.sizing     # figure and table on stakes
python -m experiments.draws      # downloads 80 seasons of results, then the draw model
```

The simulations use a fixed seed, and the match results are read at a fixed version of the dataset, so a rerun gives the same numbers. They are saved in `results/`. `make` runs the tests and both experiments in one go.

```text
trader/
  lmsr.py       prices and costs of the maker
  fair.py       match models, opinions mixed with the price
  sizing.py     Kelly stake with price impact
  bot.py        limits, choice of the next order
  paper.py      a market in memory, to run the bot offline
experiments/    sizing.py and draws.py write results/ and docs/img/
examples/       one market from start to finish
docs/           proof of the stake formula, figures
tests/
```

## References

- J. L. Kelly (1956), *A new interpretation of information rate*, Bell System Technical Journal 35(4), 917–926.
- R. Hanson (2007), *Logarithmic market scoring rules for modular combinatorial information aggregation*, Journal of Prediction Markets 1(1), 3–15.
- M. J. Dixon and S. G. Coles (1997), *Modelling association football scores and inefficiencies in the football betting market*, Journal of the Royal Statistical Society C 46(2), 265–280.
- A. Beygelzimer, J. Langford and D. M. Pennock (2012), *Learning performance of prediction markets with Kelly bettors*, AAMAS.

Match results: [football-datasets](https://github.com/datasets/football-datasets), public domain (ODC-PDDL). Code: [MIT](LICENSE).
