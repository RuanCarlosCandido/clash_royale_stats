"""Read-only, versioned card knowledge. No network or match database imports."""

import argparse
import hashlib
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from . import profiles

ROOT = Path(__file__).resolve().parents[1] / "knowledge"
FROZEN = {"2026-12-25": "f5be3b5b01e6167bb952589d981ee01cb600318b7a8ffdfcf6b3b2241ae78aa3"}
FILES = ("catalog", "sources", "types", "taxonomy", "pilot", "rules", "semantics")


def load(release: str | None = None) -> dict:
    version = release or max(p.name for p in ROOT.glob("????-??-??") if p.is_dir())
    folder = ROOT / date.fromisoformat(version).isoformat()
    manifest = folder / "SHA256SUMS"
    if version in FROZEN and hashlib.sha256(manifest.read_bytes()).hexdigest() != FROZEN[version]:
        raise ValueError("Frozen manifest changed")
    if version in FROZEN or manifest.exists():
        entries = {}
        for line in manifest.read_text().splitlines():
            digest, name = line.split("  ")
            entries[name] = digest
        if set(entries) != {p.name for p in folder.glob("*.json")}:
            raise ValueError("Frozen file list changed")
        for name, digest in entries.items():
            if hashlib.sha256((folder / name).read_bytes()).hexdigest() != digest:
                raise ValueError(f"Frozen file changed: {name}")
    keys = FILES + (("profiles", "revisions") if (folder / "profiles.json").exists() else ())
    return {
        "release": version,
        **{key: json.loads((folder / f"{key}.json").read_text()) for key in keys},
    }


def forms(card: dict) -> list[str]:
    return ["base"] + [name for name in ("evolution", "hero") if name + "Medium" in card["assets"]]


def validate(data: dict) -> None:
    contract = ROOT / "schema.json"
    if data["release"] in FROZEN:
        contract = ROOT / data["release"] / "schema.json"
    schema = json.loads(contract.read_text())
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    problem = next(validator.iter_errors(data), None)
    if problem:
        raise ValueError(f"{problem.json_path}: {problem.message}")

    def require(condition: bool, message: str) -> None:
        if not condition:
            raise ValueError(message)

    def reference(key: str) -> None:
        require(key in data["sources"], f"Unresolved source: {key}")

    reference("api")
    catalog = {c["id"]: c for c in data["catalog"]}
    require(len(catalog) == len(data["catalog"]), "Duplicate official ID")
    require(len({c["name"].casefold() for c in catalog.values()}) == len(catalog), "Duplicate name")
    for key, s in data["sources"].items():
        require(
            s["consulted"] <= data["release"]
            and (s["patch"] is None or s["patch"] <= s["consulted"]),
            f"Invalid dates: {key}",
        )
    for c in catalog.values():
        mask = sum(bit for name, bit in (("evolution", 1), ("hero", 2)) if name in forms(c))
        require(mask == c.get("maxEvolutionLevel", 0), f"Review form indicators: {c['name']}")
    pilot = {str(r["id"]) for r in data["pilot"]}
    require(len(pilot) == len(data["pilot"]), "Duplicate pilot")
    require(
        not pilot.intersection(data["types"])
        and pilot.union(data["types"]) == set(map(str, catalog)),
        "Incomplete or overlapping type assignments",
    )
    for kind in data["types"].values():
        reference(kind["source"])
    taxonomy = data["taxonomy"]
    require(set().union(*taxonomy["axes"].values()) == set(taxonomy["roles"]), "Invalid role axes")
    for card_id, kind in data["types"].items():
        require(
            (kind["type"] == "tower") == (catalog[int(card_id)]["slot"] == "tower"),
            "Invalid tower type",
        )
    for rule in data["rules"]:
        for kind, field in (("slots", "slots"), ("manual_limit", "uses"), ("interval", "interval")):
            require((rule["kind"] == kind) == (field in rule), f"Invalid rule field: {field}")
        reference(rule["source"])
        for field in ("card", "exception"):
            if field in rule:
                require(rule[field] in catalog, "Unknown rule subject")
        if "form" in rule:
            require(
                rule.get("card") in catalog and rule["form"] in forms(catalog[rule["card"]]),
                "Invalid rule form",
            )
    for base in data["pilot"]:
        card = catalog[base["id"]]
        for level, stats in base.get("other_levels", {}).items():
            require(
                int(level) != data["semantics"]["reference_level"]
                and stats.keys() <= base["facts"].keys(),
                "Invalid level sample",
            )
        require(set(base["forms"]) == set(forms(card)[1:]), f"Incomplete forms: {card['name']}")
        require((base["type"] == "tower") == (card["slot"] == "tower"), "Inconsistent support slot")
        for name, row in {"base": base, **base["forms"]}.items():
            reference(row["source"])
            fields = set(row.get("inherit", []))
            require(
                fields <= base["facts"].keys() and fields.isdisjoint(row["facts"]),
                "Invalid inheritance",
            )
            require(("cycles" in row) == (name == "evolution"), "Missing or misplaced cycle count")
            if name != "base":
                require(bool(row["mechanics"]), "Missing form delta")
            for k in ("roles", "risks"):
                require(set(row[k]) <= data["taxonomy"][k].keys(), f"Unknown {k} in {card['name']}")
            for m in row["mechanics"]:
                for field in ("source", "corroboration"):
                    if field in m:
                        reference(m[field])
                require(
                    not (m["trigger"].startswith("manual") and "cooldown" in m),
                    "Recheck the single-use rule before adding manual cooldowns",
                )
            facts = {**{k: base["facts"][k] for k in fields}, **row["facts"]}
            if "reported_dps" in facts:
                require("damage" in facts and "interval" in facts, "DPS lacks inputs")
                if abs(facts["reported_dps"] - facts["damage"] / facts["interval"]) > 1:
                    require(bool(row.get("notes")), "Unexplained DPS discrepancy")

    if "profiles" in data:
        profiles.validate_profiles(data, inventory(data))


def inventory(data: dict) -> list[dict]:
    by_id = {r["id"]: r for r in data["pilot"]}
    result = []
    for c in data["catalog"]:
        sheet = by_id.get(c["id"])
        info = sheet or data["types"][str(c["id"])]
        result.append(
            {
                **c,
                "source": "api",
                "type": info["type"],
                "type_source": info["source"],
                "forms": forms(c),
                "pilot": bool(sheet),
                "champion": c["rarity"] == "champion",
            }
        )
    return result


def derive(values: dict) -> dict:
    """Do not turn potential damage or hypothetical roles into observed performance."""
    out = {}
    if values.get("pattern") == "single" and "damage" in values and "interval" in values:
        out["nominal_dps_per_unit"] = round(values["damage"] / values["interval"], 4)
    if "waves" in values:
        out["all_waves"] = {
            k: values[k] * values["waves"]
            for k in ("damage", "building_damage", "tower_damage")
            if k in values
        }
    if "projectiles" in values and "damage" in values:
        out["all_projectiles_damage"] = values["damage"] * values["projectiles"]
    if "targets" in values:
        out["primary_can_target_air"] = values["targets"] == "both"
        out["primary_buildings_only"] = values["targets"] == "buildings"
    if "units" in values:
        out["multiple_bodies"] = values["units"] > 1
    return out


def view(data: dict, query: str, form: str | None = None) -> dict:
    item = next(
        (
            c
            for c in inventory(data)
            if query.casefold().rstrip(".") in (str(c["id"]), c["name"].casefold().rstrip("."))
        ),
        None,
    )
    if not item or (form and form not in item["forms"]):
        raise ValueError("Unknown card or unsupported form")
    base = next((r for r in data["pilot"] if r["id"] == item["id"]), None)
    out = {
        "release": data["release"],
        "inventory": item,
        "semantics": data["semantics"],
        "sheets": {},
    }
    refs = {"api", item["type_source"]}
    for key in [form] if form else item["forms"]:
        if not base:
            out["sheets"][key] = {"state": "unknown"}
            continue
        row = base if key == "base" else base["forms"][key]
        inherited = {k: base["facts"][k] for k in row.get("inherit", [])}
        values = {**inherited, **row["facts"]}
        refs.add(row["source"])
        effects = []
        for e in row["mechanics"]:
            effect = {"source": row["source"], **e}
            refs.add(effect["source"])
            if "corroboration" in e:
                refs.add(e["corroboration"])
            effects.append(effect)
        out["sheets"][key] = {
            "source": row["source"],
            "facts": values,
            "other_levels": row.get("other_levels", {}),
            "inherited": list(inherited),
            "inherited_source": base["source"] if inherited else None,
            "mechanics": effects,
            "entities": row.get("entities", []),
            "cycles": row.get("cycles"),
            "calculation": derive(values),
            "classification": {k: row[k] for k in ("roles", "risks", "rationale")},
            "hypotheses": row.get("hypotheses", []),
            "notes": row.get("notes"),
        }
    if "profiles" in data:
        for key, sheet in out["sheets"].items():
            profiles.resolve(data, item, key, sheet, refs)
    out["rules"] = [
        r
        for r in data["rules"]
        if r.get("card", item["id"]) == item["id"] and (not form or r.get("form", form) == form)
    ]
    refs.update(r["source"] for r in out["rules"])
    out["sources"] = {k: data["sources"][k] for k in sorted(refs)}
    return out


def coverage(data: dict) -> dict:
    items = inventory(data)
    sheets = [(r, k, v) for r in data["pilot"] for k, v in {"base": r, **r["forms"]}.items()]
    counts = Counter()
    attributes = Counter()
    effect_attributes = Counter()
    for base, form, row in sheets:
        counts[form] += 1
        effect_attributes.update(
            {
                key
                for effect in row["mechanics"]
                for key in effect
                if key in data["semantics"]["units"]
            }
        )
        attributes.update(set(row["facts"]).union(row.get("inherit", [])))
    expansion = {}
    if "profiles" in data:
        audit = profiles.audit(data, items, view)
        expansion = {"profiles": audit, "pilot_sheets": counts}
        counts = Counter(row["form"] for row in audit["rows"])
        for p in data["profiles"].values():
            if "facts" in p:
                for _ in range(1 + len(p["forms"])):
                    attributes.update(k for k, v in p["facts"].items() if v not in ("na", "unknown"))
                attributes.update(p.get("sample", {}).keys())
    return {
        "release": data["release"],
        "inventory": len(items),
        **expansion,
        "types": Counter(i["type"] for i in items),
        "champions": sum(i["champion"] for i in items),
        "signals": Counter(k for i in items for k in i["forms"]),
        "pilot": len(data["pilot"]),
        "sheets": counts,
        "total_sheets": sum(counts.values()),
        "sheets_with_entity_data": sum(bool(r.get("entities")) for _, _, r in sheets),
        "sheets_with_hypotheses": sum(bool(r.get("hypotheses")) for _, _, r in sheets),
        "cards_without_cost": [i["name"] for i in items if "elixirCost" not in i],
        "attributes_including_explicit_inheritance": dict(sorted(attributes.items())),
        "sheets_with_effect_parameters": dict(sorted(effect_attributes.items())),
        "sources": len(data["sources"]),
        "caution": "Field presence is not confirmation for a balance patch. Applicability varies by card.",
    }


def main(argv: list[str]) -> None:
    p = argparse.ArgumentParser(prog="clash_royale_stats knowledge")
    p.add_argument("--release", help="Snapshot date, defaults to latest")
    sub = p.add_subparsers(dest="command", required=True)
    for action in ("cards", "card", "roles", "validate", "coverage", "export"):
        cmd = sub.add_parser(action)
        if action == "card":
            cmd.add_argument("name")
            cmd.add_argument("--form", choices=("base", "evolution", "hero"))
        if action == "cards":
            cmd.add_argument("--pilot", action="store_true")
    a = p.parse_args(argv)
    try:
        data = load(a.release)
        validate(data)
        if a.command == "card":
            result = view(data, a.name, a.form)
        elif a.command == "cards":
            result = [item for item in inventory(data) if not a.pilot or item["pilot"]]
        elif a.command == "roles":
            result = data["taxonomy"]
        elif a.command == "coverage":
            result = coverage(data)
        elif a.command == "validate":
            result = {"valid": True, "release": data["release"]}
        else:
            result = data
        print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
    except (ValueError, OSError) as exc:
        sys.exit(f"Knowledge error: {exc}")
