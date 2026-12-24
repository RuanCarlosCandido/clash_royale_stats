import csv
import json
import sys

TITLES = {"summary": "Summary", "mode": "Modes", "deck": "Compositions",
          "config": "Configurations", "card": "Opponent cards", "pair": "Opponent pairs",
          "experiments": "Experiments", "battles": "Battle references"}


def cell(value: object) -> str:
    if isinstance(value, list):
        value = ", ".join(x if isinstance(x, str) else json.dumps(x, ensure_ascii=False) for x in value)
    return str(value if value is not None else "-").replace("|", "\\|").replace("\n", " ")


def markdown(data: dict, sections: list[str]) -> None:
    print("# Battle report\n")
    print(f"{data['first']} to {data['last']} · n={data['summary']['n']} · matchup minimum={data['minimum']}\n")
    filters = ", ".join(f"{k}={v}" for k, v in data["filters"].items() if v)
    if filters:
        print(f"Filters: {filters}\n")
    print(data["limits"])
    for key in sections:
        print(f"\n## {TITLES[key]}\n")
        rows = [data[key]] if key == "summary" else data[key]
        if not rows:
            print("No matching records.")
            continue
        fields = [f for f in rows[0] if f not in ("seat", "opponent_cards", "team_cards")]
        if key in ("card", "pair", "deck", "config", "mode"):
            fields = [key, "n", "wins", "losses", "draws", "unknown", "win_pct"]
            if key in ("card", "pair"):
                fields += ["frequency_pct", "share_of_losses_pct"]
            elif key in ("deck", "config"):
                fields += ["avg_cost", "cost_n", "avg_leaked", "leaked_n", "avg_opponent_leaked",
                           "opponent_leaked_n", "win_margin", "loss_margin"]
                fields += ["cards"] if key == "deck" else ["deck", "equipped"]
        print("| " + " | ".join(fields) + " |")
        print("|" + "---|"*len(fields))
        for row in rows:
            print("| " + " | ".join(cell(row[f]) for f in fields) + " |")


def write_csv(games: list[dict]) -> None:
    writer = csv.writer(sys.stdout)
    writer.writerow(games[0] if games else ["id"])
    for game in games:
        writer.writerow(json.dumps(v, ensure_ascii=False) if isinstance(v, list) else v
                        for v in game.values())
