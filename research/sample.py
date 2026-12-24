"""Bounded discovery, with an explicit mirrored-battle stratum."""
import os
from urllib.parse import quote

from .collect import fetch, read


def items(label: str) -> list[dict]:
    return (read(label)["body"] or {}).get("items", [])


def roster() -> dict[str, str]:
    players = {}
    for key in ("pol", "regional", "previous", "members_a", "members_b"):
        for x in items(key):
            players.setdefault(x["tag"], key)
    return players


def sample() -> None:
    for key, label, n in (("clans", "members_a", 8), ("alternate", "members_b", 14)):
        clan = min(items(key), key=lambda x: x["clanScore"])
        fetch(label, "/clans/" + quote(clan["tag"]) + f"/members?limit={n}")
    players = roster()
    if not 1 <= len(players) <= 40:
        raise SystemExit("Unexpected roster, no logs requested")
    for i, tag in enumerate(players):
        path = "/players/" + quote(tag)
        if players[tag] not in list(players.values())[:i]:
            fetch(f"profile{i:02}", path)
        fetch(f"log{i:02}", path + "/battlelog")
    # At most two opponents per stratum, one per distinct source.
    seen = set(players)
    for group in dict.fromkeys(players.values()):
        count = 0
        for i, source in enumerate(players.values()):
            if source != group or count >= 2 or len(seen) >= 50:
                continue
            for battle in read(f"log{i:02}")["body"] or []:
                rivals = battle.get("opponent") or []
                if len(rivals) != 1 or len(battle.get("team") or []) != 1:
                    continue
                tag = rivals[0].get("tag")
                if tag and tag not in seen and tag.startswith("#"):
                    fetch(f"log{len(seen):02}", "/players/" + quote(tag) + "/battlelog")
                    seen.add(tag)
                    count += 1
                    break
    print("Sample size", len(seen))


if __name__ == "__main__":
    os.umask(0o077)
    sample()
