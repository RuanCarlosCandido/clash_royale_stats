"""Mechanical states, functional routes and conditional pair hypotheses."""
from .. import knowledge as kb


def describe(data, name, form):
    record = kb.view(data, name)
    refs = {"api", record["inventory"]["type_source"]}
    base = record["sheets"]["base"]
    facts = base["fundamental"]
    ctx = base["context"]
    risks = set(base["classification"]["risks"])
    if facts["type"] == "building":
        risks.add("building")
    if "cheap_removal" in risks:
        risks.add("swarm")
    cost = facts["cost"]
    if not isinstance(cost, int) or any(isinstance(c, dict) and c["field"] == "cost"
                                       for c in base["conflicts"]):
        cost = None
    states = {}
    for key in dict.fromkeys(["base", form]):
        sheet = record["sheets"][key]
        refs.add(sheet["source"])
        if "parameter_source" in sheet:
            refs.add(sheet["parameter_source"])
        gates = []
        if key == "evolution":
            gates.append("cycle:" + str(sheet["context"]["cycle"]))
        if "activation" in sheet["context"]:
            limit = next(r for r in data["rules"] if r["kind"] == "manual_limit")
            uses = "exception" if record["inventory"]["id"] == limit["exception"] else str(limit["uses"])
            gates.extend(["manual_if_available", "ability_cost:" + str(sheet["context"]["ability_cost"]),
                          "uses:" + uses])
        effects = []
        for event in sheet.get("mechanics", []):
            refs.add(event["source"])
            if "corroboration" in event:
                refs.add(event["corroboration"])
            required = [g for g in gates if g.startswith("cycle") or event["trigger"].startswith("manual")]
            effects.append(dict(event=event, requires=required + [event["trigger"]]))
        if key == "hero" and name == "Tombstone":
            gates.append("sacrifice_building")
        states[key] = dict(gates=gates, effects=effects, **{k: sheet[k] for k in (
            "classification", "fundamental", "context", "source", "delta", "conflicts",
            "parameter_source", "evidence", "notes") if k in sheet})
    return dict(id=record["inventory"]["id"], form=form, states=states, risks=sorted(risks),
                roles=base["classification"]["roles"], cost=cost, pressure=ctx["pressure"],
                condition=ctx["condition"], facts=facts, sources=sorted(refs))


def capabilities(cards):
    routes = {}
    edges = {}
    pairs = []

    def add(cap, names, conditions, rule="C2"):
        costs = [cards[n]["cost"] for n in names]
        routes.setdefault(cap, []).append(dict(cards=names, requires=conditions, rule=rule,
                                                deployment_cost=None if None in costs else sum(costs)))

    def synergy(a, b, kind, condition, rule="S2", status="plausible"):
        condition = [*condition, cards[a]["condition"], cards[b]["condition"]]
        pairs.append(dict(cards=[a, b], mechanism=kind, requires=list(dict.fromkeys(condition)), rule=rule, status=status))

    for n, c in cards.items():
        f = c["facts"]
        ctx = c["states"]["base"]["context"]
        gates = [c["condition"]]
        if "position" in c["risks"]:
            gates.append("position")
        if "activation" in ctx and c["condition"] == "ability":
            gates += c["states"]["base"]["gates"]
        if c["pressure"] == "supported":
            needed = "tanking" if "support" in c["roles"] or c["condition"] in ("screen", "tank") else "support"
            edges[n] = [m for m, other in cards.items() if m != n and needed in other["roles"]]
            for m in edges[n]:
                requirements = gates + [needed, cards[m]["condition"]]
                add("assisted_pressure", [n, m], requirements, "D1")
                if "objective" in c["roles"]:
                    add("escorted", [n, m], requirements, "D1")
        for role in c["roles"]:
            extra = {"counterpush": ["survival"], "bait": ["opponent_response"],
                     "replay": ["previous_eligible"]}.get(role, [])
            if role in ("pressure", "objective", "sustained_pressure") and c["pressure"] == "supported":
                for m in edges[n]:
                    add(role, [n, m], gates + [needed, cards[m]["condition"]], "D1")
                continue
            add(role, [n], gates + extra)
        if c["pressure"] == "independent":
            add("independent", [n], gates)
        if f["type"] == "spell" and "chip" in c["roles"]:
            add("spell_chip", [n], gates)
        if "objective" in c["roles"]:
            if f["mobility"] == "air":
                if n in edges:
                    for m in edges[n]:
                        add("air_objective", [n, m], gates + [needed, cards[m]["condition"]], "D1")
                else:
                    add("air_objective", [n], gates)
            if f["type"] == "building":
                add("siege", [n], gates)
        if f["type"] == "spell" and f["targets"] == "both":
            add("air_spell", [n], gates, "C1")
        if f["targets"] == "mixed" and n in ("Goblin Gang", "Rascals", "Goblinstein"):
            add("partial_air", [n], ["ranged_component_alive", "in_range"], "C1")
        if n == "Spirit Empress":
            add("partial_air", [n], ["mounted", "reserve:6", "in_range"], "C1")
        if ctx.get("secondary_targets") == "both":
            add("partial_air", [n], ["secondary_active", "in_range"], "C1")
        if f["type"] in ("building", "troop"):
            for target in ("air", "ground"):
                if f["targets"] in (target, "both"):
                    add(target, [n], ["position", "in_range"], "C1")
                    if target == "ground" and "heavy_defense" in c["roles"]:
                        add("heavy_ground", [n], gates)
        for state, row in c["states"].items():
            if row["gates"]:
                add(state + ":activation", [n], row["gates"])
            if state != "base":
                if "delta" in row:
                    delta = row["delta"]
                    add(state + ":mechanic:" + delta["mechanic"], [n],
                        row["gates"] + [delta["condition"]], "C1")
                roles = [row["delta"]["role"]] if "delta" in row else row["classification"]["roles"]
                for role in roles:
                    condition = row.get("delta", {}).get("condition", c["condition"])
                    extra = {"counterpush": ["survival"], "bait": ["opponent_response"]}.get(role, [])
                    add(state + ":" + role, [n], row["gates"] + [condition] + extra)
            for event in row["effects"]:
                for effect in event["event"]["effects"]:
                    add(state + ":" + effect, [n], event["requires"], "C1")

    def draws(c):
        return ("bait" in c["roles"] and "spell" in c["risks"]
                and (c["pressure"] == "independent" or "counterpush" in c["roles"]))

    for a, x in cards.items():
        for b, y in cards.items():
            if a == b:
                continue
            if draws(x) and draws(y):
                conditions = ["same_spell_effective", "credible_threat", "opponent_spends_spell",
                              "second_before_return", x["condition"], y["condition"]]
                conditions += ["survival:" + n for n in (a, b) if cards[n]["pressure"] != "independent"]
                add("bait_window", [a, b], conditions, "S3")
                synergy(a, b, "bait", conditions, "S3", "hypothesis")
            if "tanking" in x["roles"] and "support" in y["roles"]:
                synergy(a, b, "escort", ["front_absorbs", "support_in_range"])
            if "counterpush" in x["roles"] and "tanking" in y["roles"]:
                synergy(a, b, "counterattack", ["defend", "survive", "screen"], status="sequence")
            if x["facts"]["targets"] == "both" and y["facts"]["targets"] == "ground":
                synergy(a, b, "target_extension", ["air_in_range"], "S1", "mechanical")
            if ("kite" in x["roles"] or a == "Tornado") and y["facts"]["pattern"] == "area":
                synergy(a, b, "group_for_area", ["eligible_path", "overlap"], status="sequence")
            if a < b and x["pressure"] == y["pressure"] == "independent":
                synergy(a, b, "parallel_pressure", ["distinct_targets", "elixir", "timing"], status="hypothesis")
            if "split_pressure" in x["roles"] and y["pressure"] == "independent":
                synergy(a, b, "split", ["other_lane", "elixir"], status="hypothesis")
            if (a < b and "spell" not in (x["facts"]["type"], y["facts"]["type"])
                    and x["facts"]["targets"] == y["facts"]["targets"] == "both" and (
                    "spell" in x["risks"]) != ("spell" in y["risks"])):
                synergy(a, b, "alternative_air", ["verify_second_survives_spell"], status="hypothesis")
    return routes, edges, pairs
