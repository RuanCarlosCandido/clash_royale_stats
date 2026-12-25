import sqlite3
from itertools import product

import pytest

from clash_royale_stats import generation as g

SPEC = g.read("experiments/minion-horde.json")
P7 = g.read("experiments/P7.json")


@pytest.fixture(scope="module")
def data():
    return g.engine.load()


def test_offline_replay(data, monkeypatch):
    monkeypatch.setattr(sqlite3, "connect", lambda *a, **kw: pytest.fail("database access"))
    space = g.Space(dict(SPEC, budget=35, excluded_cards=["Knight"]), data)
    for method in ["random", "beam"]:
        stats, front = g.search(space, method)
        assert stats["evaluated"] == 35 == stats["attempts"]-stats["hits"]-stats["rejected"]
        assert front == g.search(space, method)[1]
        for row in front:
            deck = row["deck"]
            g.engine.check(deck, data)
            assert deck["forms"]["Minion Horde"] == "evolution"
            assert row["average"] <= 4 and "Knight" not in deck["cards"]
            assert not any(g.dominates(r["axes"], row["axes"]) for r in front)


def test_cache_and_identity(data):
    spec = dict(SPEC, required_cards=P7["cards"], budget=2,
                required_forms=[dict(card=n, form=P7["forms"].get(n,"base")) for n in P7["cards"]])
    space = g.Space(spec, data)
    assert space.size() == 1
    stats, rows = g.search(space, "random")
    assert stats["evaluated"] == 1 and stats["hits"] == 199
    assert g.signature(rows[0]["deck"]) == g.signature(P7)
    assert g.signature(P7) != g.signature(dict(P7, forms={}))


def test_count_vs_frozen_slots(data):
    cards = P7["cards"][:6] + ["Archer Queen", "Monk"]
    space = g.Space(dict(SPEC, required_cards=cards, max_average=6), data)
    count = 0
    for forms in product(*(space.catalog[n]["forms"] for n in cards)):
        deck = dict(space.context, cards=cards, forms=dict(zip(cards, forms)))
        if deck["forms"]["Minion Horde"] != "evolution":
            continue
        try:
            g.engine.check(deck, data)
        except ValueError:
            assert not space.legal(deck)
        else:
            assert space.legal(deck)
            count += 1
    assert space.size() == count > 0


def test_refinement(data):
    space = g.Space(dict(SPEC, budget=18, max_changes=1), data, P7)
    out = g.run(space, ["random","beam"])
    for c in out["candidates"]:
        assert len(set(g.signature(c["deck"])) - set(g.signature(P7))) == 1
    assert "Saem" in g.markdown(out)


@pytest.mark.parametrize("change", [dict(excluded_cards=["Minion Horde"]), dict(max_average=3),
                                    dict(slot_limits={"hero":0}), dict(mode="other"), dict(budget=0)])
def test_invalid_start(change, data):
    with pytest.raises(ValueError):
        g.Space({**SPEC, **change}, data, P7)


def test_partial_order():
    assert g.dominates({"risk":2}, {"risk":1})
    assert not g.dominates({"risk":2}, {})
    assert not g.dominates({"risk":2, "air":1}, {"risk":1, "air":2})


@pytest.mark.parametrize("name", ["new", "P7", "P8"])
def test_artifacts(name, data):
    out = g.read(f"reports/phase7a-{name}.json")
    assert out["digest"] == g.engine.digest() == (g.engine.ROOT/"v1.sha256").read_text().strip()
    for r in out["candidates"]:
        current = g.summarize(g.engine.analyze(r["deck"], data), set(SPEC["reserve"]))
        assert all(current[k] == r[k] for k in current)
