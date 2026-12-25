"""Disjoint routes and conditional failure modes."""
from .catalog import THREATS


def cycles(edges):
    result = []
    for root in sorted(edges):
        def visit(path):
            for node in edges.get(path[-1], []):
                if node == root:
                    result.append(path)
                elif node > root and node not in path:
                    visit(path + [node])
        visit([root])
    return result


def disjoint(routes):
    """Maximum number of card-disjoint alternatives, at most 2**8 unions."""
    states = {frozenset(): 0}
    for route in routes:
        names = frozenset(route["cards"])
        for used, count in list(states.items()):
            if not used & names:
                states[used | names] = max(states.get(used | names, 0), count + 1)
    return max(states.values())


def assess(cards, routes, goals, priority, accepted):
    failures = []
    for key, threat in THREATS.items():
        cuts = threat["cut"]
        needs = list(threat["capabilities"])
        if key == "activation_gap":
            needs += sorted(cap for cap in routes if ":" in cap and cap not in needs
                            and any(any(g.startswith("cycle:") or g == "manual_if_available"
                                        for g in route["requires"]) for route in routes[cap]))
        if key == "unavailable":
            needs += sorted(goals - set(needs))
        for cap in needs:
            paths = routes.get(cap, [])
            providers = sorted({n for p in paths for n in p["cards"]})
            losses = [[n] for n in providers] if cuts == ["one"] else [
                [n for n in providers if set(cards[n]["risks"]).intersection(cuts)]]
            if cuts == ["gated"]:
                losses = [providers]
            for lost in losses:
                if cuts and not lost:
                    continue
                if len(cuts) > 1 and not all(any(tag in cards[n]["risks"] for n in lost) for tag in cuts):
                    continue
                remaining = [p for p in paths if not set(lost).intersection(p["cards"])]
                count = disjoint(remaining)
                minimum = threat["minimum"]
                required = cap in goals or (cap == "heavy_ground" and "heavy_defense" in goals)
                urgent = key in priority
                # One vulnerable member is enough to interrupt a multi-card route.
                exposures = [set().union(*(cards[n]["risks"] for n in p["cards"])) for p in remaining]
                common = set.intersection(*exposures) if exposures else set()
                if not paths:
                    severity = residual = confidence = "Unknown"
                else:
                    confidence = "Moderate" if not cuts and cap in ("ground", "air") else "Low"
                    if count < minimum:
                        severity = ("Critical" if urgent else "High") if required else "Moderate"
                        residual = "Critical" if severity == "Critical" else "High"
                    else:
                        severity = ("High" if required and urgent else "Moderate") if lost else "Low"
                        residual = "Moderate" if count == minimum or common else "Low"
                if key == "activation_gap" and not required:
                    residual = "Moderate"
                partial = []
                if cap == "air":
                    partial = [route for kind in ("partial_air", "air_spell")
                               for route in routes.get(kind, [])
                               if not set(route["cards"]).intersection(lost)
                               and not any(set(cards[n]["risks"]).intersection(cuts) for n in route["cards"])]
                failures.append(dict(partial_mitigations=partial, threat=key, rule="F1", objective=cap, required=required,
                                     priority=urgent, accepted=key in accepted,
                                     preconditions=threat["preconditions"], consequence=threat["consequence"],
                                     affected=lost, compromised=[p for p in paths if p not in remaining],
                                     mitigations=remaining, disjoint=count, shared_exposure=sorted(common),
                                     severity=severity, residual=residual, confidence=confidence, frequency="Unknown"))
    return sorted(failures, key=lambda f: not f["priority"])
