"""Synthetic potential outcomes. Only the evaluator sees this module."""
import numpy as np

BASE = {
    "S1": [.30, .40, .50, .60, .70],
    "S2": [.40, .45, .50, .55, .60],
    "S3": [.48, .49, .50, .51, .52],
    "S4": [.45, .45, .45, .45, .65],
    "S5": [.50] * 5,
    "S6": [.30, .35, .40, .42, .45],
    "S7": [.40, .45, .50, .60, .61],
    **{f"S8-{k}": np.linspace(.4, .6, k).tolist() for k in (10, 20)},
}
CALIBRATION = {"C1": [.36, .43, .47, .53, .63], "C2": [.31, .37, .39, .44, .48]}
STRESS = {name: BASE["S2"] for name in ("drift", "learning", "matchups", "sessions")}
SCENARIOS = BASE | CALIBRATION | STRESS


class World:
    def __init__(self, name: str, probabilities: list[float], budget: int,
                 n: int, rng: np.random.Generator) -> None:
        self.p = np.array(probabilities, dtype=float)
        if not self.p.size or not ((self.p >= 0) & (self.p <= 1)).all():
            raise ValueError("Supply probabilities in [0,1]")
        self.name, self.budget = name, budget
        self.noise = rng.random((budget, n))
        # Evaluate against the expected full-horizon mix, even after stopping.
        self.target = self.p.copy()
        self.slope = np.linspace(-1, 1, len(self.p))
        if name == "learning":
            self.target += .05 * (1 - self.slope)
        if name == "matchups":
            mix = .5 + .4 * (np.arange(budget) + .5) / budget
            self.types = rng.random((budget, n)) < mix[:, None]
            self.target += .4 * .18 * self.slope
        if name == "sessions":
            self.shock = rng.choice([-.1, .1], ((budget+9)//10, n))

    def play(self, t: int, arm: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        progress = (t + .5) / self.budget
        p = self.p
        if self.name == "drift":
            p = p + .18 * (2*progress-1) * self.slope
        elif self.name == "learning":
            p = p + .1 * progress * (1-self.slope)
        elif self.name == "matchups":
            p = p + np.where(self.types[t, :, None], .18, -.18) * self.slope
        elif self.name == "sessions":
            p = p + self.shock[t//10, :, None]
        chosen = p[arm] if p.ndim == 1 else p[np.arange(len(arm)), arm]
        return self.noise[t] < chosen, p.max(axis=-1) - chosen
