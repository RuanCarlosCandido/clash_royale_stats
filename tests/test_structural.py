import json
import random
import sqlite3

import pytest

from clash_royale_stats import knowledge as kb
from clash_royale_stats import structural as model
from clash_royale_stats.structural import cli


@pytest.fixture(scope="module")
def data():
    return model.load()


@pytest.fixture
def deck():
    return dict(cards=["Minion Horde", "Tesla", "Knight", "Skeleton Barrel", "Miner",
                       "Fireball", "The Log", "Skeletons"], tower="Tower Princess",
                mode="standard_deck", release=model.RELEASE)


def failure(result, threat, cap):
    return next(f for f in result["scenarios"] if (f["threat"], f["objective"]) == (threat, cap))


def test_all_states_and_order(data, deck):
    for c in kb.inventory(data):
        for form in c["forms"]:
            card = model.describe(data, c["name"], form)
            routes, edges, _ = model.capabilities({c["name"]: card})
            assert card["sources"] and (routes or edges == {c["name"]: []})
            for cap, paths in routes.items():
                if cap.startswith("evolution:"):
                    assert all(any(g.startswith("cycle:") for g in p["requires"]) for p in paths)
    original = model.analyze(deck, data)
    rng = random.Random(12)
    for _ in range(30):
        rng.shuffle(deck["cards"])
        assert model.analyze(deck, data) == original


@pytest.mark.parametrize("change", [
    {"forms": {"Knight": "unknown-3"}}, {"forms": {"Tesla": "hero"}},
    {"forms": {"Tesla": "evolution", "Knight": "evolution", "Minion Horde": "evolution"}},
    {"forms": {"Valkyrie": "hero"}}, {"tower": "Tesla"}, {"release": "2026-12-24"},
    {"mode": "event"}, {"period": "2025-01-01"}, {"cards": ["Knight"] * 8},
    {"required_cards": ["Hunter"]}, {"excluded_cards": ["Tesla"]},
    {"required_forms": [{"card": "Knight", "form": "hero"}]},
    {"priority_threats": ["fake"]}, {"objectives": ["fake"]}, {"win": True},
    {"results": []}, {"forms": {"Knight": {"result": 1}}}
])
def test_reject(data, deck, change):
    with pytest.raises(ValueError):
        model.analyze(deck | change, data)


def test_special_slots(data, deck):
    deck["cards"][4] = "Archer Queen"
    deck["forms"] = {"Archer Queen": "evolution", "Knight": "hero"}
    r = model.analyze(deck, data)
    assert r["slots"] == [{"Archer Queen": "wild", "Knight": "merged"}]
    assert "ability_cost:unknown" in r["vector"]["activation"]["Archer Queen"]
    deck["forms"]["Tesla"] = "evolution"
    with pytest.raises(ValueError):
        model.analyze(deck, data)


def test_form_delta(data, deck):
    a = model.analyze(deck, data)
    b = model.analyze(deck | {"forms": {"Minion Horde": "evolution", "Knight": "hero"}}, data)
    c = model.analyze(deck | {"forms": {"Knight": "evolution"}}, data)
    out = model.compare([a, b, c])["changes"]
    assert len(out) == 2
    key = "evolution:invulnerable"
    assert key in out[0]["added"]
    assert b["capabilities"][key][0]["requires"] == ["cycle:1", "first_nonlethal_hit_per_unit"]
    assert "manual_if_available" in b["capabilities"]["hero:taunt"][0]["requires"]
    assert failure(b, "activation_gap", key)["disjoint"] == 0
    assert a["capabilities"]["air"] == b["capabilities"]["air"]


def test_goals_and_combined(data, deck):
    t = "simultaneous_defensive_failure"
    a = model.analyze(deck | dict(objectives=["cycle"]), data)
    b = model.analyze(deck | dict(strategy="reactive_bait", priority_threats=[t], acceptable_risks=[t]), data)
    assert failure(a, t, "air")["severity"] == "Moderate"
    f = failure(b, t, "air")
    assert f["accepted"] and f["severity"] == "Critical" and f["frequency"] == "Unknown"
    assert f["affected"] == ["Minion Horde", "Tesla"] and not f["mitigations"]
    for single in ("cheap_swarm_neutralization", "defensive_building_neutralization"):
        assert failure(b, single, "air")["disjoint"] == 1


def test_unknown_mixed_variable(data, deck):
    deck["cards"][:2] = ["Mirror", "Goblin Gang"]
    r = model.analyze(deck, data)
    assert r["vector"]["total"] is None
    air = failure(r, "air_pressure", "air")
    assert air["residual"] == "Unknown" and air["partial_mitigations"]
    assert "Goblin Gang" in r["unresolved_targets"]


def test_shared_risk_and_bait(data, deck):
    deck["cards"][1] = "Bats"
    r = model.analyze(deck, data)
    assert r["vector"]["redundancy"]["air"] == 2
    assert failure(r, "shared_spell", "air")["disjoint"] == 0
    assert r["capabilities"]["bait_window"]
    deck["cards"][3] = "Minions"
    r = model.analyze(deck, data)
    assert "bait_window" not in r["capabilities"]
    assert failure(r, "shared_spell", "air")["disjoint"] == 0


def test_graph():
    assert model.cycles({"a": ["b"], "b": ["a"], "c": ["a"]}) == [["a", "b"]]
    assert model.disjoint([dict(cards=list(x)) for x in ("ab", "ac", "bd")]) == 2


@pytest.mark.parametrize("key,t", model.THREATS.items())
def test_minimal_cut(key, t):
    cap = t["capabilities"][0]
    tags = t["cut"] or ["none"]
    cards = {n: dict(risks=[n]) for n in tags}
    routes = {cap: [dict(cards=[n], requires=[]) for n in cards]}
    f = model.assess(cards, routes, {cap}, [key], [])
    row = failure(dict(scenarios=f), key, cap)
    assert row["disjoint"] == (0 if t["cut"] else 1)
    assert row["severity"] == ("Critical" if t["cut"] or t["minimum"] > 1 else "Low")


def test_offline(monkeypatch, tmp_path, deck, capsys):
    def forbidden(*args, **kwargs):
        raise AssertionError("database opened")
    monkeypatch.setattr(sqlite3, "connect", forbidden)
    p = tmp_path / "d.json"
    p.write_text(json.dumps(deck))
    for cmd in (["analyze", "--deck", p], ["report"], ["compare", "--deck-a", p, "--deck-b", p],
                ["validate"], ["rules"], ["threats"]):
        cli.main(list(map(str, cmd)))
        assert json.loads(capsys.readouterr().out)
    cli.main(["report", "--format", "markdown"])
    assert "| Caso |" in capsys.readouterr().out
    p.write_text('{"forms": {}, "forms": {}}')
    with pytest.raises(ValueError):
        cli.read(p)


def test_pin(monkeypatch):
    monkeypatch.setattr(model, "digest", lambda: "changed")
    with pytest.raises(ValueError, match="changed"):
        model.load()


def test_isolated_mechanisms(data):
    def resolve(*names):
        return model.capabilities({n: model.describe(data, n, "base") for n in names})
    routes, edges, pairs = resolve("Golem", "Minions")
    assert edges["Golem"] == ["Minions"]
    assert routes["objective"][0]["cards"] == ["Golem", "Minions"]
    assert routes["escorted"][0]["deployment_cost"] == 11
    assert {"escort", "counterattack"} <= {p["mechanism"] for p in pairs}
    assert "objective" not in resolve("Golem")[0]
    for names, kind in [
        (("Tornado", "Valkyrie"), "group_for_area"),
        (("Tesla", "Knight"), "target_extension"),
        (("Tesla", "Minions"), "alternative_air"),
        (("Miner", "Hog Rider"), "parallel_pressure"),
        (("Goblin Gang", "Miner"), "split"),
        (("Princess", "Goblin Barrel"), "bait"),
    ]:
        assert kind in {p["mechanism"] for p in resolve(*names)[2]}


def test_ability_limits_cost_conflicts(data):
    def card(name, form="base"):
        return model.describe(data, name, form)
    assert card("Goblin Hut")["cost"] is None
    assert "uses:exception" in card("Boss Bandit")["states"]["base"]["gates"]
    assert "sacrifice_building" in card("Tombstone", "hero")["states"]["hero"]["gates"]
    assert "ability_cost:unknown" in card("Mighty Miner")["states"]["base"]["gates"]


def test_shared_cut_monotone():
    routes = {"air": [dict(cards=[n]) for n in "ab"]}
    for risk in ("area", "spell", "building", "swarm"):
        cards = {"a": dict(risks=[risk]), "b": dict(risks=[])}
        def remaining():
            return [f["disjoint"] for f in model.assess(cards, routes, set(), [], [])
                    if f["objective"] == "air" and model.THREATS[f["threat"]]["cut"] == [risk]]
        assert remaining() == [1]
        cards["b"]["risks"].append(risk)
        assert remaining() == [0]


def test_supported_role_is_not_independent(data):
    n = "Graveyard"
    card = model.describe(data, n, "base")
    routes, edges, _ = model.capabilities({n: card})
    assert "objective" in card["roles"] and "objective" not in routes
    assert edges[n] == []
