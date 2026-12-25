"""Frozen offline structural model."""
import hashlib
import json
from itertools import permutations
from pathlib import Path

from .. import knowledge as kb
from .capabilities import capabilities, describe
from .failure import assess, cycles, disjoint
from .catalog import GOALS, PLANS, RULES, THREATS

VERSION = "1.0.0"
RELEASE = "2026-12-25"
ROOT = Path(__file__).parent


def digest():
    files = [*ROOT.glob("*.py"), ROOT / "cases.json", ROOT / "METHOD.md",
             ROOT.parent / "knowledge.py", ROOT.parent / "profiles.py",
             kb.ROOT / RELEASE / "SHA256SUMS"]
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    return hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()


def load():
    if digest() != (ROOT / "v1.sha256").read_text().strip():
        raise ValueError("Structural v1 changed. Publish a new version.")
    data = kb.load(RELEASE)
    kb.validate(data)
    return data


def check(deck, data):
    arrays = ("cards", "objectives", "priority_threats", "acceptable_risks", "required_cards",
              "excluded_cards")
    fields = {*arrays, "forms", "tower", "strategy", "required_forms", "release", "mode", "period"}
    if not isinstance(deck, dict) or deck.keys() - fields:
        raise ValueError("Unexpected deck fields")
    for key in arrays:
        values = deck.get(key, [])
        if (not isinstance(values, list) or not all(isinstance(v, str) and v for v in values)
                or len(set(values)) != len(values)):
            raise ValueError(f"Invalid or repeated {key}")
    if (deck.get("release") != RELEASE or deck.get("period", RELEASE) != RELEASE
            or deck.get("mode") != "standard_deck"):
        raise ValueError("Unresolved legality outside standard_deck on " + RELEASE)
    cards = sorted(deck.get("cards", []))
    tower = deck.get("tower")
    forms = deck.get("forms", {})
    if len(cards) != 8 or not isinstance(tower, str) or not isinstance(forms, dict) or forms.keys() - set(cards):
        raise ValueError("Expected eight cards, tower and unambiguous forms")
    if set(deck.get("priority_threats", [])) - THREATS.keys():
        raise ValueError("Unknown threat")
    if "strategy" in deck and (not isinstance(deck["strategy"], str) or not deck["strategy"].strip()):
        raise ValueError("Invalid strategy")
    if set(deck.get("required_cards", [])) - set(cards) or set(deck.get("excluded_cards", [])) & set(cards):
        raise ValueError("Card constraint violated")
    required = deck.get("required_forms", [])
    if not isinstance(required, list):
        raise ValueError("Invalid required_forms")
    for r in required:
        if (not isinstance(r, dict) or set(r) != {"card", "form"} or r["card"] not in cards
                or forms.get(r["card"], "base") != r["form"]):
            raise ValueError("Form constraint violated")
    catalog = {c["name"]: c for c in kb.inventory(data)}
    demands = {}
    queen = False
    for name in [*cards, tower]:
        c = catalog.get(name)
        form = forms.get(name, "base")
        if (not c or form not in c["forms"] or c["slot"] != ("tower" if name == tower else "main")
                or tower in cards):
            raise ValueError(f"Invalid slot or ambiguous form for {name}")
        if form != "base" or c["champion"]:
            demands[name] = "champion" if form == "base" else form
            queen |= c["id"] == 26000072 and form == "evolution"
    slots = next(r["slots"] for r in data["rules"] if r["kind"] == "slots")
    if queen:
        slots = {"wild": ["evolution"], "merged": slots["wild"]}
    options = [dict(zip(demands, order)) for order in permutations(slots, len(demands))
               if all(kind in slots[s] for kind, s in zip(demands.values(), order))
               and (not queen or order[list(demands).index("Archer Queen")] == "wild")]
    if not options:
        raise ValueError("Incompatible special slots")
    return cards, options


def analyze(deck, data):
    names, slots = check(deck, data)
    cards = {n: describe(data, n, deck.get("forms", {}).get(n, "base")) for n in names}
    routes, edges, pairs = capabilities(cards)
    declared = deck.get("strategy")
    signals = [k for k in ("siege", "bait_window", "split_pressure", "escorted", "independent", "cycle")
               if k in routes]
    objectives = deck.get("objectives", PLANS.get(declared, [] if declared else signals))
    goals = {cap for goal in objectives for cap in GOALS.get(goal, [goal])}
    known = {"partial_air", "air_spell", "assisted_pressure"} | set(data["taxonomy"]["roles"]) | set(routes) | {
        cap for t in THREATS.values() for cap in t["capabilities"]} | {"heavy_ground", "spell_chip"}
    if goals - known:
        raise ValueError("Unsupported objectives: " + str(sorted(goals - known)))
    accepted = deck.get("acceptable_risks", [])
    failures = assess(cards, routes, goals, deck.get("priority_threats", []), accepted)
    providers = {cap: sorted({n for path in paths for n in path["cards"]})
                 for cap, paths in routes.items()}
    unique = {cap: sorted(set.intersection(*(set(p["cards"]) for p in paths)))
              for cap, paths in routes.items()}
    concentration = {n: sorted(k for k in goals if n in unique.get(k, [])) for n in names}
    costs = {n: c["cost"] for n, c in cards.items()}
    total = None if None in costs.values() else sum(costs.values())
    def scenario_id(f):
        key = f["threat"] + "/" + f["objective"]
        if THREATS[f["threat"]]["cut"] == ["one"]:
            key += "/" + ",".join(f["affected"])
        return key

    vector = dict(providers=providers, redundancy={k: disjoint(v) for k, v in routes.items()},
                  concentration=concentration, exposure={n: c["risks"] for n, c in cards.items()},
                  pressure={n: c["pressure"] for n, c in cards.items()}, costs=costs, total=total,
                  forms={n: c["form"] for n, c in cards.items()},
                  activation={n: c["states"][c["form"]]["gates"] for n, c in cards.items()},
                  support=edges, tower=deck["tower"],
                  essential=sorted(goals),
                  synergy=[[p["mechanism"], *p["cards"]] for p in pairs],
                  severity={scenario_id(f): f["severity"] for f in failures},
                  residual={scenario_id(f): f["residual"] for f in failures})
    evaluated = {f["threat"] for f in failures}
    return dict(engine=VERSION, release=RELEASE, hash=digest(), deck={**deck, "cards": names},
                slots=slots, strategy=dict(origin="declared" if declared else "inferred",
                                          name=declared, signals=signals, objectives=objectives,
                                          essential=sorted(goals), unresolved=sorted(goals - routes.keys())),
                no_matching_cut=sorted(THREATS.keys() - evaluated),
                unrecognized_strategy=bool(declared and declared not in PLANS),
                unmapped_acceptances=sorted(set(accepted) - THREATS.keys()),
                cards=cards, tower=describe(data, deck["tower"], "base"),
                unresolved_targets=[n for n in names if cards[n]["facts"]["targets"] in ("mixed", "conditional", "unknown")],
                baseline_dependencies=["hand", "rotation", "deployment_elixir", "eligible_target"],
                source_index="knowledge/" + RELEASE + "/sources.json",
                capabilities=routes, support_cycles=cycles(edges), single_points={k: v for k, v in unique.items() if v},
                economy=dict(rule="E1", activation_costs={
                    n: c["states"][c["form"]]["context"]["ability_cost"] for n, c in cards.items()
                    if "ability_cost" in c["states"][c["form"]]["context"]},
                             expensive=[n for n, cost in costs.items() if cost and cost >= 5],
                             cheaper_removal_hypothesis=[n for n in names if "cheap_removal" in cards[n]["risks"]],
                             independent_investments=routes.get("independent", [])),
                synergies=pairs, scenarios=failures, vector=vector, rules=RULES,
                construction_rules=data["rules"], threat_catalog=THREATS)


def compare(results):
    if len(results) < 2:
        raise ValueError("Expected at least two analyses")
    baseline = results[0]
    changes = []

    def exposures(rows):
        return {tag + "/" + name for name, tags in rows.items() for tag in tags}

    for result in results[1:]:
        if any(result[k] != baseline[k] for k in ("engine", "release", "hash")):
            raise ValueError("Incompatible versions")
        delta = {}
        for axis, before in baseline["vector"].items():
            after = result["vector"][axis]
            if before == after:
                continue
            if isinstance(before, dict):
                delta[axis] = {k: [before.get(k), after.get(k)] for k in sorted(before.keys() | after.keys())
                               if before.get(k) != after.get(k)}
            else:
                delta[axis] = [before, after]
        a, b = baseline["capabilities"], result["capabilities"]
        before = baseline["vector"]["exposure"]
        after = result["vector"]["exposure"]
        changes.append(dict(new_exposures=sorted(exposures(after) - exposures(before)),
                            removed_exposures=sorted(exposures(before) - exposures(after)),
                            added=sorted(b.keys() - a.keys()), removed=sorted(a.keys() - b.keys()),
                            dependencies={k: [a.get(k), b.get(k)] for k in sorted(a.keys() | b.keys())
                                          if a.get(k) != b.get(k)}, tradeoffs=delta,
                            same_goals=baseline["strategy"]["essential"] == result["strategy"]["essential"]))
    return dict(analyses=results, changes=changes)
