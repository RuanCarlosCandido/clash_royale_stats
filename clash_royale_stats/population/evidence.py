"""Coverage by composition and strictly contextual configuration summaries."""

from argparse import Namespace
from collections import Counter, defaultdict
from collections.abc import Iterator
from itertools import groupby
from math import sqrt

from ..store import DB

TIERS = ((10, 3), (30, 5), (100, 10), (300, 20))


def period(day: str, cfg: dict) -> tuple[str, str | None]:
    for item in cfg.get("patch", []):
        if item["start"] <= day < item["end"]:
            return item["name"], item["source"]
    return "unknown", None


def context_period(day: str, cfg: dict) -> str:
    patch = period(day, cfg)[0]
    return patch if patch != "unknown" else f"unknown/{day}"


def competitive_group(kind: str, mode: str, league: int | None, floor: int | None) -> str:
    """Match-level descriptors, not latent skill assignments."""
    if kind == "pathOfLegend" and league is not None:
        return f"league-{league}"
    if mode == "Ladder" and floor is not None:
        low = (floor // 2000) * 2000
        return f"trophies-{low}-{low + 1999}"
    return "unclassified"


def wilson(wins: int, n: int) -> list[float]:
    """Descriptive iid reference interval only."""
    z = 1.95996398454
    p = wins / n
    center = p + z * z / (2 * n)
    spread = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [
        max(0, (center - spread) / (1 + z * z / n)),
        min(1, (center + spread) / (1 + z * z / n)),
    ]


def concentration(counts: Counter) -> dict:
    n = counts.total()
    hhi = sum((v / n) ** 2 for v in counts.values())
    return {
        "pilots": len(counts),
        "pilot_appearances": sorted(counts.values(), reverse=True),
        "dominant_share": max(counts.values()) / n,
        "hhi": hhi,
        "effective_pilots": 1 / hhi,
    }


def tiers(games: int, pilots: int) -> list[str]:
    return [f"{g}/{p}" for g, p in TIERS if games >= g and pilots >= p]


def evidence(db: DB, a: Namespace, cfg: dict) -> Iterator[dict]:
    # Filter capture provenance before deduplication. A pilot counts as direct
    # only when the selected observations include their own battle log.
    panels = ("fixed", "rotating") if a.panel == "population" else (a.panel,)
    params = [*panels, a.start or "", a.end or "Z"]
    conditions = ["c.panel IN (" + ",".join("?" for _ in panels) + ")", "b.time>=?", "b.time<?"]
    for field, value in (
        ("b.type", a.type),
        ("b.mode", a.mode),
        ("b.league", a.league),
        ("c.run", a.run),
    ):
        if value is not None:
            conditions.append(field + "=?")
            params.append(value)
    sql = (
        """SELECT DISTINCT b.id,b.time,b.mode_id,b.mode,b.type,b.league,
        c.panel,c.method,c.owner FROM observations o JOIN captures c ON o.capture=c.id
        JOIN battles b ON o.battle=b.id JOIN event e ON e.battle=b.id
        WHERE e.quality='eligible' AND e.conflict=0 AND """
        + " AND ".join(conditions)
        + " ORDER BY b.id"
    )
    for key, group in groupby(db.execute(sql, params), key=lambda r: r["id"]):
        observed = list(group)
        b = observed[0]
        patch, source = period(b["time"][:10], cfg)
        if a.patch and patch != a.patch:
            continue
        players = list(
            db.execute("SELECT * FROM participants WHERE battle=? ORDER BY side", (key,))
        )
        values = [p["trophies"] for p in players]
        group_name = competitive_group(
            b["type"], b["mode"], b["league"], None if None in values else min(values)
        )
        if a.group and group_name != a.group:
            continue
        owners = {r["owner"] for r in observed}
        for p, other in (players, players[::-1]):
            if a.deck and p["deck"] != a.deck or a.config and p["config"] != a.config:
                continue
            if a.direct and p["tag"] not in owners:
                continue
            cards = list(
                db.execute(
                    """SELECT card,name,level,tower,rarity,variant FROM played
                                     WHERE battle=? AND side=? ORDER BY tower,card""",
                    (key, p["side"]),
                )
            )
            if a.card and not any(
                c["name"].casefold() == a.card.casefold() and (not a.form or c["variant"] == a.form)
                for c in cards
            ):
                continue
            yield {
                "group": group_name,
                "id": key,
                "time": b["time"],
                "mode": b["mode"],
                "mode_id": b["mode_id"],
                "type": b["type"],
                "league": b["league"],
                "patch": patch,
                "patch_source": source,
                "period": context_period(b["time"][:10], cfg),
                "deck": p["deck"],
                "config": p["config"],
                "pilot": p["tag"],
                "rival": other["tag"],
                "direct": p["tag"] in owners,
                "cards": cards,
                "trophies": p["trophies"],
                "panels": sorted({r["panel"] for r in observed}),
                "methods": sorted({r["method"] for r in observed}),
                "win": p["crowns"] > other["crowns"],
                "draw": p["crowns"] == other["crowns"],
            }


class Group:
    def __init__(self, row: dict, by_config: bool) -> None:
        self.meta = {
            k: row[k]
            for k in (
                "deck",
                "type",
                "mode",
                "mode_id",
                "league",
                "group",
                "patch",
                "period",
                "patch_source",
            )
        }
        if by_config:
            self.meta["config"] = row["config"]
        self.meta["cards"] = [
            {
                "id": c["card"],
                "name": c["name"],
                "champion": c["rarity"] == "champion",
                "form": c["variant"] if by_config else "grouped",
                "tower": bool(c["tower"]),
            }
            for c in row["cards"]
            if by_config or not c["tower"]
        ]
        self.first = self.last = row["time"]
        self.pilots, self.wins, self.opponents = Counter(), Counter(), Counter()
        self.panels, self.methods, self.levels, self.configs = (
            Counter(),
            Counter(),
            Counter(),
            Counter(),
        )
        self.events, self.days = set(), set()
        self.direct = self.draws = 0
        self.trophies = []

    def add(self, r: dict) -> None:
        if r["trophies"] is not None:
            self.trophies.append(r["trophies"])
        self.events.add(r["id"])
        self.days.add(r["time"][:10])
        self.first, self.last = min(self.first, r["time"]), max(self.last, r["time"])
        self.pilots[r["pilot"]] += 1
        self.opponents[r["rival"]] += 1
        self.wins[r["pilot"]] += int(r["win"])
        self.draws += int(r["draw"])
        self.direct += int(r["direct"])
        self.panels.update(r["panels"])
        self.methods.update(r["methods"])
        self.levels.update(str(c["level"]) for c in r["cards"] if not c["tower"])
        self.configs[r["config"]] += 1

    def summary(self) -> dict:
        n, w = self.pilots.total(), self.wins.total()
        leave = [(w - self.wins[p]) / (n - v) for p, v in self.pilots.items() if v < n]
        return dict(
            **self.meta,
            games=len(self.events),
            appearances=n,
            days=len(self.days),
            first=self.first,
            last=self.last,
            opponents=len(self.opponents),
            dominant_opponent_share=max(self.opponents.values()) / n,
            **concentration(self.pilots),
            wins=w,
            draws=self.draws,
            losses=n - w - self.draws,
            win_rate=w / n,
            wilson95_iid=wilson(w, n),
            leave_one_pilot_out=[min(leave), max(leave)] if leave else None,
            panels=self.panels,
            methods=self.methods,
            direct=self.direct,
            incidental=n - self.direct,
            observed_starting_range=[min(self.trophies), max(self.trophies)]
            if self.trophies
            else None,
            raw_levels=self.levels,
            configurations=self.configs,
            coverage=tiers(len(self.events), len(self.pilots)),
            flags=[
                name
                for name, flag in (
                    ("unknown_patch", self.meta["patch"] == "unknown"),
                    ("single_pilot", len(self.pilots) == 1),
                    ("single_day", len(self.days) == 1),
                    ("dominant_pilot", max(self.pilots.values()) > n / 2),
                    ("mirrors", len(self.events) < n),
                    (
                        "unknown_form",
                        any(c["form"].startswith("unknown") for c in self.meta["cards"]),
                    ),
                )
                if flag
            ],
        )


def summarize(db: DB, a: Namespace, cfg: dict) -> dict:
    by_config = a.task == "benchmark" or a.by_config
    groups = {}
    diversity = defaultdict(set)
    for r in evidence(db, a, cfg):
        key = (
            r["config"] if by_config else r["deck"],
            r["mode_id"],
            r["type"],
            r["league"],
            r["group"],
            r["period"],
        )
        if key not in groups:
            groups[key] = Group(r, by_config)
        groups[key].add(r)
        diversity[r["deck"]].add((r["type"], r["mode_id"]))
    rows = [
        dict(g.summary(), composition_mode_count=len(diversity[g.meta["deck"]]))
        for g in groups.values()
        if len(g.events) >= a.min_games and len(g.pilots) >= a.min_pilots
    ]
    rows.sort(key=lambda r: (-r["games"], r["deck"]))
    result = {
        "filters": vars(a),
        "unit": "configuration" if by_config else "composition",
        "contexts": len(rows),
        "compositions": len({r["deck"] for r in rows}),
        "thresholds": {
            f"{g}/{p}": sum(r["games"] >= g and r["pilots"] >= p for r in rows) for g, p in TIERS
        },
        "warning": "Descriptive only. Wilson assumes independent appearances. Pilot diversity is not match ESS.",
    }
    if a.task == "coverage":
        result["by_context"] = dict(
            Counter(
                f"{r['type']}/{r['mode']}/{r['group']}/{r['league']}/{r['period']}" for r in rows
            )
        )
    else:
        result["records"] = rows
    return result


def split_audit(db: DB, a: Namespace, cfg: dict) -> dict:
    """Measure contamination under two forward time boundaries, without labels."""
    from itertools import combinations

    blocks = [{} for _ in range(3)]
    for r in evidence(db, a, cfg):
        part = int(r["time"] >= a.calibration) + int(r["time"] >= a.validation)
        players, decks, families = blocks[part].setdefault(r["id"], (set(), set(), set()))
        players.update((r["pilot"], r["rival"]))
        decks.add(r["deck"])
        ids = sorted(c["card"] for c in r["cards"] if not c["tower"])
        families.update(combinations(ids, 7))
    seen_players, seen_decks, seen_families = set(), set(), set()
    result = {}
    for name, block in zip(("development", "calibration", "validation"), blocks):
        counts = Counter(
            games=len(block),
            recurring_players=0,
            exact_composition=0,
            seven_card_overlap=0,
            retained_strict=0,
        )
        for players, decks, families in block.values():
            recurring = not seen_players.isdisjoint(players)
            overlap = not seen_families.isdisjoint(families)
            counts["recurring_players"] += recurring
            counts["exact_composition"] += not seen_decks.isdisjoint(decks)
            counts["seven_card_overlap"] += overlap
            counts["retained_strict"] += not recurring and not overlap
        result[name] = counts
        for players, decks, families in block.values():
            seen_players.update(players)
            seen_decks.update(decks)
            seen_families.update(families)
    return {
        "filters": vars(a),
        "blocks": result,
        "warning": "Diagnostic only. Overlap checks both players and either deck against all earlier blocks.",
    }
