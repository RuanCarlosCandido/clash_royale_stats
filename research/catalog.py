"""Project a private official /cards capture onto public metadata only."""

import json
import sys
from pathlib import Path


def inventory(response: dict) -> list[dict]:
    rows = []
    for field, kind in (("items", "main"), ("supportItems", "tower")):
        for card in response[field]:
            row = {
                k: card[k]
                for k in ("id", "name", "rarity", "maxLevel", "maxEvolutionLevel", "elixirCost")
                if k in card
            }
            row["slot"] = kind
            row["assets"] = sorted(card["iconUrls"])
            rows.append(row)
    return sorted(rows, key=lambda r: r["id"])


if __name__ == "__main__":
    print(json.dumps(inventory(json.loads(Path(sys.argv[1]).read_text())), indent=2))
