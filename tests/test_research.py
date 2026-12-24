from copy import deepcopy

from clash_royale_stats.domain import battle_id
from research.audit import deck_stats, eligible, fingerprint


def test_swapped_views_and_composition_counts():
    cards = [dict(name=str(i), id=i, level=2, maxLevel=5) for i in range(8)]
    battle = dict(battleTime="20261201T120000.000Z", gameMode={"id": 3},
                  deckSelection="collection", team=[dict(tag="#A", cards=cards, crowns=2)],
                  opponent=[dict(tag="#B", cards=cards[::-1], crowns=1)])
    mirror = deepcopy(battle)
    mirror["team"], mirror["opponent"] = mirror["opponent"], mirror["team"]
    assert battle_id(battle) == battle_id(mirror)
    assert fingerprint(battle) == fingerprint(mirror)
    assert eligible(battle)
    stats = deck_stats([battle])
    assert stats["mirrors"] == stats["compositions"] == 1
    assert stats["decks"][0]["n"] == 2
    assert stats["decks"][0]["wins"] == 1
    mirror["team"][0]["crowns"] = 3
    assert fingerprint(battle) != fingerprint(mirror)
    mirror["team"].append(mirror["team"][0])
    assert not eligible(mirror)
    assert not eligible(dict(battle, deckSelection="draft"))
