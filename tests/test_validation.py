import sqlite3

import numpy as np
import pytest

from clash_royale_stats.validation import blind as b
from clash_royale_stats.validation import read, seal
from clash_royale_stats.validation import stats as s
from clash_royale_stats.validation.link import link

AT = "2026-12-25T00:00:00+00:00"
DECK = "Minion Horde,Miner,Mortar,Goblin Gang,Bats,Spear Goblins,Fireball,The Log,Tower Princess"


@pytest.fixture(scope="module")
def data():
    return b.verify()


def cards(names=DECK):
    return [(int(i == 8), n, "base", 10) for i, n in enumerate(names.split(","))]


def synthetic(data):
    decks = {
        "a": b.profile(cards(), data),
        "b": b.profile(cards(DECK.replace("Miner", "Arrows")), data),
    }
    rows = []
    for i in range(30):
        time = (
            f"2027-01-{i - 14:02}T00:00:00+00:00"
            if i >= 15
            else f"2026-12-{i + 1:02}T00:00:00+00:00"
        )
        pair = [{"code": k, "player": k, "levels": {"card": 10}} for k in ("a", "b")]
        rows.append(
            {
                "id": str(i),
                "time": time,
                "first_run": time,
                "available": time,
                "split": b.partition(time, AT),
                "patch": "test",
                "pair": pair,
                "league": 1,
                "AB": b.contrasts(*decks.values()),
                "BA": b.contrasts(decks["b"], decks["a"]),
                "y": i % 3 == 0,
            }
        )
    return rows, decks


def test_sql_firewall():
    db = sqlite3.connect(":memory:")
    db.execute(
        "create table battles(id,time,result,crowns,raw,hp,leaked,quality,conflict)"
    )
    db.set_authorizer(b.authorize)
    db.execute("select id,time from battles")
    for field in ["result", "crowns", "raw", "hp", "leaked", "quality", "conflict"]:
        with pytest.raises(sqlite3.DatabaseError):
            db.execute(f"select {field} from battles")


def test_inversion(data):
    sides = {
        ("team", 0, "A"): cards(),
        ("opponent", 0, "B"): cards(DECK.replace("Miner", "Arrows")),
    }
    reg = {"at": AT, "calendar": b.calendar()}

    def evaluate(teams):
        return b.evaluate({"id": (AT, 1, 1, AT, AT, teams)}, data, reg)

    assert evaluate(sides) == evaluate(
        {
            ("team", 0, "B"): list(reversed(list(sides.values())[1])),
            ("opponent", 0, "A"): cards(),
        }
    )
    assert b.period("2026-12-25", reg["calendar"]).startswith("presumed")
    assert b.partition(AT, AT) == "development"
    assert b.partition("2027-01-08T00:00:00+00:00", AT) == "validation"


def test_link(tmp_path, data):
    rows, _ = synthetic(data)
    reg = {"at": AT, "engine": b.PIN, "protocol": b.digest(b.PROTOCOL.read_bytes())}
    rid = seal(tmp_path, reg)
    key = seal(tmp_path, {"rows": rows, "registration": reg})
    labels = {
        str(i): {"result": y, "perspective": "b", "conflict": i == 4}
        for i, y in enumerate(("win", "loss", "draw", None, "win", "unknown"))
    }
    assert [r["y"] for r in link(tmp_path, key, rid, labels)] == [0, 1]
    (tmp_path / key).chmod(0o600)
    (tmp_path / key).write_text("{}")
    with pytest.raises(ValueError):
        read(tmp_path, key)


def test_temporal(data):
    rows, decks = synthetic(data)
    assert s.history(rows)["0"][0]["rate"] == 0.5
    assert s.history(rows)["1"][0]["rate"] == pytest.approx(2 / 3)
    assert not any(s.novelty(rows, decks).values())
    with pytest.raises(ValueError):
        s.check_rows(rows + [dict(rows[0], id="other", pair=rows[0]["pair"][::-1])], AT)
    with pytest.raises(ValueError):
        s.check_rows([dict(rows[-1], split="development")], AT)


def test_models(data):
    rows, decks = synthetic(data)
    params, pred, metrics = s.benchmark(rows, decks, AT)
    assert metrics["A"]["brier"] == 0.25
    assert metrics["A"]["auc"] == 0.5
    assert set(pred) == set("ABCDE")
    for r in rows:
        if r["split"] == "validation":
            r["y"] = not r["y"]
    params2, pred2, _ = s.benchmark(rows, decks, AT)
    assert params == params2
    for k in pred:
        np.testing.assert_allclose(pred[k], pred2[k])
    for block in s.BLOCKS:
        assert all(
            not k.startswith(block + "/")
            for k in s.features(decks["a"], {}, {}, block)[-1]
        )
    assert np.allclose(s.paired_loss([1, 0], [0.5, 0.5], [0.5, 0.5]), 0)


def test_effect_and_confounding():
    cells = ["00", "01", "10", "11"] * 1000
    treatment = np.array([c == "11" for c in cells])
    z = np.arange(len(cells)) // 4 % 2 + 0.5 * treatment
    assert s.interaction(cells, 0.4 + 0.2 * z) == pytest.approx(0.1)
    for effect in [0, -0.05, 0.15]:
        assert s.interaction(
            cells, 0.4 + 0.2 * z + effect * treatment, [z]
        ) == pytest.approx(effect)
    assert s.interaction(["00"], [1]) is None
    assert s.interaction(cells, z, [treatment]) is None
    assert s.classify([-0.08, -0.06], 0.05, -1) == "Supported"
    assert s.classify([-0.06, 0.01], 0.05) == "Inconclusive"
    assert s.classify([-0.01, 0.01], 0.05) == "Practically negligible"


def test_power_and_clusters(data):
    cells = {c: {"n": 100, "effective": 10} for c in ("00", "01", "10", "11")}
    group = {"contrasts": {"H1": cells, "H2": {"00": {"n": 0}}}}
    result = s.simulate(group)
    assert result == s.simulate(group)
    assert result["H1"]["observed"][0]["detection"] < 0.03
    assert result["H2"] == "missing cell"
    rows, decks = synthetic(data)
    keys = s.clusters(rows, decks)
    ci = s.interval(keys, lambda w: np.average(np.zeros(len(w)), weights=w), reps=30)
    assert list(ci) == [0, 0]


def test_paired_intervals_and_null():
    rng = np.random.default_rng(61)
    cells = ["00", "01", "10", "11"] * 10000
    exposure = np.array([c == "11" for c in cells])
    for effect in [0, 0.10]:
        y = rng.binomial(1, 0.5 + effect * exposure)
        assert s.interaction(cells, y) == pytest.approx(effect, abs=0.025)


def test_reject_missing_splits(data):
    rows, decks = synthetic(data)
    with pytest.raises(ValueError):
        s.benchmark(rows[:10], decks, AT)
    rows[-1]["patch"] = "unknown/day"
    with pytest.raises(ValueError):
        s.benchmark(rows, decks, AT)


def test_backfill_is_not_prior_knowledge(data):
    rows, _ = synthetic(data)
    rows[0]["available"] = rows[2]["time"]
    assert s.history(rows)["1"][0]["cold"]
    assert s.history(rows)["2"][0]["rate"] == pytest.approx(1 / 3)
