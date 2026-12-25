"""Run from repository root with PYTHONPATH=. and an output directory."""
import json, random, sys, time
from multiprocessing import Pool
from pathlib import Path

from clash_royale_stats import generation as g

ROOT = Path("experiments")
OUT = Path(sys.argv[1])
SEEDS = (71, 1531, 9007, 37813, 82003)
STEPS = (300, 3000, 10000, 30000)


def space_for(case, seed):
    spec = json.loads((ROOT / "minion-horde.json").read_text())
    initial = json.loads((ROOT / (case + ".json")).read_text()) if case != "new" else None
    return g.Space(dict(spec, seed=seed), g.engine.load(), initial)


def run(job):
    case, method, seed = job
    path = OUT / f"{case}-{method}-{seed}"
    space = space_for(case, seed)
    rng = random.Random(seed)
    origin = set(g.signature(space.start)) if space.start else set()
    seen, front, beam, rows = set(), [], [], []
    attempts = hits = 0
    elapsed = 0
    start = time.perf_counter()
    for budget in STEPS:
        while len(rows) < budget and attempts < 100 * budget:
            attempts += 1
            parent = space.start
            if method == "beam" and beam and rng.random() < .85:
                parent = rng.choice(beam)["deck"]
            elif parent and rng.random() < .5:
                for _ in range(rng.randrange(space.max_changes)):
                    parent = space.propose(rng, parent)
            deck = space.propose(rng, parent)
            key = g.signature(deck)
            if key in seen:
                hits += 1
                continue
            if (origin and not 1 <= len(set(key)-origin) <= space.max_changes) or not space.legal(deck):
                continue
            try:
                result = g.engine.analyze(deck, space.data)
            except ValueError as exc:
                if str(exc) != "Incompatible special slots":
                    raise
                continue
            row = g.summarize(result, set(space.reserve))
            seen.add(key)
            row["index"] = len(rows)
            rows.append((key, row["axes"]))
            g.insert(front, row)
            if method == "beam" and (len(rows) == 1 or len(rows) % 10 == 0):
                beam = g.select(front)
        elapsed += time.perf_counter() - start
        stats = dict(seconds=round(elapsed, 4), attempts=attempts, hits=hits,
                     evaluated=len(rows), front=[r["index"] for r in front],
                     picks=[r["index"] for r in g.select(front)])
        print(path.name, budget, len(rows), len(front), round(elapsed,2), flush=True)
        Path(f"{path}-{budget}.json").write_text(json.dumps(stats))
        start = time.perf_counter()
    path.with_suffix(".rows").write_text(json.dumps(rows, separators=(",", ":")))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    with Pool(10) as pool:
        pool.map(run, [(c,m,s) for s in SEEDS for c in ("new","P7","P8")
                       for m in ("random","beam")], chunksize=1)
