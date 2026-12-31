# Kelly stakes against an LMSR maker

## The market

A market has outcomes $1, \dots, n$, one of which will happen. The maker sells shares that pay 1 if their outcome happens. With $s_i$ shares of outcome $i$ in circulation, its cost function and its prices are

$$C(s) = b \ln \sum_{i=1}^{n} e^{s_i / b}, \qquad p_i = \frac{\partial C}{\partial s_i} = \frac{e^{s_i / b}}{\sum_{j=1}^{n} e^{s_j / b}}.$$

A bet covers a set $A$ of outcomes and its price is $p = \sum_{i \in A} p_i$. Buying $x$ shares of it costs

$$C(s + x \mathbf{1}_A) - C(s) = b \ln \left( \sum_{i \notin A} p_i + \sum_{i \in A} p_i e^{x / b} \right) = b \ln \left( 1 - p + p e^{x / b} \right).$$

Inverting, an amount $m$ buys $x(m)$ shares and moves the price to $p'(m)$:

$$x(m) = b \ln \frac{e^{m / b} - 1 + p}{p}, \qquad p'(m) = 1 - (1 - p) e^{-m / b}, \qquad \frac{dx}{dm} = \frac{1}{p'(m)}.$$

## The best stake

A trader with wealth $W$ believes that the bet wins with probability $q > p$. Spending $m$ gives an expected log wealth

$$G(m) = q \ln \left( W - m + x(m) \right) + (1 - q) \ln (W - m),$$

which is concave, because $x$ is. Its maximum solves

$$q \left( 1 - p'(m) \right) (W - m) = (1 - q) p'(m) \left( W - m + x(m) \right).$$

Two limits are familiar. When $b \to \infty$ the price does not move and the solution is the textbook Kelly stake $m_K = W (q - p) / (1 - p)$. When $W \to \infty$ the solution is $p'(m) = q$: the trader buys until the price reaches his belief.

## Small edges

Let $\varepsilon = q - p$ be small, with $m$ of the same order. Then

$$x(m) = \frac{m}{p} - \frac{1 - p}{2 b p^2} m^2 + O(m^3).$$

The expected gain is $q x(m) - m$, the expected square of the gain is $m^2 (1 - p) / p$ at first order, and

$$W \left( G(m) - G(0) \right) = \frac{\varepsilon}{p} m - \frac{1 - p}{2 p} \left( \frac{1}{W} + \frac{1}{b} \right) m^2 + O(\varepsilon^3).$$

The term in $1/W$ is the aversion to risk of log utility and the term in $1/b$ is the price impact. They play the same role and add up. The maximum is at

$$m^\ast = \frac{\varepsilon}{1 - p} \cdot \frac{W b}{W + b} = \frac{m_K}{1 + W / b}.$$

So the trader should stake what textbook Kelly prescribes for a bankroll of $W b / (W + b)$, which is always below $b$.

Three consequences follow.

1. The trade moves the price by $(1 - p) m^\ast / b = \varepsilon W / (W + b)$. The market takes in a fraction $W / (W + b)$ of the trader's opinion.
2. A stake $\theta m^\ast$ gives $2 \theta - \theta^2$ times the best growth. Textbook Kelly has $\theta = 1 + W / b$, hence a relative growth of $1 - (W / b)^2$: zero when $W = b$, negative beyond.
3. Half of the textbook stake has $\theta = (1 + W / b) / 2$. It is the best stake when $W = b$.

## What one market can pay

Whatever his wealth, a trader who knows $q$ earns the most on average by moving the price to $q$. He then expects

$$q x(m) - m = b \left( q \ln \frac{q}{p} + (1 - q) \ln \frac{1 - q}{1 - p} \right) = b \mathrm{KL}(q \Vert p).$$

With $b = 100$, a price of 0.40 and a belief of 0.50, this is 2.0 credits. Wealth far above $b$ stops compounding and grows by a bounded amount per market, which is why the blue curve in the README ends up straight.

## What the bot computes

The bot solves the exact problem, with several outcomes and with the bets it already holds. Let $c$ be its wealth outside the market, $y_i$ what its current bets pay in outcome $i$, and $q_i$ its probabilities. It maximises

$$\sum_{i \in A} q_i \ln \left( c - m + y_i + x(m) \right) + \sum_{i \notin A} q_i \ln \left( c - m + y_i \right)$$

over the amounts $m$ that the limits allow, by golden section search. Half Kelly is obtained by replacing $q_i$ with $(q_i + p_i) / 2$. At a fixed price this gives exactly half of the Kelly stake.
