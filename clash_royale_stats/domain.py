import json
from datetime import UTC, datetime
from hashlib import sha256


def encode(value: object) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def digest(value: object) -> str:
    return sha256(encode(value).encode()).hexdigest()


def utc(value: str) -> str:
    return datetime.fromisoformat(value).astimezone(UTC).isoformat(timespec="microseconds")


def battle_id(battle: dict) -> str:
    teams = sorted(sorted(p["tag"] for p in battle[side]) for side in ("team", "opponent"))
    return digest([utc(battle["battleTime"]), battle["gameMode"]["id"], teams])


def variant(card: dict) -> str:
    level = card.get("evolutionLevel")
    if level in (None, 0):
        return "base"
    icons = card.get("iconUrls", {})
    if level == 1 and icons.get("evolutionMedium"):
        return "evolution"
    if level == 2 and icons.get("heroMedium"):
        return "hero"
    return f"unknown-{level}"


def signatures(player: dict) -> tuple[str, str]:
    cards = player.get("cards") or []
    composition = digest(sorted(c["id"] for c in cards))[:20]
    slots = sorted((c["id"], variant(c), c.get("rarity") == "champion") for c in cards)
    towers = sorted(c["id"] for c in player.get("supportCards") or [])
    return composition, digest([slots, towers])[:20]
