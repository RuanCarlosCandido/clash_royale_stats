"""Offline discovery v0.1.0. PYTHONPATH=. python experiments/phase7d.py OUT [Name=form ...]"""
import gzip
import json
import random
import sys
import time
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations, permutations, product
from pathlib import Path

from clash_royale_stats import structural as engine

VERSION = "0.1.0"
SEEDS = (71, 1531, 9007)
N = 600
FUNCTIONS = {"air", "ground", "heavy_ground", "swarm_control", "interruption",
             "counterpush", "objective", "spell_chip", "area_control"}
RISKS = {"area", "spell", "cheap_removal", "swarm"}


class Discovery:
    def __init__(self, anchors):
        self.data = engine.load()
        inventory = engine.kb.inventory(self.data)
        self.main = {c["name"]: c for c in inventory if c["slot"] == "main"}
        self.towers = [c["name"] for c in inventory if c["slot"] == "tower"]
        self.slots = next(r["slots"] for r in self.data["rules"] if r["kind"] == "slots")
        self.cards = {(n, f): engine.describe(self.data, n, f)
                      for n, c in self.main.items() for f in c["forms"]}
        self.fixed = tuple(anchors.items())
        if not 1 <= len(anchors) <= 8 or not all(a in self.cards for a in self.fixed) or not self.legal(self.fixed):
            raise ValueError("Invalid anchor set")
        self.free = sorted(self.main.keys() - anchors.keys())

    def legal(self, group):
        # Partial slot matching mirrors v1, including the merged Queen exception.
        needs = [f if f != "base" else "champion" for n, f in group
                 if f != "base" or self.main[n]["champion"]]
        if ("Archer Queen", "evolution") in group:
            needs.remove("evolution")
            return len(needs) <= 1 and all(k in self.slots["wild"] for k in needs)
        return any(all(k in self.slots[s] for k, s in zip(needs, order))
                   for order in permutations(self.slots, len(needs)))

    def variants(self, names, fixed):
        for forms in product(*(self.main[n]["forms"] for n in names)):
            g = fixed + tuple(zip(names, forms))
            if self.legal(g):
                yield g

    def deck(self, group, tower):
        deck = dict(cards=[n for n, f in group], forms=dict(group), tower=tower,
                    release=engine.RELEASE, mode="standard_deck")
        engine.check(deck, self.data)
        return deck

    def routes(self, group):
        return engine.capabilities({a[0]: self.cards[a] for a in group})[0]

    @lru_cache(None)
    def pair(self, a, b):
        cards = {i[0]: self.cards[i] for i in (a, b)}
        routes, _, links = engine.capabilities(cards)
        def add(kind, x, y, *conditions):
            links.append(dict(mechanism=kind, cards=[x[0], y[0]], requires=list(conditions),
                              status="hypothesis", rule=VERSION))
        for x, y in ((a, b), (b, a)):
            c, d = self.cards[x], self.cards[y]
            roles = set(d["roles"])
            if "area" in c["risks"] and "interruption" in roles:
                add("interrupt_splash", y, x, "interruptible_source", "before_hit")
            if c["facts"]["pattern"] == "single" and "swarm_control" in roles:
                add("clear_screen", y, x, "blocking_swarm", "overlap")
            if "counterpush" in c["roles"] and "objective" in roles:
                add("convert_" + d["condition"], x, y, "survival", "elixir", d["condition"])
            if x[1]+":untargetable" in routes and x[0] in [
                    p["cards"][0] for p in routes[x[1]+":untargetable"]]:
                if d["facts"]["type"] != "spell" and roles & {"kite", "tanking", "area_control"}:
                    add("reacquire", x, y, "first_nonlethal_hit_per_unit", "eligible_other_target",
                        "slower_followup", *c["states"][x[1]]["gates"])
                if "interruption" in roles:
                    add("bridge_delay", y, x, "first_nonlethal_hit_per_unit", "delay_next_attack",
                        *c["states"][x[1]]["gates"])
            if x[1] != "base" and x[1]+":area_damage" in routes and "kite" in roles:
                if any(p["cards"] == [x[0]] for p in routes[x[1]+":area_damage"]):
                    add("special_area", y, x, "overlap", *c["states"][x[1]]["gates"])
        shared = sorted(RISKS.intersection(self.cards[a]["risks"], self.cards[b]["risks"]))
        return links, shared

    def edges(self, group):
        return [p for a, b in combinations(group, 2) for p in self.pair(a, b)[0]]

    def scan(self, out):
        pools = defaultdict(list)
        totals = {}
        with gzip.open(out/"scan.jsonl.gz", "wt") as log:
            for size in sorted({max(len(self.fixed), k) for k in (2, 3)}):
                count = Counter()
                for names in combinations(self.free, size-len(self.fixed)):
                    count["possible"] += 1
                    for i, g in enumerate(self.variants(names, self.fixed)):
                        count["configs"] += 1
                        count["names"] += i == 0
                        links = self.edges(g)
                        tags = sorted({p["mechanism"] for p in links})
                        risks = [[a[0], b[0], r] for a,b in combinations(g,2)
                                 if (r := self.pair(a,b)[1])]
                        routes, deps, _ = engine.capabilities({a[0]: self.cards[a] for a in g})
                        gaps = sorted(n for n,v in deps.items() if not v)
                        print(json.dumps([g, tags, risks, gaps, sorted(routes)], ensure_ascii=False), file=log)
                        count.update(tags)
                        # Connected via positive interactions, even without a tower route.
                        reached = {self.fixed[0][0]}
                        for _ in g:
                            for p in links:
                                if reached.intersection(p["cards"]):
                                    reached.update(p["cards"])
                        if len(reached) == size:
                            count["connected"] += 1
                            for tag in tags:
                                pools[tag].append(g)
                totals[size] = count
        return totals, pools

    def grow(self, rng, pools):
        tag = rng.choice(sorted(pools)) if pools else None
        g = rng.choice(pools[tag]) if tag else self.fixed
        trace = []
        while len(g) < 8:
            _, deps, _ = engine.capabilities({a[0]: self.cards[a] for a in g})
            missing = {n for n,v in deps.items() if not v}
            choices = defaultdict(list)
            available = sorted(set(self.free)-{a[0] for a in g})
            for n in rng.sample(available, min(len(available), 28)):
                for h in self.variants([n], g):
                    b = h[-1]
                    for a in g:
                        for p in self.pair(a,b)[0]:
                            choices[p["mechanism"]].append((b,p["cards"]))
                    if missing:
                        _, new, _ = engine.capabilities({a[0]: self.cards[a] for a in h})
                        for m in sorted(missing):
                            if new[m]:
                                choices["resolve"].append((b,[m,n]))
            if not choices:
                return None
            kind = "resolve" if "resolve" in choices else rng.choice(sorted(choices))
            b, pair = rng.choice(choices[kind])
            trace.append([kind,pair])
            g += (b,)
        return g, [tag, trace]

    def metrics(self, g):
        routes, deps, links = engine.capabilities({a[0]: self.cards[a] for a in g})
        live = tuple(a for a in g if "cheap_removal" not in self.cards[a]["risks"])
        paths = sorted({self.cards[a]["condition"] for a in g
                        if any(p["cards"][0] == a[0] for p in routes.get("objective", []))}
                       | ({"spell_chip"} if "spell_chip" in routes else set()))
        edges = self.edges(g)
        linked = {n for p in edges for n in p["cards"]}
        # Same axes for all methods. No credit for losing functionality on removal.
        axes = [int(bool(paths)), len(linked), -sum(not v for v in deps.values()),
                len({"air","ground"} & self.routes(live).keys())]
        return dict(axes=axes, paths=paths, functions=sorted(FUNCTIONS & routes.keys()),
                    mechanisms=sorted({p["mechanism"] for p in edges}))

    def diagnose(self, g):
        result = {}
        full = self.metrics(g)
        for a in self.fixed:
            rest = tuple(x for x in g if x != a)
            removed = self.metrics(rest)
            def compare(h):
                m = self.metrics(h)
                return {k: sorted(set(full[k])-set(m[k])) for k in ("functions","paths","mechanisms")}
            substitutes = {}
            for n in sorted(set(self.main)-dict(g).keys()):
                for h in self.variants([n],rest):
                    self.deck(h,self.towers[0])
                    substitutes[str(h[-1])] = compare(h)
            normal = rest + ((a[0],"base"),)
            swaps = {}
            if a[1] == "evolution":
                for b in rest:
                    h = tuple(x for x in normal if x != b) + ((b[0],"evolution"),)
                    if b[1]=="base" and h[-1] in self.cards and self.legal(h):
                        self.deck(h,self.towers[0])
                        swaps[b[0]] = sorted(self.routes(h).keys()-self.routes(normal).keys())
            result[a[0]] = dict(removed=removed, lost=compare(rest), replacements=substitutes,
                                normal=compare(normal) if self.legal(normal) else None, slot=swaps,
                                specific=sorted(self.routes(g).keys()-self.routes(normal).keys()))
        return result


def dominates(a,b):
    return a != b and all(x>=y for x,y in zip(a,b))


def experiment(d, out):
    start = time.perf_counter()
    counts, pools = d.scan(out)
    summary = dict(version=VERSION, scan=counts, scan_seconds=time.perf_counter()-start, runs={})
    for method in ("random","grow"):
        for seed in SEEDS:
            start = time.perf_counter()
            rng = random.Random(seed)
            rows = []
            seen = set()
            for _ in range(N*20):
                if method == "random":
                    variants = list(d.variants(rng.sample(d.free,8-len(d.fixed)),d.fixed))
                    if not variants:
                        continue
                    g, trace = rng.choice(variants), None
                else:
                    proposal = d.grow(rng,pools)
                    if not proposal:
                        continue
                    g, trace = proposal
                tower = rng.choice(d.towers)
                key = (tuple(sorted(g)),tower)
                if key in seen:
                    continue
                seen.add(key)
                d.deck(g,tower)
                m = d.metrics(g)
                rest = d.metrics(tuple(x for x in g if x not in d.fixed))
                rows.append(dict(g=g,tower=tower,trace=trace,**m,
                                 lost=sorted(set(m["functions"])-set(rest["functions"])),
                                 retained=bool(rest["paths"])))
                if len(rows)==N:
                    break
            axes = {tuple(r["axes"]) for r in rows}
            front = {a for a in axes if not any(dominates(b,a) for b in axes)}
            for r in rows:
                r["front"] = tuple(r["axes"]) in front
            label = method+str(seed)
            (out/(label+".json")).write_text(json.dumps(rows))
            summary["runs"][label] = dict(seconds=time.perf_counter()-start,n=len(rows),
                pareto=sum(r["front"] for r in rows), paths=Counter(p for r in rows for p in r["paths"]),
                mechanisms=Counter(p for r in rows for p in r["mechanisms"]),
                axes=[sum(x) for x in zip(*(r["axes"] for r in rows))],
                retained=sum(r["retained"] for r in rows), loss=Counter(p for r in rows for p in r["lost"]),
                signatures=len({tuple(r["paths"]) for r in rows}))
            print(label,summary["runs"][label]["seconds"],flush=True)
    (out/"summary.json").write_text(json.dumps(summary,indent=2))


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(exist_ok=True,parents=True)
    anchors = dict(s.rsplit("=",1) for s in sys.argv[2:]) or {"Minion Horde":"evolution"}
    experiment(Discovery(anchors),out)
