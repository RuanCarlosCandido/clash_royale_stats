from collections import Counter, defaultdict
from itertools import combinations
from statistics import mean
from typing import Iterable

from .store import DB

LIMITS = ("Descriptive associations only. Small groups are unstable. Modes, opponents and "
          "player decisions may confound results. The rolling log can miss battles. "
          "No play order, ability use or card damage is observed. Variants are inferred. "
          "Unknown costs are excluded at deck level. Rates use known outcomes, including draws.")


def average(values: Iterable) -> float | None:
    known = [v for v in values if v is not None]
    return round(mean(known), 3) if known else None


def load(db: DB, start: str = "", end: str = "Z", mode: str | None = None,
         deck: str | None = None, config: str | None = None) -> list[dict]:
    rows = db.execute("""
        SELECT b.id,time,mode,event,result,p.deck,p.config,p.seat,p.crowns,p.leaked
        FROM battles b JOIN participants p ON b.id=p.battle
        WHERE side='team' AND tag=(SELECT tag FROM profiles LIMIT 1)
          AND time>=? AND time<? AND mode=coalesce(?,mode)
          AND deck=coalesce(?,deck) AND config=coalesce(?,config)
        ORDER BY time DESC,b.id""", (start, end, mode, deck, config))
    games = []
    for row in rows:
        game = dict(row)
        key = row["id"]
        rivals = db.execute("SELECT crowns, leaked FROM participants WHERE battle=? AND side='opponent' ORDER BY seat",
                            (key,)).fetchall()
        game["opponent_crowns"] = rivals[0]["crowns"]
        game["opponent_leaked"] = average(r["leaked"] for r in rivals)
        costs = []
        for side in ("team", "opponent"):
            cards = db.execute("""SELECT * FROM played WHERE battle=? AND side=?
                                 AND (side='opponent' OR seat=?) ORDER BY seat,tower,slot""",
                               (key, side, row["seat"]))
            names, labels = [], []
            for c in cards:
                flags = [c["variant"]] if c["variant"] != "base" else []
                if c["rarity"] == "champion":
                    flags.append("champion")
                if c["tower"]:
                    flags.append("tower")
                else:
                    names.append(c["name"])
                    if side == "team":
                        costs.append(c["cost"])
                labels.append(c["name"] + "".join(f" [{f}]" for f in flags))
            game[side] = labels
            game[side + "_cards"] = sorted(set(names))
        game["cost"] = average(costs) if None not in costs else None
        game["notes"] = [dict(n) for n in db.execute(
            "SELECT category,note,created FROM notes WHERE battle=?", (key,))]
        games.append(game)
    return games


def stats(games: list[dict]) -> dict:
    counts = Counter(g["result"] for g in games)
    known = len(games) - counts[None]
    result = dict(n=len(games), wins=counts["win"], losses=counts["loss"], draws=counts["draw"],
                  unknown=counts[None], win_pct=round(100*counts["win"]/known, 2) if known else None)
    for field in ("cost", "leaked", "opponent_leaked"):
        result["avg_" + field] = average(g[field] for g in games)
        result[field + "_n"] = sum(g[field] is not None for g in games)
    for outcome in ("win", "loss"):
        result[outcome + "_margin"] = average(abs(g["crowns"] - g["opponent_crowns"])
                                              for g in games if g["result"] == outcome)
    return result


def report(db: DB, games: list[dict], minimum: int) -> dict:
    groups = {k: defaultdict(list) for k in ("mode", "deck", "config", "card", "pair")}
    for g in games:
        for k in ("mode", "deck", "config"):
            groups[k][g[k]].append(g)
        for name in g["opponent_cards"]:
            groups["card"][name].append(g)
        for pair in combinations(g["opponent_cards"], 2):
            groups["pair"][" + ".join(pair)].append(g)
    dates = [g["time"] for g in games]
    data = dict(first=min(dates, default=None), last=max(dates, default=None),
                minimum=minimum, limits=LIMITS, summary=stats(games))
    for key, buckets in groups.items():
        data[key] = []
        for label, sample in sorted(buckets.items(), key=lambda item: (-len(item[1]), item[0])):
            if key in ("card", "pair") and len(sample) < minimum:
                continue
            row = {key: label, **stats(sample)}
            if key == "deck":
                row["cards"] = sample[0]["team_cards"]
            if key == "config":
                row.update(deck=sample[0]["deck"], equipped=sample[0]["team"])
            if key in ("card", "pair"):
                row["frequency_pct"] = round(100*len(sample)/len(games), 2)
                losses = data["summary"]["losses"]
                row["share_of_losses_pct"] = round(100*row["losses"]/losses, 2) if losses else None
            data[key].append(row)
    data["experiments"] = [dict(e) for e in db.execute("SELECT * FROM experiments")
                           if any(matches(g, e) for g in games)]
    data["battles"] = games
    return data


def matches(game: dict, experiment: dict) -> bool:
    return (experiment["start"] <= game["time"] < experiment["end"]
            and all(not experiment[k] or experiment[k] == game[k] for k in ("deck", "config")))
