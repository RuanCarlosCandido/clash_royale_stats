"""Vectorized independent trials. The policy interface accepts outcomes only."""
from dataclasses import dataclass
from math import ceil, log2

import numpy as np
from scipy.special import betainc

from .bayes import Posterior

POLICIES = ("uniform", "halving", "adaptive", "early")


@dataclass(frozen=True)
class Settings:
    alpha: float = 1
    beta: float = 1
    initial: int = 3
    floor: float = .50
    eliminate: float = .90
    promote: float = .80
    cap: int | None = None

    def __post_init__(self) -> None:
        Posterior(alpha=self.alpha, beta=self.beta)
        if not 0 <= self.floor <= 1 or not all(.5 < x <= 1 for x in (self.eliminate, self.promote)):
            raise ValueError("Invalid probability thresholds")
        if self.initial < 1 or (self.cap is not None and self.cap < self.initial):
            raise ValueError("Require 1 <= initial <= cap")


class Policy:
    def __init__(self, kind: str, k: int, n: int, budget: int, cfg: Settings,
                 rng: np.random.Generator) -> None:
        if kind not in POLICIES:
            raise ValueError("Unknown policy")
        self.kind, self.cfg, self.rng = kind, cfg, rng
        self.k, self.budget = k, budget
        self.rows = np.arange(n)
        self.count = np.zeros((n, k), dtype=int)
        self.wins = np.zeros_like(self.count)
        self.live = np.ones_like(self.count, dtype=bool)
        self.running = np.ones(n, dtype=bool)
        self.stage_end = self.stage_length(k, budget)
        self.survivors = k
        if kind == "early":
            # Cache all reachable tail probabilities for small fixed budgets.
            size = min(budget, cfg.cap or budget, 512)
            w, l = np.ogrid[:size+1, :size+1]
            self.tail = betainc(cfg.alpha+w, cfg.beta+l, cfg.floor)

    def stage_length(self, k: int, left: int) -> int:
        if k == 1 or left <= k:
            return left
        return k * max(1, left // (k * ceil(log2(k))))

    def means(self) -> np.ndarray:
        return (self.wins + self.cfg.alpha) / (self.count + self.cfg.alpha + self.cfg.beta)

    def rank(self, score: np.ndarray, mask: np.ndarray) -> np.ndarray:
        """Uniform random tie breaking without perturbing distinct scores."""
        scores = np.where(mask, score, -np.inf)
        tied = scores == scores.max(axis=1, keepdims=True)
        return (self.rng.random(tied.shape) * tied).argmax(axis=1)

    def choose(self, t: int) -> np.ndarray:
        if self.kind == "halving" and t == self.stage_end:
            self.survivors = (self.survivors + 1)//2
            score = np.where(self.live, self.means(), -np.inf)
            order = np.lexsort((self.rng.random(score.shape), score), axis=1)
            self.live[:] = False
            self.live[self.rows[:, None], order[:, -self.survivors:]] = True
            self.stage_end += self.stage_length(self.survivors, self.budget-t)

        if self.kind == "adaptive" and self.k > 1 and t >= self.k*self.cfg.initial:
            if (t - self.k*self.cfg.initial) % 2:
                return self.second
            leader = self.rank(self.means(), self.live)
            draw = self.rng.beta(self.wins+self.cfg.alpha, self.count-self.wins+self.cfg.beta)
            draw[self.rows, leader] = -1
            challenger = draw.argmax(axis=1)
            flip = self.rng.random(len(leader)) < .5
            self.second = np.where(flip, leader, challenger)
            return np.where(flip, challenger, leader)

        eligible = self.live
        if self.kind == "early":
            eligible = self.live & (self.count < (self.cfg.cap or self.budget))
        return self.rank(-self.count, eligible)

    def risk(self, arm: np.ndarray) -> np.ndarray:
        w = self.wins[self.rows, arm]
        l = self.count[self.rows, arm] - w
        if max(w.max(), l.max()) >= len(self.tail):
            return betainc(self.cfg.alpha+w, self.cfg.beta+l, self.cfg.floor)
        return self.tail[w, l]

    def observe(self, arm: np.ndarray, won: np.ndarray) -> None:
        self.count[self.rows, arm] += self.running
        self.wins[self.rows, arm] += won & self.running
        if self.kind != "early":
            return
        ready = self.count[self.rows, arm] >= self.cfg.initial
        remove = self.running & ready & (self.risk(arm) >= self.cfg.eliminate)
        self.live[self.rows[remove], arm[remove]] = False
        available = self.live & (self.count < (self.cfg.cap or self.budget))
        self.running &= available.any(axis=1)
        sole = self.live.argmax(axis=1)
        enough = self.count[self.rows, sole] >= self.cfg.initial
        self.running &= ~((self.live.sum(axis=1) == 1) & enough &
                          (self.risk(sole) <= 1-self.cfg.promote))

    def recommend(self) -> np.ndarray:
        winner = self.rank(self.means(), self.live)
        if self.kind == "early":
            valid = self.live.any(axis=1) & (self.count[self.rows, winner] >= self.cfg.initial)
            valid &= self.risk(winner) <= 1-self.cfg.promote
            return np.where(valid, winner, -1)
        return winner
