"""Paired Monte Carlo comparisons with a separate policy RNG."""
from dataclasses import asdict, replace
from time import perf_counter
from zlib import crc32

import numpy as np

from .environment import World
from .policies import POLICIES, Policy, Settings

MARGINS = (.02, .03, .05)
EPS = 1e-12


def simulate(world: World, policy: Policy, margins: tuple[float, ...],
             trace: list | None = None) -> dict[str, np.ndarray]:
    cumulative = np.zeros(len(policy.rows))
    for t in range(world.budget):
        if not policy.running.any():
            before_final = policy.live
            break
        arm = policy.choose(t)
        if t == world.budget - 1:
            before_final = policy.live.copy()
        won, regret = world.play(t, arm)
        cumulative += regret * policy.running
        policy.observe(arm, won)
        if trace is not None:
            trace.append(dict(turn=t+1, arm=int(arm[0]), win=bool(won[0]),
                              live=np.flatnonzero(policy.live[0]).tolist(),
                              running=bool(policy.running[0])))
    pick = policy.recommend()
    if trace is not None:
        trace.append(dict(recommendation=None if pick[0] < 0 else int(pick[0])))
    decided = pick >= 0
    gaps = world.target.max() - world.target
    loss = gaps[pick]
    best = gaps <= EPS
    metrics = dict(
        correct=decided & best[pick],
        inconclusive=~decided,
        unsatisfactory=decided & (world.target[pick] < policy.cfg.floor-EPS),
        regret=loss[decided],
        correct_given_decision=best[pick[decided]],
        cumulative=cumulative,
        matches=policy.count.sum(axis=1),
        inferior=policy.count[:, ~best].sum(axis=1),
        eliminated_all_best=~policy.live[:, best].any(axis=1),
        premature_best=~before_final[:, best].any(axis=1),
        stopped_early=policy.count.sum(axis=1) < world.budget,
        allocation=policy.count,
    )
    for m in margins:
        strong = gaps <= m+EPS
        metrics[f"near_{m:g}"] = decided & strong[pick]
        metrics[f"eliminated_any_{m:g}"] = (~before_final[:, strong]).any(axis=1)
        metrics[f"spent_outside_{m:g}"] = policy.count[:, ~strong].sum(axis=1)
    return metrics


def estimate(values: np.ndarray) -> dict:
    n = len(values)
    return dict(n=n, mean=values.mean(axis=0).tolist() if n else None,
                se=(values.std(axis=0, ddof=1)/np.sqrt(n)).tolist() if n > 1 else None)


def variants(cfg: Settings, sensitivity: bool) -> list[tuple[str, Settings]]:
    variants = [(p, cfg) for p in POLICIES]
    if sensitivity:
        for p in ("adaptive", "early"):
            for prior in (.5, 5):
                variants.append((p, replace(cfg, alpha=prior, beta=prior)))
            for initial in (1, 6):
                variants.append((p, replace(cfg, initial=initial)))
        for field, choices in (("eliminate", (.8, .975)), ("promote", (.65, .95))):
            for value in choices:
                variants.append(("early", replace(cfg, **{field: value})))
    return variants


def compare(name: str, probabilities: list[float], budget: int, n: int, seed: int,
            methods: list[tuple[str, Settings]], margins: tuple[float, ...] = MARGINS,
            trace: list | None = None) -> list[dict]:
    if min(n, budget) < 1 or not all(0 <= m <= 1 for m in margins):
        raise ValueError("Invalid simulation parameters")
    stream = [seed, crc32(name.encode()), budget]
    world = World(name, probabilities, budget, n, np.random.default_rng(stream))
    results = []
    baseline = None
    for kind, cfg in methods:
        start = perf_counter()
        rng = np.random.default_rng(stream + [1])
        policy = Policy(kind, len(probabilities), n, budget, cfg, rng)
        raw = simulate(world, policy, margins, trace)
        if kind == "uniform":
            baseline = raw
        metrics = {k: estimate(v) for k, v in raw.items()}
        if baseline is not None and kind != "uniform":
            for key in ["correct", "matches", *[f"near_{m:g}" for m in margins]]:
                metrics["delta_" + key] = estimate(raw[key].astype(float)-baseline[key])
            if not raw["inconclusive"].any():
                metrics["delta_regret"] = estimate(raw["regret"]-baseline["regret"])
        results.append(dict(scenario=name, target=world.target.tolist(), budget=budget,
                            policy=kind, parameters=asdict(cfg), metrics=metrics,
                            seconds=perf_counter()-start))
    return results
