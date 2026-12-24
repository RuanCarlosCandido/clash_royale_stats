"""Independent Beta priors, updated with Bernoulli observations."""
from dataclasses import dataclass
from math import isfinite, prod

from scipy.integrate import quad
from scipy.special import betainc, betaincc, betaincinv


@dataclass(frozen=True)
class Posterior:
    wins: int = 0
    losses: int = 0
    alpha: float = 1
    beta: float = 1

    def __post_init__(self) -> None:
        if not all(isfinite(x) and x > 0 for x in (self.alpha, self.beta)):
            raise ValueError("Prior parameters must be finite and positive")
        if not all(isinstance(x, int) and x >= 0 for x in (self.wins, self.losses)):
            raise ValueError("Counts must be nonnegative integers")

    @property
    def shape(self) -> tuple[float, float]:
        return self.alpha + self.wins, self.beta + self.losses

    @property
    def observed(self) -> float | None:
        total = self.wins + self.losses
        return self.wins / total if total else None

    @property
    def mean(self) -> float:
        a, b = self.shape
        return a / (a + b)

    @property
    def variance(self) -> float:
        return self.mean * (1 - self.mean) / (sum(self.shape) + 1)

    def interval(self, mass: float = .95) -> tuple[float, float]:
        if not 0 < mass < 1:
            raise ValueError("Invalid mass")
        tail = (1 - mass) / 2
        return tuple(float(betaincinv(*self.shape, q)) for q in (tail, 1-tail))

    def below(self, limit: float) -> float:
        if not 0 <= limit <= 1:
            raise ValueError("Invalid probability")
        return float(betainc(*self.shape, limit))

    def above(self, limit: float) -> float:
        if not 0 <= limit <= 1:
            raise ValueError("Invalid probability")
        return float(betaincc(*self.shape, limit))

    def best(self, *rivals: "Posterior") -> float:
        """Pass one rival for P(X > Y). Integrate in quantile space."""
        def integrand(q: float) -> float:
            x = betaincinv(*self.shape, q)
            return prod(r.below(x) for r in rivals)
        return quad(integrand, 0, 1, epsabs=1e-10)[0]
