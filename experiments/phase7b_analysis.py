"""Aggregate the Phase 7B trajectories, one case at a time."""
import csv
import json
from collections import Counter, defaultdict
from itertools import combinations
from statistics import mean
from pathlib import Path

from phase7b_evidence import evidence
from phase7b import OUT, SEEDS, STEPS, g, space_for

METHODS = ("random", "beam")
CASES = ("new", "P7", "P8")
REPORTS = Path("reports")
AXES = ("coverage", "backup", "defense", "bait_window", "independent", "economy")
COMBO = "simultaneous_defensive_failure/air"
SPELL = "shared_spell/air"


def compact(key):
    return tuple(n for n, f in key)


def audit(space):
    cards = {n: g.engine.describe(space.data, n, "base") for n in space.catalog}
    objective = {n for n,c in cards.items() if "objective" in c["roles"]}
    spells = {n for n,c in cards.items() if c["facts"]["type"] == "spell"
              and c["pressure"] == "independent"}
    return objective, spells


def reference(runs):
    # A point dominated locally cannot be on the pooled frontier.
    groups = defaultdict(list)
    seen = set()
    for data, rows in runs:
        for i in data["front"]:
            axes = rows[i][1]
            v = frozenset(axes.items())
            if v not in seen:
                g.insert(groups[frozenset(axes)], {"axes": axes})
                seen.add(v)
    return {frozenset(r["axes"].items()) for front in groups.values() for r in front}


def summarize(case, output, candidates):
    space = space_for(case, 71)
    objective, spells = audit(space)
    jobs = {}
    for method in METHODS:
        for seed in SEEDS:
            path = OUT / f"{case}-{method}-{seed}"
            data = {b: json.loads((OUT / f"{path.name}-{b}.json").read_text()) for b in STEPS}
            rows = [(tuple(map(tuple, key)), a) for key,a in json.loads(path.with_suffix(".rows").read_text())]
            assert len(set(k for k,a in rows)) == len(rows) == data[STEPS[-1]]["evaluated"]
            if seed == 71:
                stats, front = g.search(space, method)
                d = data[300]
                assert all(stats[k] == d[k] for k in ("attempts","hits","evaluated"))
                assert [(g.signature(r["deck"]), r["axes"]) for r in front] == [rows[i] for i in d["front"]]
            jobs[method,seed] = data, rows
    ref = reference((d[STEPS[-1]],rows) for d,rows in jobs.values())
    choices = json.loads(Path("experiments/phase7b-selection.json").read_text())
    runs = {f"{case}-{m}-{s}": (d[STEPS[-1]],rows) for (m,s),(d,rows) in jobs.items()}
    examples = evidence(case, choices[case], space, runs, ref, REPORTS)
    candidates[case] = dict(reference=len(ref), masks=len({frozenset(dict(v)) for v in ref}), runs={})
    for method in METHODS:
        for b in STEPS:
            sets = defaultdict(list)
            for seed in SEEDS:
                data, rows = jobs[method,seed]
                d = data[b]
                sample = rows[:d["evaluated"]]
                front = [rows[i] for i in d["front"]]
                picks = [rows[i] for i in d["picks"]]
                candidates[case]["runs"][f"{method}-{seed}-{b}"] = picks
                sets["exact"].append({k for k,a in sample})
                sets["names"].append({compact(k) for k,a in sample})
                sets["finalists"].append({compact(k) for k,a in picks})
                sets["pareto"].append({compact(k) for k,a in front})
                points = {frozenset(a.items()) for k,a in front}
                sets["vectors"].append(points)
                freq = Counter(n for key,a in sample for n,f in key)
                n = len(sample)
                distance = 8 - sum(x*(x-1) for x in freq.values()) / (n*(n-1))
                result = dict(case=case, method=method, budget=b, seed=seed,
                              seconds=d["seconds"], attempts=d["attempts"], hits=d["hits"],
                              rejected=d["attempts"]-n-d["hits"], unique=n,
                              names=len(sets["names"][-1]), cards=len(freq), distance=distance,
                              front=len(front), vectors=len(points), reference=len(ref),
                              recovered=len(points & ref), recall=len(points & ref)/len(ref),
                              precision=len(points & ref)/len(points))
                for label, group in (("all",sample), ("pick",picks), ("front",front)):
                    for axis in AXES:
                        result[label+"_"+axis] = mean(a[axis] for k,a in group)
                    result[label+"_no_objective"] = mean(not objective.intersection(compact(k)) for k,a in group)
                    result[label+"_spells"] = mean(len(spells.intersection(compact(k))) for k,a in group)
                    result[label+"_missing"] = mean(COMBO not in a for k,a in group)
                    result[label+"_critical"] = mean(a.get(SPELL) == 0 for k,a in group)
                    result[label+"_screen"] = mean(bool(a["coverage"] == 5 and a["defense"] >= 2
                        and a["bait_window"] and objective.intersection(compact(k))
                        and a.get(SPELL,0) >= 2 and a.get(COMBO,0) >= 2) for k,a in group)
                output.append(result)
            for label, group in sets.items():
                counts = Counter(k for s in group for k in s)
                for row in output[-len(SEEDS):]:
                    row[label+"_union"] = len(counts)
                    row[label+"_repeat"] = sum(x >= 2 for x in counts.values())
                    row[label+"_common"] = sum(x == len(SEEDS) for x in counts.values())
                    row[label+"_jaccard"] = mean(len(a & c)/len(a | c) for a,c in combinations(group,2))


    return examples


def aggregate(case):
    rows, picks = [], {}
    examples = summarize(case, rows, picks)
    return rows, picks, examples


def export(results):
    examples = {}
    output, candidates = [], {}
    for case, (rows, picks, details) in zip(CASES, results):
        output.extend(rows)
        candidates.update(picks)
        examples[case] = details
    (REPORTS / "phase7b-evidence.json").write_text(json.dumps(examples, indent=2)+"\n")
    with (REPORTS / "phase7b.csv").open("w") as file:
        writer = csv.DictWriter(file, fieldnames=output[0])
        writer.writeheader()
        writer.writerows({k: round(v,7) if isinstance(v,float) else v for k,v in row.items()} for row in output)
    (REPORTS / "phase7b-picks.json").write_text(json.dumps(candidates, separators=(",",":"))+"\n")


if __name__ == "__main__":
    from multiprocessing import Pool
    with Pool(3) as pool:
        export(pool.map(aggregate, CASES))
