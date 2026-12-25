"""Phase 7A. Offline, bounded search over frozen structural evidence."""
import argparse
import json
import random
import time
from collections import Counter, defaultdict
from pathlib import Path

from . import structural as engine
from .structural.cli import read

SPECIAL = ("evolution", "hero", "champion")
LEVELS = ("Critical", "High", "Moderate", "Low")


def signature(deck):
    return tuple(sorted((n, deck["forms"].get(n, "base")) for n in deck["cards"]))


def dominates(a, b):
    # Distinct evidence masks are incomparable.
    if a.keys() != b.keys():
        return False
    return all(a[k] >= b[k] for k in a) and any(a[k] > b[k] for k in a)


def insert(front, row):
    if any(dominates(other["axes"], row["axes"]) for other in front):
        return
    front[:] = [other for other in front if not dominates(row["axes"], other["axes"])]
    front.append(row)


def summarize(a, reserve):
    v = a["vector"]
    goals = v["essential"]
    routes = a["capabilities"]
    counts = {g: v["redundancy"].get(g, 0) for g in goals}
    axes = dict(coverage=sum(bool(x) for x in counts.values()),
                backup=sum(x >= 2 for x in counts.values()))
    defense = [counts[g] for g in ("air", "ground", "heavy_defense") if g in counts]
    if defense:
        axes["defense"] = min(defense)
    for g in goals:
        if g not in ("air", "ground", "heavy_defense"):
            axes[g] = engine.disjoint([p for p in routes.get(g, [])
                                       if not reserve.intersection(p["cards"])])
    if v["total"] is not None:
        axes["economy"] = -len(a["economy"]["expensive"])
    risks = {}
    for f in a["scenarios"]:
        if not f["priority"]:
            continue
        key = f["threat"] + "/" + f["objective"]
        old = risks.get(key)
        if old and (old["residual"] not in LEVELS or (f["residual"] in LEVELS
                and LEVELS.index(old["residual"]) <= LEVELS.index(f["residual"]))):
            continue
        risks[key] = {k: f[k] for k in ("affected", "disjoint", "residual", "accepted",
                                         "shared_exposure", "preconditions")}
        axes.pop(key, None)
        if not f["accepted"] and f["residual"] in LEVELS:
            axes[key] = LEVELS.index(f["residual"])
    pairs = {}
    for p in a["synergies"]:
        if not reserve.intersection(p["cards"]) or p["mechanism"] != "bait":
            pairs.setdefault(p["mechanism"], p)
    return dict(deck=a["deck"], axes=axes, counts=counts, risks=risks,
                average=None if v["total"] is None else v["total"]/8,
                dependencies={g: a["single_points"][g] for g in goals if g in a["single_points"]},
                providers={g: v["providers"].get(g, []) for g in goals},
                synergies=pairs, activation=v["activation"], slots=a["slots"][0],
                unresolved=a["strategy"]["unresolved"], targets=a["unresolved_targets"],
                unmatched=sorted(set(a["no_matching_cut"]) & set(a["deck"].get("priority_threats", []))),
                unmapped=a["unmapped_acceptances"], exposure=v["exposure"])


class Space:
    def __init__(self, spec, data, initial=None):
        self.data = data
        self.spec = spec
        self.context = spec.copy()
        for k, default in dict(seed=0, budget=200, max_changes=2, slot_limits={},
                               min_average=0, max_average=100, reserve=[]).items():
            setattr(self, k, self.context.pop(k, default))
        if (any(type(n) is not int for n in (self.seed, self.budget, self.max_changes))
                or self.budget < 1 or not 1 <= self.max_changes <= 8
                or not 0 <= self.min_average <= self.max_average < float("inf")
                or self.slot_limits.keys() - set(SPECIAL)
                or any(type(n) is not int or n < 0 for n in self.slot_limits.values())
                or {"cards", "forms"} & self.context.keys()):
            raise ValueError("Invalid search parameters")
        if "objectives" not in spec and spec.get("strategy") not in engine.PLANS:
            raise ValueError("Specify objectives or a recognized strategy for comparable decks")
        self.catalog = {c["name"]: c for c in engine.kb.inventory(data) if c["slot"] == "main"}
        self.fixed = {r["card"]: r["form"] for r in spec.get("required_forms", [])}
        self.must = set(spec.get("required_cards", [])) | self.fixed.keys()
        banned = set(spec.get("excluded_cards", []))
        if (len(self.must) > 8 or self.must & banned or (self.must | banned) - self.catalog.keys()
                or not isinstance(self.reserve, list) or set(self.reserve) - self.must
                or any(f not in self.catalog[n]["forms"] for n, f in self.fixed.items())):
            raise ValueError("Invalid required/excluded cards or forms")
        self.pool = sorted(self.catalog.keys() - self.must - banned)
        self.cost = {n: engine.describe(data, n, "base")["cost"] for n in self.catalog}
        self.start = None
        if initial is not None:
            engine.check(initial, data)
            if any(initial[k] != spec[k] for k in ("mode", "tower", "release")):
                raise ValueError("Incompatible starting deck")
            self.start = dict(self.context, cards=sorted(initial["cards"]), forms=initial.get("forms", {}))
            if not self.legal(self.start):
                raise ValueError("Starting deck violates limits")
            engine.check(self.start, data)
        elif len(self.pool) + len(self.must) < 8:
            raise ValueError("Too few cards")

    def kind(self, n, f):
        if n == "Archer Queen" and f == "evolution":
            return "queen"
        return "champion" if self.catalog[n]["champion"] and f == "base" else f

    def within_slots(self, kinds):
        e, h, c, q = (kinds.count(k) for k in (*SPECIAL, "queen"))
        return (e+q <= 2 and h+c <= 2 and e+h+c+2*q <= 3
                and all(x <= self.slot_limits.get(k, 3) for k, x in zip(SPECIAL, (e+q,h,c))))

    def legal(self, deck):
        if not self.within_slots([self.kind(n, f) for n, f in signature(deck)]):
            return False
        costs = [self.cost[n] for n in deck["cards"]]
        if None in costs:
            return not {"min_average", "max_average"}.intersection(self.spec)
        return self.min_average*8 <= sum(costs) <= self.max_average*8

    def size(self):
        # Count unordered decks with forms, without counting slot permutations.
        states = Counter({(0, 0, (), 0): 1})
        origin = dict(signature(self.start)) if self.start else {}
        for n in sorted(self.must) + self.pool:
            nxt = Counter() if n in self.must else states.copy()
            for (i, total, kinds, changes), count in states.items():
                if i == 8:
                    continue
                for f in ([self.fixed[n]] if n in self.fixed else self.catalog[n]["forms"]):
                    diff = changes + int(bool(origin) and origin.get(n) != f)
                    if diff > (self.max_changes if origin else 8):
                        continue
                    kind = self.kind(n, f)
                    slots = kinds if kind == "base" else tuple(sorted((*kinds, kind)))
                    if not self.within_slots(slots):
                        continue
                    cost = self.cost[n]
                    if cost is None and {"min_average","max_average"}.intersection(self.spec):
                        continue
                    value = None if cost is None or total is None else total + cost
                    nxt[i+1, value, slots, diff] += count
            states = nxt
        return sum(v for (i,t,_,d),v in states.items() if i == 8 and (not origin or d)
                   and (t is None or self.min_average*8 <= t <= self.max_average*8))

    def propose(self, rng, parent):
        if parent:
            cards = dict(signature(parent))
            mutable = sorted(cards.keys() - self.fixed.keys())
            if mutable:
                old = rng.choice(mutable)
                choices = sorted(set(self.pool) - cards.keys())
                if old not in self.must and choices and rng.random() < .9:
                    del cards[old]
                    old = rng.choice(choices)
                cards[old] = rng.choice(self.catalog[old]["forms"])
        else:
            cards = {n: self.fixed.get(n, rng.choice(self.catalog[n]["forms"]))
                     for n in sorted(self.must) + rng.sample(self.pool, 8-len(self.must))}
        return dict(self.context, cards=sorted(cards),
                    forms={n:f for n,f in sorted(cards.items()) if f != "base"})


def priorities(row):
    a = row["axes"]
    return (a["coverage"], min(a.get("bait_window", 0), 1),
            min(a.get("independent", 0), 2), a["backup"])


def select(rows, limit=4):
    chosen = []
    seen = set()
    for axis in ("defense", "bait_window", "independent", "economy", "backup"):
        options = [r for r in rows if axis in r["axes"] and tuple(r["deck"]["cards"]) not in seen]
        if not options or len(chosen) == limit:
            continue
        def order(r):
            distance = min((len(set(r["deck"]["cards"]) - set(c)) for c in seen), default=8)
            return (*priorities(r), min(distance, 2), r["axes"][axis], distance)
        best = max(options, key=order)
        chosen.append(dict(best, focus=axis))
        seen.add(tuple(best["deck"]["cards"]))
    return chosen


def search(space, method):
    rng = random.Random(space.seed)
    start = time.perf_counter()
    cache = {}
    front = []
    stats = dict(attempts=0, hits=0, rejected=0)
    origin = set(signature(space.start)) if space.start else set()
    beam = []
    while len(cache) < space.budget and stats["attempts"] < 100*space.budget:
        stats["attempts"] += 1
        parent = space.start
        if method == "beam" and beam and rng.random() < .85:
            parent = rng.choice(beam)["deck"]
        elif parent and rng.random() < .5:
            for _ in range(rng.randrange(space.max_changes)):
                parent = space.propose(rng, parent)
        deck = space.propose(rng, parent)
        key = signature(deck)
        if key in cache:
            stats["hits"] += 1
            continue
        if (origin and not 1 <= len(set(key)-origin) <= space.max_changes) or not space.legal(deck):
            stats["rejected"] += 1
            continue
        try:
            result = engine.analyze(deck, space.data)
        except ValueError as exc:
            if str(exc) != "Incompatible special slots":
                raise
            stats["rejected"] += 1
            continue
        row = summarize(result, set(space.reserve))
        cache[key] = row
        insert(front, row)
        if method == "beam" and (len(cache) == 1 or len(cache) % 10 == 0):
            beam = select(front)
    if not front:
        raise ValueError("No legal candidate sampled within attempt limit")
    stats.update(evaluated=len(cache), front=len(front),
                 compositions=len({tuple(r["deck"]["cards"]) for r in cache.values()}),
                 cards=len({n for key in cache for n,_ in key}),
                 seconds=round(time.perf_counter()-start, 4))
    for k in ("coverage", "backup", "defense", "independent", "bait_window", "economy"):
        values = [r["axes"][k] for r in cache.values() if k in r["axes"]]
        if values:
            stats[k] = round(sum(values)/len(values), 3)
    return stats, front


def run(space, methods):
    size = space.size()
    if not size:
        raise ValueError("Empty constrained search space")
    out = dict(engine=engine.VERSION, digest=engine.digest(), spec=space.spec,
               space=size, stats={})
    if space.start:
        out["initial"] = summarize(engine.analyze(space.start, space.data), set(space.reserve))
    union = []
    seen = set()
    for method in methods:
        out["stats"][method], front = search(space, method)
        for r in front:
            key = signature(r["deck"])
            if key not in seen:
                insert(union, dict(r, method=method))
                seen.add(key)
    out["front"] = len(union)
    out["candidates"] = select(union)
    return out


def markdown(out):
    lines = ["# Phase 7A — hipóteses estruturais", "",
             f"Motor {out['engine']} · {out['spec']['release']} · seed {out['spec']['seed']}",
             f"Espaço legal estimado em {out['space']} composições. Fronteira amostrada com {out['front']}.",
             "Sem previsão competitiva. Rotas dependem de mão, elixir, posição e tempo.",
             "Unknown e cortes ausentes permanecem inconclusivos.", ""]
    for method, stats in out["stats"].items():
        lines.append(f"- {method} — " + ", ".join(f"{k} = {v}" for k,v in stats.items()))
    for i, r in enumerate(out["candidates"], 1):
        deck = r["deck"]
        lines.extend(["", f"## {i}. Ênfase em {r['focus']} ({r['method']})", "",
                      ", ".join(n + " (" + deck["forms"].get(n, "base") + ")" for n in deck["cards"]),
                      "", f"Torre {deck['tower']} · custo médio {r['average'] if r['average'] is not None else 'desconhecido'}",
                      "", "Rotas disjuntas por objetivo — " + str(r["counts"]),
                      "Eixos de seleção na fronteira — " + str(r["axes"]),
                      "Dependências únicas — " + str(r["dependencies"]),
                      "Condições de ativação — " + str({k:v for k,v in r["activation"].items() if v}),
                      "Objetivos sem rota, alvos incertos, cortes ausentes e aceitações sem mapeamento — "
                      + str([r[k] for k in ("unresolved","targets","unmatched","unmapped")]), ""])
        if "initial" in out:
            before = out["initial"]
            a, b = set(signature(before["deck"])), set(signature(deck))
            lines.extend([f"Saem {sorted(a-b)}. Entram {sorted(b-a)}.",
                          f"Rotas iniciais — {before['counts']}", ""])
        for p in r["synergies"].values():
            lines.append(f"- {p['mechanism']} — {' + '.join(p['cards'])} sob {', '.join(p['requires'])}")
        lines.extend(["", "| Cenário | Perdas | Rotas restantes | Residual |",
                      "|---|---|---|---|"])
        for key, f in r["risks"].items():
            lines.append(f"| {key} | {', '.join(f['affected'])} | {f['disjoint']} | {f['residual']} |")
    return "\n".join(lines)+"\n"


def main(argv):
    parser = argparse.ArgumentParser(prog="generation")
    parser.add_argument("action", choices=["generate", "refine", "compare-search", "report"])
    parser.add_argument("--spec", default="experiments/minion-horde.json")
    parser.add_argument("--deck")
    parser.add_argument("--method", choices=["beam","random"])
    parser.add_argument("--json", type=Path)
    parser.add_argument("--markdown", type=Path)
    args = parser.parse_args(argv)
    if args.action in ("report", "compare-search") and args.method:
        parser.error("Comparison runs both methods")
    if args.action == "refine" and not args.deck:
        parser.error("refine requires --deck")
    try:
        space = Space(read(args.spec), engine.load(), read(args.deck) if args.deck else None)
        methods = ["random", "beam"] if args.action in ("compare-search","report") else [args.method or "beam"]
        out = run(space, methods)
        if args.json:
            args.json.write_text(json.dumps(out, indent=2, ensure_ascii=False)+"\n")
        if args.markdown:
            args.markdown.write_text(markdown(out))
        if not args.json and not args.markdown:
            print(markdown(out))
    except (ValueError, TypeError, KeyError, AttributeError, OSError) as exc:
        parser.error(str(exc))
