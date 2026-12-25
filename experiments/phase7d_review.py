"""Replay the Minion Horde case study after generation, including the 7B comparison."""
import json
import sys
from pathlib import Path
from collections import Counter
from itertools import combinations
from experiments.phase7d import Discovery, SEEDS, engine

PICKS = [(1531,441),(71,251),(1531,68),(71,224)]


def review(out):
    d = Discovery({"Minion Horde":"evolution"})
    summary = json.loads((out/"summary.json").read_text())
    for method in ("grow","random"):
        sets = []
        for seed in SEEDS:
            label = method+str(seed)
            rows = json.loads((out/(label+".json")).read_text())
            sets.append({tuple(r["paths"]) for r in rows})
            run = summary["runs"][label]
            run["core_sizes"] = Counter()
            run["anchor_edges"] = Counter()
            run["connected_prefixes"] = Counter()
            for r in rows:
                g = tuple(map(tuple,r["g"]))
                if r["trace"]:
                    run["core_sizes"][8-len(r["trace"][1])] += 1
                run["anchor_edges"].update(sorted({p["mechanism"] for p in d.edges(g)
                                                    if g[0][0] in p["cards"]}))
                for size in range(2,9):
                    reached = {g[0][0]}
                    edges = d.edges(g[:size])
                    for _ in range(size):
                        for e in edges:
                            if reached.intersection(e["cards"]):
                                reached.update(e["cards"])
                    run["connected_prefixes"][size] += len(reached)==size
        summary[method+"_jaccard"] = [len(a&b)/len(a|b) for a,b in combinations(sets,2)]
    picks = []
    for seed,i in PICKS:
        r = json.loads((out/f"grow{seed}.json").read_text())[i]
        g = tuple(map(tuple,r["g"]))
        assert r["front"] and g[:1]==d.fixed
        deck = d.deck(g,r["tower"])
        analysis = engine.analyze(deck,d.data)
        variants = []
        for h in d.variants([n for n,f in g[1:]],d.fixed):
            for t in d.towers:
                d.deck(h,t)
            variants.append(dict(forms=dict(h),routes=sorted(d.routes(h).keys()-d.routes(g).keys())))
        ids = ";".join(str(d.main[n]["id"]) for n,f in g)
        picks.append(dict(seed=seed,index=i,deck=deck,trace=r["trace"],axes=r["axes"],
                          link="https://link.clashroyale.com/en/?clashroyale://copyDeck?deck="+ids,
                          variants=variants,cost=analysis["vector"]["total"],
                          interactions=d.edges(g),diagnostics=d.diagnose(g)))
    summary["towers"] = {n:engine.describe(d.data,n,"base")["condition"] for n in d.towers}
    summary["7B"] = {}
    for case,rows in json.loads(Path("reports/phase7b-evidence.json").read_text()).items():
        for label,row in rows.items():
            deck = row["deck"]
            g = tuple((n,deck["forms"].get(n,"base")) for n in deck["cards"])
            d.deck(g,deck["tower"])
            summary["7B"][label] = d.metrics(g)
    for name,data in (("summary",summary),("picks",picks)):
        Path(f"reports/phase7d-{name}.json").write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n")


if __name__ == "__main__":
    review(Path(sys.argv[1]))
