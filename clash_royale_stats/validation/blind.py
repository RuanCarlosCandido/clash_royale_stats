"""Pre-match projection. No outcome reader."""

import hashlib
import json
import sqlite3
import tomllib
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

from .. import structural as engine

ROOT = Path(__file__).parent
PIN = "5d13ac93b175b6bb90d831e85ef4e402e6d38c48b5629aac96efa90919c74a8f"
PROTOCOL = ROOT / "protocol.md"


def digest(value):
    return hashlib.sha256(value).hexdigest()


def encode(value):
    return json.dumps(
        value, sort_keys=True, ensure_ascii=False, allow_nan=False
    ).encode()


def verify():
    if engine.digest() != PIN or engine.VERSION != "1.0.0":
        raise ValueError("Unexpected engine")
    return engine.load()


def partition(time, cutoff):
    delta = datetime.fromisoformat(time) - datetime.fromisoformat(cutoff)
    if delta <= timedelta():
        return "development"
    if delta < timedelta(days=14):
        return "calibration"
    return "validation" if delta < timedelta(days=74) else "reserved"


def calendar():
    patches = tomllib.loads(Path("population.toml").read_text())["patch"]
    return [
        dict(
            p,
            effective_day=p["name"],
            confirmed_through=str(
                datetime.fromisoformat(p["end"]).date() - timedelta(days=1)
            ),
            next_change=patches[i + 1]["name"] if i + 1 < len(patches) else None,
        )
        for i, p in enumerate(patches)
    ]


def period(day, patches):
    for p in patches:
        if p["start"] <= day < p["end"]:
            return p["name"]
    return ("presumed/" if day >= patches[-1]["end"] else "unknown/") + day


ALLOW = {
    "battles": "id time mode type selection league arena",
    "participants": "battle side seat tag",
    "played": "battle side seat name variant level tower",
    "event": "battle first_run",
    "runs": "id started finished",
}


def authorize(action, table, column, *_):
    if action == sqlite3.SQLITE_SELECT or (
        action == sqlite3.SQLITE_READ and column in ALLOW.get(table, "").split()
    ):
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def project(path):
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        db.execute("PRAGMA query_only=ON")
        db.set_authorizer(authorize)
        events = {}
        for (
            key,
            time,
            league,
            arena,
            start,
            finished,
            side,
            seat,
            tag,
            tower,
            name,
            form,
            level,
        ) in db.execute("""
            SELECT b.id,b.time,b.league,b.arena,r.started,r.finished,p.side,p.seat,p.tag,
                   c.tower,c.name,c.variant,c.level
            FROM battles b JOIN event e ON e.battle=b.id JOIN runs r ON r.id=e.first_run
            LEFT JOIN participants p ON p.battle=b.id
            LEFT JOIN played c ON c.battle=p.battle AND c.side=p.side AND c.seat=p.seat
            WHERE b.type='pathOfLegend' AND b.mode='Ranked1v1_NewArena'
              AND b.selection='collection' ORDER BY b.time,b.id"""):
            event = events.setdefault(
                key, (time, league, arena, start, finished, defaultdict(list))
            )
            event[-1][side, seat, tag].append((tower, name, form, level))
        return events
    finally:
        db.close()


def profile(cards, data):
    if len(cards) != 9 or any(
        not n or not l or f not in ("hero", "base", "evolution") for _, n, f, l in cards
    ):
        raise ValueError("incomplete")
    towers = [n for t, n, f, _ in cards if t and f == "base"]
    if len(towers) != 1:
        raise ValueError("tower")
    deck = {
        "mode": "standard_deck",
        "release": engine.RELEASE,
        "tower": towers[0],
        "cards": sorted(n for t, n, _, _ in cards if not t),
        "forms": {n: f for _, n, f, _ in cards if f != "base"},
        "objectives": ["air", "ground", "heavy_defense"],
    }
    result = engine.analyze(deck, data)
    v = result["vector"]
    air = v["providers"].get("air", [])
    risks = v["exposure"]
    common = set.intersection(*(set(risks[n]) for n in air)) if air else set()
    cuts = {
        s["threat"]: s["disjoint"]
        for s in result["scenarios"]
        if s["objective"] == "air"
    }
    swarm = [n for n in air if "swarm" in risks[n]]
    roles = {n: c["roles"] for n, c in result["cards"].items()}
    return {
        "deck": deck,
        "family": sorted(n for n in roles if "objective" in roles[n]),
        "roles": roles,
        "base_risks": {
            n: c["states"]["base"]["classification"]["risks"]
            for n, c in result["cards"].items()
        },
        "types": {n: c["facts"]["type"] for n, c in result["cards"].items()},
        "single_points": result["single_points"],
        "air_mitigations": {
            s["threat"]: [p["cards"] for p in s["mitigations"]]
            for s in result["scenarios"]
            if s["objective"] == "air" and s["threat"] != "unavailable"
        },
        "vector": v,
        "cuts": cuts,
        "flags": {
            "swarm": bool(swarm),
            "concentrated": any(
                "air" in v["concentration"][n] and len(v["concentration"][n]) >= 2
                for n in swarm
            ),
            "shared": cuts.get("shared_spell") == 0,
            "diverse": len(air) >= 2 and not common,
            "combined": cuts.get("simultaneous_defensive_failure") == 0,
            "spell_pair": sum("spell" in r for r in risks.values()) >= 2,
            "bait": "bait_window" in v["providers"],
        },
        "threats": {
            "arrows": "Arrows" in roles,
            "fire": "Fireball" in roles,
            "quake": "Earthquake" in roles,
            "flying": bool({"Balloon", "Lava Hound"} & roles.keys()),
        },
    }


def contrasts(a, b):
    x, z = a["flags"], b["threats"]
    air = a["vector"]["redundancy"].get("air", 0)
    return {
        h: f"{int(i)}{int(j)}"
        for h, ok, i, j in [
            ("H1", x["swarm"], x["concentrated"], z["arrows"]),
            ("H2", air >= 2, x["shared"], z["fire"]),
            ("H3", air >= 1, x["diverse"], z["flying"]),
            ("H5", x["combined"], z["arrows"], z["quake"]),
            ("H7", x["spell_pair"], x["bait"], z["arrows"]),
        ]
        if ok
    }


def evaluate(events, data, registration):
    rows, decks, rejects = [], {}, Counter()
    maxima = {c["name"]: c["maxLevel"] for c in data["catalog"]}
    for key, (time, league, arena, start, finished, sides) in events.items():
        try:
            if (
                len(sides) != 2
                or len({s for s, _, _ in sides}) != 2
                or len({t for _, _, t in sides if t}) != 2
            ):
                raise ValueError("participants")
            pair = []
            for (_, _, tag), cards in sorted(
                sides.items(), key=lambda item: item[0][2]
            ):
                cards = sorted(cards, key=lambda c: str(c[:3]))
                code = digest(encode([c[:3] for c in cards]))
                if code not in decks:
                    decks[code] = profile(cards, data)
                if any(not c[3] or not 1 <= c[3] <= maxima[c[1]] for c in cards):
                    raise ValueError("incomplete")
                pair.append(
                    {
                        "player": digest(tag.encode()),
                        "code": code,
                        "levels": {n: level - maxima[n] for _, n, _, level in cards},
                    }
                )
            if int(digest(key.encode())[:2], 16) % 2:
                pair.reverse()
            a, b = [decks[p["code"]] for p in pair]
            split = partition(time, registration["at"])
            if (
                split != "development"
                and partition(start, registration["at"]) == "development"
            ):
                split = "reserved"
            rows.append(
                {
                    "id": key,
                    "time": time,
                    "first_run": start,
                    "available": finished,
                    "league": league,
                    "arena": arena,
                    "patch": period(time[:10], registration["calendar"]),
                    "split": split,
                    "pair": pair,
                    "AB": contrasts(a, b),
                    "BA": contrasts(b, a),
                }
            )
        except ValueError as error:
            rejects[str(error)] += 1
    return {
        "rows": rows,
        "decks": {p["code"]: decks[p["code"]] for r in rows for p in r["pair"]},
        "excluded": rejects,
        "registration": registration,
    }


def diversity(players):
    counts = Counter(players)
    n = counts.total()
    return {
        "n": n,
        "distinct": len(counts),
        "max_share": max(counts.values(), default=0) / (n or 1),
        "effective": n * n / (sum(c * c for c in counts.values()) or 1),
    }


def coverage(snapshot):
    groups = defaultdict(list)
    for row in snapshot["rows"]:
        groups[row["split"] + "/" + row["patch"]].append(row)
    result = {}
    for key, rows in groups.items():
        sides = [p for r in rows for p in r["pair"]]
        profiles = [snapshot["decks"][p["code"]] for p in sides]
        cells = {}
        for h in ("H1", "H2", "H3", "H5", "H7"):
            cells[h] = {}
            for cell in ("00", "01", "10", "11"):
                pairs = [r["pair"] for r in rows if r["AB"].get(h) == cell]
                cells[h][cell] = dict(
                    diversity(a["player"] for a, b in pairs),
                    opponents=len({b["player"] for a, b in pairs}),
                )
        result[key] = {
            "events": len(rows),
            "pilots": diversity(p["player"] for p in sides),
            "missing_league": sum(r["league"] is None for r in rows),
            "compositions": len({tuple(p["deck"]["cards"]) for p in profiles}),
            "families": diversity(tuple(p["family"]) for p in profiles),
            "flags": Counter(k for p in profiles for k, v in p["flags"].items() if v),
            "contrasts": cells,
        }
    return {"excluded": snapshot["excluded"], "groups": result}


def audit_snapshot(snapshot, data):
    """Audit the archived vector against base facts, without relabeling it."""
    findings = Counter()
    facts = {
        c["name"]: engine.describe(data, c["name"], "base") for c in data["catalog"]
    }
    for profile in snapshot["decks"].values():
        v = profile["vector"]
        cards = profile["deck"]["cards"]
        for target in ("air", "ground"):
            expected = {
                n
                for n in cards
                if facts[n]["facts"]["type"] in ("building", "troop")
                and facts[n]["facts"]["targets"] in (target, "both")
            }
            found = set(v["providers"].get(target, []))
            findings["extra_" + target] += len(found - expected)
            findings["missing_" + target] += len(expected - found)
            findings["redundancy_mismatch"] += len(found) != v["redundancy"].get(
                target, 0
            )
        findings["missing_source"] += sum(not facts[n]["sources"] for n in cards)
        findings["unsupported_partner"] += sum(
            not options for options in v["support"].values()
        )
        findings["unknown_cost"] += v["total"] is None
        findings["nominal_air_shared_spell"] += (
            v["redundancy"].get("air", 0) >= 2 and profile["flags"]["shared"]
        )
        findings["special_without_gate"] += sum(
            not v["activation"][n] for n in profile["deck"]["forms"]
        )
    days = Counter()
    seen = set()
    for row in snapshot["rows"]:
        date = row["time"][:10]
        if (
            row["id"] in seen
            or period(date, snapshot["registration"]["calendar"]) != row["patch"]
        ):
            raise ValueError("Duplicate ID or calendar drift")
        seen.add(row["id"])
        days[date] += 1
    return {
        "configurations": len(snapshot["decks"]),
        "findings": findings,
        "events_by_day": days,
    }
