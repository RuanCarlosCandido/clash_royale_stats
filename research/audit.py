"""Offline audit. Only non-identifying aggregate counts leave the raw directory."""
import json
import sqlite3
import zlib
from collections import Counter, defaultdict
from datetime import datetime
from statistics import median
from urllib.parse import unquote

from clash_royale_stats.domain import battle_id, encode, signatures, utc, variant
from .collect import ROOT, read
from .sample import roster
from .recheck import FOLLOW_UP

SIDES = ("team", "opponent")


def mode(b: dict) -> str:
    return f"{b['type']}/{b['gameMode']['name']}/{b['gameMode']['id']}"


def fingerprint(b: dict) -> list:
    return sorted((p["tag"], p.get("crowns"), signatures(p))
                  for side in SIDES for p in b[side])


def eligible(b: dict) -> bool:
    return (b.get("deckSelection") == "collection" and
            all(len(b[s]) == 1 and len(b[s][0].get("cards") or []) == 8
                and b[s][0].get("crowns") is not None for s in SIDES))


def deck_stats(games: list[dict]) -> dict:
    decks, configs, cards, levels, variants, specials = (Counter() for _ in range(6))
    labels, wins, pilots = {}, Counter(), defaultdict(set)
    coverage, level_pairs, pairings = Counter(), Counter(), Counter()
    draws = 0
    mirrors = 0
    for b in games:
        a, z = (b[s][0] for s in SIDES)
        pairings[tuple(sorted((a["tag"],z["tag"])))] += 1
        draws += a["crowns"] == z["crowns"]
        mirrors += signatures(a)[0] == signatures(z)[0]
        for p, rival in ((a, z), (z, a)):
            key, config = signatures(p)
            decks[key] += 1
            configs[config] += 1
            pilots[key].add(p["tag"])
            labels[key] = sorted(c["name"] for c in p["cards"])
            wins[key] += p["crowns"] > rival["crowns"]
            for field in ("elixirLeaked", "startingTrophies", "globalRank", "trophyChange",
                          "kingTowerHitPoints", "princessTowersHitPoints", "supportCards"):
                coverage[field] += p.get(field) is not None
            for c in p["cards"]:
                cards[c["name"]] += 1
                level_pairs[f"{c.get('level')}/{c.get('maxLevel')}"] += 1
                levels[str(c.get("level"))] += 1
                form = variant(c)
                variants[form] += 1
                if form != "base":
                    specials[f"{form}/{c['name']}"] += 1
    frequency = [dict(cards=labels[k], n=n, wins=wins[k], pilots=len(pilots[k]))
                 for k, n in decks.most_common()]
    histogram = Counter()
    for k, n in decks.items():
        rate = wins[k] / n
        band = ("0" if rate == 0 else "100" if rate == 1 else
                "(0,40)" if rate < .4 else "[40,60]" if rate <= .6 else "(60,100)")
        histogram[band] += 1
    return dict(draws=draws, win_bands=histogram, level_pairs=level_pairs,
                pairs=len(pairings), repeated_pairs=sum(n>1 for n in pairings.values()),
                games=len(games), sides=2*len(games), compositions=len(decks),
                configurations=len(configs), mirrors=mirrors, levels=levels,
                fields=coverage, variants=variants, specials=dict(specials.most_common()),
                cards=dict(cards.most_common()), decks=frequency,
                frequency=Counter(decks.values()), config_frequency=Counter(configs.values()),
                pilots=Counter(map(len, pilots.values())),
                rates=Counter(f"{wins[k]}/{n}" for k, n in decks.items()),
                extremes=sum(wins[k] in (0, n) for k, n in decks.items()),
                at_least_10=sum(n >= 10 for n in decks.values()),
                at_least_10_three_pilots=sum(n >= 10 and len(pilots[k]) >= 3 for k,n in decks.items()))


def footprint(games: list[dict]) -> int:
    # Capacity experiment only. Never connects to any persistent database.
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE events(id TEXT PRIMARY KEY, time TEXT, mode INTEGER, payload BLOB)")
    db.execute("CREATE INDEX by_time ON events(time)")
    db.executemany("INSERT INTO events VALUES(?,?,?,?)",
                   ((battle_id(b), b["battleTime"], b["gameMode"]["id"],
                     zlib.compress(encode(b).encode())) for b in games))
    size = db.execute("SELECT page_count * page_size FROM pragma_page_count, pragma_page_size").fetchone()[0]
    db.close()
    return size


def audit() -> dict:
    records = {f.name.split('.')[0]: read(f.name.split('.')[0]) for f in sorted(ROOT.glob("*.json.gz"))}
    repeats = {}
    for i in FOLLOW_UP:
        if f"repeat{i:02}" in records:
            later = records.pop(f"repeat{i:02}")
            first = records[f"log{i:02}"]
            if first["path"] != later["path"]:
                raise ValueError("Mismatched repeat")
            a, b = ({battle_id(x) for x in r["body"]} for r in (first, later))
            repeats[i] = dict(overlap=len(a & b), added=len(b-a), lost=len(a-b),
                              minutes=(datetime.fromisoformat(later["at"]) -
                                       datetime.fromisoformat(first["at"])).total_seconds()/60,
                              seconds=later["elapsed"], bytes=later["bytes"], status=later["status"])
    logs = [r for k,r in records.items() if k.startswith("log")]
    if not logs or len(logs) > 50 or any(not isinstance(r["body"], list) for r in logs):
        raise ValueError("Check sample and response status before analysis")
    if len({r["path"] for r in logs}) != len(logs):
        raise ValueError("Repeated owner")
    players = roster()
    groups, buckets, sources = defaultdict(list), defaultdict(list), defaultdict(set)
    ages, unique_day, primary_day = [], set(), set()
    primary_keys, owners = set(), set()
    absent, invalid = 0, 0
    for r in logs:
        tag = unquote(r["path"].split("/")[2])
        group = players.get(tag, "rivals")
        groups[group].append(r["body"])
        times = []
        for b in r["body"]:
            try:
                key = battle_id(b)
            except (KeyError, TypeError, ValueError):
                invalid += 1
                continue
            absent += tag not in [p["tag"] for p in b["team"]]
            if tag in players:
                primary_keys.add(key)
            owners.update(p["tag"] for side in SIDES for p in b[side])
            buckets[key].append(b)
            sources[key].add(tag)
            age = (datetime.fromisoformat(r["at"])-datetime.fromisoformat(utc(b["battleTime"]))).total_seconds()/3600
            times.append(age)
            if 0 <= age <= 24:
                unique_day.add(key)
                if tag in players:
                    primary_day.add(key)
        ages.append(times)
    games = [v[0] for v in buckets.values()]
    conflicts = sum(any(fingerprint(b) != fingerprint(v[0]) for b in v[1:]) for v in buckets.values())
    reversed_sides = sum(any({p['tag'] for p in b['team']} == {p['tag'] for p in v[0]['opponent']}
                             for b in v[1:]) for v in buckets.values())
    subsets = defaultdict(list)
    for b in games:
        if eligible(b):
            subsets[mode(b)].append(b)
    # Fixed sensitivity slice for the December 2026 pilot only.
    ranked = [b for b in games if eligible(b) and b["type"] == "pathOfLegend"
              and b.get("leagueNumber") == 7 and "20261217" <= b["battleTime"][:8] <= "20261224"]
    return dict(
        ranked_dec17_24_league7=deck_stats(ranked),
        repeats=repeats, requests=len(records), status=Counter(r["status"] for r in records.values()),
        rate_headers=sum(any("rate" in k.lower() for k in r["headers"]) for r in records.values()),
        first=min(r["at"] for r in records.values()), last=max(r["at"] for r in records.values()),
        request_seconds=sum(r["elapsed"] for r in records.values()),
        total_bytes=sum(r["bytes"] for r in records.values()),
        disk_bytes=sum((ROOT/f"{k}.json.gz").stat().st_size for k in records),
        log_seconds=sum(r["elapsed"] for r in logs), median_seconds=median(r["elapsed"] for r in logs),
        log_bytes=sum(r["bytes"] for r in logs), sqlite_bytes=footprint(games),
        groups={k:dict(n=len(g), raw=sum(map(len,g)), modes=Counter(b["type"] for l in g for b in l))
                for k,g in groups.items()},
        logs=len(logs), lengths=Counter(len(r["body"]) for r in logs),
        raw=sum(len(r["body"]) for r in logs), unique=len(games), invalid=invalid, owner_absent=absent,
        multiplicity=Counter(map(len,buckets.values())), distinct_sources=Counter(map(len,sources.values())),
        reversed_sides=reversed_sides, conflicts=conflicts,
        oldest=min(b["battleTime"] for b in games), newest=max(b["battleTime"] for b in games),
        median_oldest_hours=median(max(t) for t in ages if t),
        windows={h:dict(raw=sum(sum(0 <= a <= h for a in t) for t in ages),
                        possibly_truncated=sum(bool(t) and max(t)<h for t in ages),
                        short_dense=sum(len(t)>=30 and max(t)<h for t in ages)) for h in (1,3,6,12,24)},
        primary_unique=len(primary_keys), primary_day=len(primary_day),
        primary_day_ranked=sum(buckets[k][0]["type"]=="pathOfLegend" for k in primary_day),
        primary_day_eligible=sum(eligible(buckets[k][0]) for k in primary_day),
        primary_players=len(players), participant_tags=len(owners),
        day_ranked=sum(buckets[k][0]["type"]=="pathOfLegend" for k in unique_day),
        day_eligible=sum(eligible(buckets[k][0]) for k in unique_day),
        daily=Counter(b["battleTime"][:8] for b in games),
        unique_day=len(unique_day), modes=Counter(map(mode,games)),
        selections=Counter(b.get("deckSelection") for b in games),
        shapes=Counter(str(tuple(len(b[s]) for s in SIDES)) for b in games),
        fields=Counter(k for b in games for k in b),
        ranked_leagues=Counter(b.get("leagueNumber") for b in games if b["type"]=="pathOfLegend"),
        all_structural=deck_stats([b for b in games if eligible(b)]),
        by_mode={k:deck_stats(v) for k,v in subsets.items()})


if __name__ == "__main__":
    result = audit()
    if result["logs"] < result["primary_players"]:
        raise SystemExit("Incomplete primary sample")
    (ROOT/"audit.json").write_text(json.dumps(result, indent=2, ensure_ascii=False))
    print(f"{result['logs']} logs, {result['raw']} observations, {result['unique']} events")
    print(ROOT/"audit.json")
