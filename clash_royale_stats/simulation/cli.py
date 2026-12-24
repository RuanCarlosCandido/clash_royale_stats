"""Offline entry point. Keep scientific imports optional for the original CLI."""
import argparse
import json
import platform
from dataclasses import asdict
from pathlib import Path

import numpy as np
import scipy

from .bayes import Posterior
from .environment import BASE, CALIBRATION, SCENARIOS, STRESS
from .evaluation import MARGINS, compare, variants
from .policies import POLICIES, Settings


def arguments(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="clash_royale_stats simulation")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("scenarios")
    for action in ("run", "compare", "report"):
        cmd = commands.add_parser(action)
        if action != "run":
            cmd.add_argument("--output", type=Path, default=Path("exports/lab"))
        if action == "report":
            continue
        scenario = cmd.add_mutually_exclusive_group()
        scenario.add_argument("--scenario", choices=SCENARIOS, nargs="+")
        scenario.add_argument("--probabilities", nargs="+", type=float)
        if action == "compare":
            scenario.add_argument("--suite", choices=("main", "stress", "sensitivity", "all"), default="main")
            cmd.add_argument("--replications", type=int, default=10000)
        else:
            cmd.add_argument("--policy", choices=POLICIES, default="adaptive")
        cmd.add_argument("--budget", nargs="+", type=int, default=[60])
        cmd.add_argument("--seed", type=int, default=42)
        cmd.add_argument("--margins", type=float, nargs="+", default=MARGINS)
        for field, value in asdict(Settings()).items():
            cmd.add_argument("--"+field, type=int if field in ("initial", "cap") else float, default=value)
    return parser.parse_args(argv)


def experiment(a: argparse.Namespace) -> dict:
    cfg = Settings(**{k: vars(a)[k] for k in asdict(Settings())})
    single = a.action == "run"
    suite = getattr(a, "suite", "main")
    if a.probabilities:
        scenarios = {"custom": a.probabilities}
    elif a.scenario or single:
        scenarios = {k: SCENARIOS[k] for k in a.scenario or ["S2"]}
    else:
        scenarios = {"main": BASE, "stress": STRESS, "sensitivity": CALIBRATION,
                     "all": CALIBRATION | BASE | STRESS}[suite]
    n = 1 if single else a.replications
    if single and (len(scenarios) != 1 or len(a.budget) != 1):
        raise ValueError("run accepts one scenario and one budget")
    data = dict(seed=a.seed, replications=n, scenarios=scenarios, margins=a.margins,
                parameters=asdict(cfg), python=platform.python_version(),
                numpy=np.__version__, scipy=scipy.__version__, results=[])
    trace = [] if single else None
    for name, p in scenarios.items():
        methods = [(a.policy, cfg)] if single else variants(cfg, name in CALIBRATION)
        for budget in a.budget:
            rows = compare(name, p, budget, n, a.seed, methods, tuple(a.margins), trace)
            for row in rows:
                row["group"] = ("stress" if name in STRESS else
                                "calibration" if name in CALIBRATION else "evaluation")
            data["results"].extend(rows)
    if single:
        data["trace"] = trace
        counts = [Posterior(sum(t["win"] for t in trace[:-1] if t["arm"] == i),
                            sum(not t["win"] for t in trace[:-1] if t["arm"] == i),
                            cfg.alpha, cfg.beta) for i in range(len(p))]
        data["posterior"] = [dict(observed=x.observed, mean=x.mean, variance=x.variance,
                                  ci90=x.interval(.9), ci95=x.interval(), above=x.above(cfg.floor),
                                  below=x.below(cfg.floor), best=x.best(*counts[:i], *counts[i+1:]))
                             for i, x in enumerate(counts)]
    return data


def main(argv: list[str]) -> None:
    a = arguments(argv)
    if a.action == "scenarios":
        print(json.dumps(SCENARIOS, indent=2))
        return
    if a.action == "run":
        print(json.dumps(experiment(a), indent=2, allow_nan=False))
        return
    path = a.output / "simulation.json"
    if a.action == "report":
        data = json.loads(path.read_text())
    else:
        data = experiment(a)
        a.output.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=1))
    from .report import markdown
    path.with_suffix(".md").write_text(markdown(data))
    print(f"{len(data['results'])} comparisons: {path} and {path.with_suffix('.md')}")
