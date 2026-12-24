# Experiment design and metric dictionary

## Statistical model

For each arm independently, start with Beta(a,b), default (1,1). No player
history enters the prior. Given a fixed win probability, observations are
independent Bernoulli trials. Draws are outside this model. The likelihood
is proportional to p^W (1-p)^L. The posterior has shapes A=a+W and B=b+L,
mean A/(A+B), variance AB/((A+B)^2 (A+B+1)). Observed rate W/(W+L) is
undefined before the first outcome. Equal-tailed 90% and 95% credible
intervals use inverse Beta CDFs. Tail probabilities use the CDF and its
complement. Posterior.best(*rivals) integrates the product of the rival CDFs
at the focal distribution's quantile over a uniform quantile from 0 to 1.
One rival gives the pairwise probability. Numerical quadrature avoids extra
Monte Carlo error but has finite precision, especially for extreme tails.

A credible interval describes posterior mass given the observations, prior
and model. Frequentist coverage concerns repeated experiments under a fixed
truth. Monitoring a posterior repeatedly does not guarantee a frequentist
false-positive rate. See Gelman et al., Bayesian Data Analysis, chapters 1–2.

## Policies and design

policies.py only receives dimensions, budget, settings, an independent RNG
and observed wins. Each row is one trial. Ties are randomized uniformly.
Final selection maximizes posterior mean among survivors, including unobserved
arms at their prior if the budget is too small. Only early can abstain.

* Uniform samples a random least-observed arm, keeping counts within one.
* Halving adapts [Karnin, Koren and Somekh (2013)](https://proceedings.mlr.press/v28/karnin13.html).
  With k survivors and R matches left, spend floor(R/(k ceil(log2 k)))
  complete balanced rounds, at least one if possible. Keep ceil(k/2)
  by cumulative posterior mean when budget remains. Recompute from remaining
  funds. If R <= k or k=1, spend the remainder without a cut.
* Adaptive is a local leader/challenger heuristic inspired by
  [Russo's top-two methods](https://arxiv.org/abs/1602.08448).
  After initial balanced rounds, pair the posterior-mean leader with the
  highest independent Beta draw among its rivals. Play both in random order
  before updating the pair, truncating the last pair if needed. This protects
  comparison effort even when the leader dominates. It differs from top-two
  Thompson sampling with repeated resampling. No academic guarantees transfer.
* Early is a local sequential screen. Balance among active arms below cap.
  After each observation with at least initial games, drop that arm if
  P(p < floor) >= eliminate. Stop when no eligible arm remains or the only
  survivor has at least initial observations and P(p > floor) >= promote.
  At any exit including budget exhaustion, recommend only if the surviving
  leader passes that promotion test. Capped arms remain eligible for the final
  choice. Promotion tests absolute acceptability, not superiority. The cache
  in Policy.risk uses the same Beta CDF as Posterior.below.

The fixed reference settings are exploratory. C1 (mixed quality) and C2
(all below floor) vary one parameter at a time for adaptive and early.
Initial rounds vary from 1 to 3 to 6, symmetric prior shapes from 0.5 to 1
to 5. Early also varies elimination from .8 to .9 to .975 and promotion
from .65 to .8 to .95. No threshold optimization uses S1–S8. Budget and
candidate count can exhaust the initial phase. Test cases S8 use evenly
spaced probabilities including .40 and .60. Changing k here also changes gaps.

## Synthetic outcomes

environment.py draws one independent uniform per trial and time. A win occurs
if it is below the chosen probability. All policies in a cell use the same
uniform at the same time, even for different actions. This coupling preserves
the marginal trial law and enables paired comparisons. Trials use NumPy
default_rng with seed sequence [seed, CRC32(scenario name), budget]. Policy
streams append 1 and restart for each method. Replay requires the same batch
size and package versions. Time measurements naturally vary. Each run trace
can be inspected separately. Bulk runs store aggregate decisions and seeds
instead of millions of paths.

Stress tests start at S2's nominal vector. Let s be evenly spaced from -1
to 1 across arms and u=(turn-0.5)/budget with turns starting at 1. Add

* drift — 0.18 (2u-1) s, reversing relative advantages over time.
* learning — 0.10 u (1-s), faster improvement for initially weaker arms.
* matchups — +0.18 s with probability 0.5+0.4u, otherwise -0.18 s.
* sessions — a shared random ±0.10 per block of ten turns, independent by trial.

Selection is evaluated against the expected full-horizon average vector
(target), including unplayed turns, even when a policy stops. Cumulative regret
uses the instantaneous environment optimum, including realized matchup type.
It is an oracle comparison and can overstate attainable gains. Stress tests
are illustrative and use no measured real-world effects.

## Output

Each metric has mean, sample size n and Monte Carlo standard error (sample
standard deviation divided by sqrt(n)). The allocation vector follows input
order. An approximate pointwise 95% Monte Carlo interval uses ±1.96 SE.
Zero estimated SE for an unobserved event does not prove impossibility.
No multiple-comparison correction is applied. The experiment is exploratory.

* correct counts any true maximizer. near_m counts a recommendation within
  m absolute probability of the best. Comparisons tolerate 1e-12 rounding.
  Both count abstention as no success. inconclusive measures abstention.
  unsatisfactory counts recommendations strictly below floor over all trials.
* regret is the mean best-minus-selected probability among decisions only.
  correct_given_decision uses the same denominator. Empty samples give null.
  cumulative sums oracle gaps on played turns in expected wins.
* matches includes stopped trials. stopped_early records any unspent budget.
  inferior counts pulls of strictly suboptimal arms and spent_outside_m
  counts pulls outside the practical margin. allocation is mean pulls per arm.
* eliminated_all_best counts loss of every true maximizer through the end.
  premature_best measures this before the final budgeted outcome.
  eliminated_any_m counts any arm within m dropped before that outcome.
  Final selection by itself is not elimination. Removing one of many tied
  optimal arms can raise the latter metric without harming decision quality.
* delta_ metrics are paired differences from uniform. Regret differences
  are included only for full decision coverage. seconds measures policy
  execution and aggregation excluding shared environment setup and file I/O.
