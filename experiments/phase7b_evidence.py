"""Replay chosen examples and count discoveries in the same search domain."""
import json

from clash_royale_stats import generation as g


def evidence(case, chosen, space, runs, ref, reports):
    def compact(key):
        return tuple(n for n, f in key)

    old = json.loads((reports / f"phase7a-{case}.json").read_text())
    labels = {"new":{"A":3,"B":2},"P7":{"C":0},"P8":{"D":1}}
    decks = {name:g.signature(old["candidates"][i]["deck"]) for name,i in labels[case].items()}
    if space.start:
        decks[case] = g.signature(space.start)
    for name,(run,position) in chosen.items():
        decks[name] = runs[run][1][position-1][0]
    results = {}
    for name,key in decks.items():
        deck = dict(space.context, cards=list(compact(key)), forms={n:f for n,f in key if f!="base"})
        analysis = g.engine.analyze(deck,space.data)
        row = g.summarize(analysis,set(space.reserve))
        row["on_reference"] = frozenset(row["axes"].items()) in ref
        row["discoveries"] = {}
        for run,(data,rows) in runs.items():
            hits = [i for i,(k,a) in enumerate(rows) if compact(k)==compact(key)]
            exact = [i for i in hits if rows[i][0]==key]
            assert all(rows[i][1]==row["axes"] for i in exact)
            row["discoveries"][run] = dict(names=[i+1 for i in hits], exact=[i+1 for i in exact],
                    front=bool(set(hits).intersection(data["front"])),
                    pick=bool(set(hits).intersection(data["picks"])))
        results[name] = row
    return results
