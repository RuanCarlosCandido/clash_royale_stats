"""Qualitative overlay. Detailed Phase 4 measurements keep their own provenance."""

from collections import Counter


def validate_profiles(data, items):
    profiles = data["profiles"]
    sources = data["sources"]
    taxonomy = data["taxonomy"]
    cards = {str(c["id"]): c for c in items}
    if profiles.keys() != cards.keys():
        raise ValueError("Missing or foreign profile")
    for key, p in profiles.items():
        card = cards[key]
        if set(p["forms"]) != set(card["forms"][1:]):
            raise ValueError(f"Incorrect forms for {key}")
        if p["source"] not in sources:
            raise ValueError("Unknown base source")
        if "cost_reading" in p and p["cost_reading"]["source"] not in sources:
            raise ValueError("Unknown cost source")
        if ("cost_rule" in p) != (card["name"] in ("Mirror", "Spirit Empress")):
            raise ValueError("Invalid variable cost")
        if "cost_rule" in p and ("basis" in p["cost_rule"]) != (card["name"] == "Mirror"):
            raise ValueError("Incorrect cost basis")
        if "sample" in p and (card["pilot"] or card["type"] != "troop"):
            raise ValueError("Invalid sample subject")
        if card["pilot"]:
            if p.keys() & {"facts", "roles", "risks"} or p["source"] != card["type_source"]:
                raise ValueError("Conflicting pilot overlay")
        else:
            facts = p.get("facts", {})
            stationary = card["type"] in ("tower", "building")
            spell = card["type"] == "spell"
            if (not facts or (facts["units"] == "na") != spell
                    or (facts["mobility"] == "na") != spell
                    or (facts["mobility"] == "stationary") != stationary
                    or (facts["targets"] in ("none", "allies")) != (facts["pattern"] == "none")):
                raise ValueError(f"Inconsistent primary attack {key}")
            for field in ("roles", "risks"):
                if not p.get(field) or not set(p[field]) <= taxonomy[field].keys():
                    raise ValueError(f"Invalid {field} for {key}")
        if (p["deployment"] == "preplaced") != (card["slot"] == "tower"):
            raise ValueError("Tower deployment")
        for form, row in {"base": p, **p["forms"]}.items():
            if "parameter" in row:
                if (card["pilot"] or (form == "base" and not card["champion"])
                        or row["parameter"]["source"] not in sources):
                    raise ValueError("Incorrect activation parameter")
            if "active_mobility" in row and form != "hero":
                raise ValueError("Incorrect ability state")
        for delta in p["forms"].values():
            if card["pilot"] != ("detail" in delta):
                raise ValueError("Incorrect form inheritance")
            if not card["pilot"] and (delta["source"] not in sources
                                      or delta["role"] not in taxonomy["roles"]):
                raise ValueError("Unsupported delta")
        for row in [p, *p["forms"].values()]:
            if card["name"] in row.get("children", []):
                raise ValueError("Self reference")
    seen = set()
    for r in data["revisions"]:
        identity = r["id"], r["form"], r["field"], r["source"]
        name = r["field"]
        unit = ("tiles" if name in ("dash", "sight") else "hp" if
                "damage" in name or name.endswith("hp") else "seconds")
        if (identity in seen or r["form"] not in cards.get(str(r["id"]), {}).get("forms", [])
                or not sources.get(r["source"], {}).get("patch") or unit != r["unit"]):
            raise ValueError("Invalid patch observation")
        seen.add(identity)
    slots = [r["slots"] for r in data["rules"] if r["kind"] == "slots"]
    if slots != [dict(evolution=["evolution"], hero=["hero", "champion"],
                      wild=["evolution", "hero", "champion"])]:
        raise ValueError("Review standard slots")


def resolve(data, card, form, sheet, refs):
    p = data["profiles"][str(card["id"])]
    delta = p["forms"].get(form)
    refs.add(p["source"])
    if not card["pilot"]:
        roles = list(p["roles"])
        risks = list(p["risks"])
        if delta:
            refs.add(delta["source"])
            if delta["role"] not in roles:
                roles.append(delta["role"])
            if "timing" not in risks:
                risks.append("timing")
        sheet.update(state="qualitative", source=delta["source"] if delta else p["source"],
                     base_source=p["source"], facts=p["facts"],
                     inherited=list(p["facts"]) if delta else [],
                     classification=dict(roles=roles, risks=risks))
    if form == "base" and "sample" in p:
        sheet["facts"] = {**sheet["facts"], **p["sample"]}
        sheet["calculation"] = {"nominal_dps_per_unit": round(
            p["sample"]["damage"] / p["sample"]["interval"], 4)}
    facts = sheet["facts"]
    cost = card.get("elixirCost", "na" if card["slot"] == "tower" else "variable")
    cost = p.get("cost_rule", cost)
    fundamental = dict(cost=cost, deployment=p["deployment"], mechanic=p["mechanic"])
    for k in ("units", "mobility", "targets", "pattern"):
        fallback = "unknown"
        if k in ("units", "mobility") and card["type"] == "spell":
            fallback = "na"
        if k == "units" and card["type"] in ("tower", "building"):
            fallback = 1
        fundamental[k] = facts.get(k, fallback)
    fundamental["type"] = card["type"]
    sheet["fundamental"] = fundamental
    # Same primary defense criterion for pilot and overlay. Keep raw pilot unchanged.
    if (card["type"] != "spell" and fundamental["targets"] in ("ground", "both")
            and "direct_defense" not in sheet["classification"]["roles"]):
        roles = sheet["classification"]["roles"]
        sheet["classification"]["roles"] = [*roles, "direct_defense"]
    if not card["pilot"]:
        sheet["classification"]["rationale"] = p["mechanic"]
    sheet["evidence"] = "reported_partial" if not card["pilot"] else "pilot"
    sheet["conflicts"] = []
    if "reported_dps" in facts and abs(facts["damage"]/facts["interval"] - facts["reported_dps"]) > 1:
        sheet["conflicts"].append("reported_dps_vs_nominal")
    if "cost_reading" in p:
        other = p["cost_reading"]
        refs.add(other["source"])
        sheet["conflicts"].append({"field": "cost", "api": cost, **other})
    sheet["children"] = p["children"] + (delta or {}).get("children", [])
    if delta and not card["pilot"]:
        sheet["base_condition"] = p["condition"]
    sheet["context"] = dict(pressure=p["pressure"], condition=p["condition"],
                            status="interpretation")
    if "trade" in p and "cheap_removal" not in sheet["classification"]["risks"]:
        risks = sheet["classification"]["risks"]
        sheet["classification"]["risks"] = [*risks, "cheap_removal"]
    if "trade" in p:
        sheet["context"]["trade_hypothesis"] = p["trade"]
    if "secondary_targets" in p:
        sheet["context"]["secondary_targets"] = p["secondary_targets"]
    param = (delta or p).get("parameter")
    if param:
        refs.add(param["source"])
        sheet["parameter_source"] = param["source"]
        if form == "evolution":
            sheet["cycles"] = param["value"]
    if form == "hero" or card["champion"]:
        sheet["context"]["ability_cost"] = param["value"] if param else next(
            (e["ability_cost"] for e in sheet.get("mechanics", []) if "ability_cost" in e),
            "unknown")
        sheet["context"]["activation"] = "manual_if_available"
    if form == "evolution":
        sheet["context"]["cycle"] = sheet.get("cycles", "unknown")
    if delta and not card["pilot"]:
        sheet["delta"] = delta
    sheet["revisions"] = [r for r in data["revisions"]
                          if r["id"] == card["id"] and r["form"] == form]
    refs.update(r["source"] for r in sheet["revisions"])
    for r in sheet["revisions"]:
        if r["field"] in facts and facts[r["field"]] != r["after"]:
            sheet["conflicts"].append({"field": r["field"], "table": facts[r["field"]],
                                       "change": r})


def audit(data, items, view):
    rows = []
    sources = Counter()
    periods = Counter()
    categories = Counter()
    for c in items:
        for form in c["forms"]:
            result = view(data, c["name"], form)
            s = result["sheets"][form]
            f = s["fundamental"]
            gaps = [k for k, v in f.items() if v == "unknown"]
            if any(isinstance(x, dict) and x["field"] == "cost" for x in s["conflicts"]):
                gaps.append("cost_conflict")
            if f["cost"] == "variable":
                gaps.append("cost_rule")
            metrics = ["hp", "damage", "interval", "reach", "speed", "radius", "duration"]
            na = set()
            if c["type"] != "troop":
                na.add("speed")
            if c["type"] == "spell":
                na.update(["hp", "interval"])
            if f["targets"] in ("allies", "none"):
                na.update(["damage", "interval", "reach"])
            if form == "evolution" and s["context"]["cycle"] == "unknown":
                gaps.append("cycles")
            if s["context"].get("ability_cost") == "unknown":
                gaps.append("ability_cost")
            refs = {k: v for k, v in result["sources"].items()
                    if k not in {r["source"] for r in result["rules"]}
                    or k in (s["source"], s.get("parameter_source"))
                    or any(r["source"] == k for r in s["revisions"])
                    or any(e["source"] == k for e in s.get("mechanics", []))}
            sources.update(refs.keys())
            periods.update({v["patch"] or "undated" for v in refs.values()})
            categories[c["type"]] += 1
            rows.append(dict(name=c["name"], form=form, type=c["type"],
                             fundamental_gaps=[g for g in gaps if g not in ("cycles", "ability_cost")],
                             activation_gaps=[g for g in gaps if g in ("cycles", "ability_cost")],
                             functional_profile=bool(s["classification"]["roles"]
                                                     and s["classification"]["risks"]
                                                     and s["context"]["condition"]),
                             conflicts=s["conflicts"], detailed=c["pilot"] or "reported_dps" in s["facts"],
                             entities=len(s.get("entities", [])) + len(s["children"]),
                             revisions=len(s["revisions"]),
                             missing_metrics=sorted(set(metrics)-na-s["facts"].keys()),
                             inapplicable=sorted(na)))
    return dict(categories=categories, source_links=sources, patch_links=periods, rows=rows,
                total=len(rows), functional=sum(r["functional_profile"] for r in rows),
                fundamental=sum(not r["fundamental_gaps"] for r in rows))
