"""Offline audit of a pinned catalog, optionally against local read-only projections."""
import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from clash_royale_stats.knowledge import coverage, inventory, load, validate, view
from research.catalog import inventory as project

VERSION = "2026-12-25"
# Representative compositions. Labels identify the semantic property under test.
CASES = {
    "swarm": ("area", "Minion Horde|Skeleton Army|Goblin Gang|Miner|Skeleton Barrel|Mortar|Zap|Fireball"),
    "bait": ("bait", "Goblin Barrel|Princess|Goblin Gang|Knight|Inferno Tower|Rocket|The Log|Ice Spirit"),
    "beatdown": ("tanking", "Golem|Night Witch|Baby Dragon|Lumberjack|Mega Minion|Tornado|Lightning|Barbarian Barrel"),
    "cycle": ("cycle", "Hog Rider|Ice Golem|Skeletons|Ice Spirit|Musketeer|Cannon|Fireball|The Log"),
    "siege": ("siege", "X-Bow|Tesla|Archers|Knight|Skeletons|Ice Spirit|Fireball|The Log"),
    "bridge spam": ("pressure", "P.E.K.K.A|Battle Ram|Bandit|Royal Ghost|Magic Archer|Electro Wizard|Poison|Zap"),
    "control": ("area_control", "Graveyard|Poison|Baby Dragon|Ice Wizard|Tornado|Tombstone|Knight|Barbarian Barrel"),
    "split": ("split_pressure", "Royal Recruits|Royal Hogs|Flying Machine|Zappies|Goblin Cage|Fireball|Barbarian Barrel|Arrows"),
    "spell cycle": ("chip", "Rocket|The Log|Tornado|Ice Wizard|Knight|Tesla|Skeletons|Ice Spirit"),
    "air beatdown": ("air", "Lava Hound|Balloon|Mega Minion|Skeleton Dragons|Guards|Tombstone|Arrows|Fireball"),
    "hybrid": ("objective", "Mortar|Miner|Minion Horde|Goblin Gang|Spear Goblins|Bats|Fireball|The Log"),
}


def cases(data):
    results = {}
    for label, (probe, names) in CASES.items():
        cards = names.split("|")
        if len(set(cards)) != 8:
            raise ValueError(label)
        matches = []
        for name in cards:
            record = view(data, name, "base")
            s = record["sheets"]["base"]
            if record["inventory"]["slot"] != "main" or not s["context"]:
                raise ValueError(name)
            tags = s["classification"]
            if probe in [s["context"]["condition"], s["fundamental"]["mobility"],
                         *tags["roles"], *tags["risks"]]:
                matches.append(name)
        if not matches:
            raise ValueError(label)
        results[label] = dict(cards=cards, probe=probe, matches=matches)
    return results


def check_db(data, path, personal=False):
    catalog = {c["id"]: c for c in inventory(data)}
    with closing(sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        rows = db.execute("SELECT DISTINCT card,name,tower,variant,cost FROM played").fetchall()
        errors, ambiguous = [], set()
        for key, name, tower, variant, cost in rows:
            c = catalog.get(key)
            if not c or (name, tower, cost) != (c["name"], int(c["slot"] == "tower"), c.get("elixirCost")):
                errors.append([key, name, tower, cost])
            if variant == "unknown-3":
                ambiguous.add(name)
            elif c and variant not in c["forms"]:
                errors.append([key, variant])
        result = dict(ids=len({x[0] for x in rows}), errors=errors, unresolved=sorted(ambiguous))
        if personal:
            decks = set()
            for (line,) in db.execute("""
                SELECT DISTINCT group_concat(name || '/' || variant, '|')
                FROM (SELECT battle, name, variant FROM played
                      WHERE side='team' AND seat=0 ORDER BY battle, card)
                GROUP BY battle"""):
                deck = tuple(sorted(line.split("|")))
                for card in deck:
                    name, form = card.split("/")
                    if not view(data, name, form)["sheets"][form]["classification"]["roles"]:
                        raise ValueError(card)
                decks.add(deck)
            result["configurations"] = sorted(decks)
        return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--local", action="store_true")
    data = load(VERSION)
    validate(data)
    report = coverage(data)
    report["cases"] = cases(data)
    if parser.parse_args().local:
        capture = json.loads(Path("data/phase4-cards.json").read_text())
        if project(capture) != data["catalog"]:
            raise ValueError("Catalog drift")
        report["personal"] = check_db(data, "stats.sqlite", True)
        report["population"] = check_db(data, "data/population.sqlite")
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
