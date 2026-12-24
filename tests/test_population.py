import io
from copy import deepcopy
from urllib.error import HTTPError

import pytest

from clash_royale_stats.population import cli, collector, monitor
from clash_royale_stats.population import db as storage
from clash_royale_stats.population.evidence import (
    concentration,
    context_period,
    split_audit,
    summarize,
    tiers,
    wilson,
)

AT = "2026-12-22T12:00:00.000000+00:00"
CFG = {
    "fixed": 1,
    "rotating": 1,
    "rotation_days": 7,
    "profile_batch": 0,
    "horizon_days": 14,
    "regions": ["BR"],
    "clan_search": ["test"],
    "interval_hours": 3,
    "spacing_seconds": 1,
    "patch": [{"name": "trial", "start": "2026-12-20", "end": "2026-12-25", "source": "test"}],
}


@pytest.fixture
def db(tmp_path, monkeypatch):
    path = tmp_path / "population.sqlite"
    for module in (storage, cli, monitor):
        monkeypatch.setattr(module, "PATH", path)
    conn = storage.database()
    conn.execute("INSERT INTO runs(id,started,state,task) VALUES(1,?,'running','sync')", (AT,))
    conn.commit()
    yield conn
    conn.close()


@pytest.fixture
def battle():
    def player(tag, crowns):
        cards = [{"id": i, "name": f"Card {i}", "level": 5, "rarity": "common"} for i in range(8)]
        cards[0].update(name="Minion Horde", evolutionLevel=1, iconUrls={"evolutionMedium": "e"})
        cards[1].update(evolutionLevel=2, iconUrls={"heroMedium": "h"})
        cards[2]["rarity"] = "champion"
        return {
            "tag": tag,
            "cards": cards,
            "supportCards": [{"id": 20, "name": "Tower", "level": 3}],
            "crowns": crowns,
        }

    return {
        "type": "pathOfLegend",
        "battleTime": "20261221T110000.000Z",
        "leagueNumber": 3,
        "gameMode": {"id": 12, "name": "Ranked"},
        "deckSelection": "collection",
        "team": [player("#A", 2)],
        "opponent": [player("#B", 1)],
    }


def record(db, battle, source="a", panel="fixed", owner="#A", at=AT):
    storage.capture(db, 1, at, owner, panel, "test", [battle], source)


def report(db, *options):
    return summarize(db, cli.arguments(["benchmark", *options]), CFG)


def test_two_perspectives_and_replay(db, battle):
    record(db, battle)
    record(db, battle)
    mirror = deepcopy(battle)
    mirror["team"], mirror["opponent"] = mirror["opponent"], mirror["team"]
    record(db, mirror, "b", "rotating", "#B")
    record(db, battle, "again", at="2026-12-23T00:00:00+00:00")
    assert db.execute("SELECT count(*) FROM battles").fetchone()[0] == 1
    assert db.execute("SELECT count(*) FROM observations").fetchone()[0] == 3
    assert db.execute("SELECT overlap FROM captures ORDER BY id DESC").fetchone()[0] == 1
    r = report(db)["records"][0]
    assert (r["games"], r["appearances"], r["direct"], r["win_rate"]) == (1, 2, 2, 0.5)
    assert r["effective_pilots"] == 2 and "mirrors" in r["flags"]
    assert r["cards"][2]["champion"] and r["cards"][1]["form"] == "hero"
    assert r["cards"][-1]["tower"]
    assert report(db, "--panel", "fixed", "--direct")["records"][0]["appearances"] == 1
    assert report(db, "--min-games", "2")["contexts"] == 0
    assert monitor.status(db, CFG)["total"]["duplicates"] == 2
    assert monitor.audit(db)["observers"] == {2: 1}


def test_invalid_conflicts_and_nonstandard(db, battle):
    record(db, battle)
    record(db, {"bad": 1}, "malformed")
    record(db, dict(battle, battleTime="20261221T120000.000Z", deckSelection="draft"), "draft")
    battle["team"][0]["crowns"] = 1
    record(db, battle, "conflicting")
    assert report(db)["contexts"] == 0
    a = monitor.audit(db)
    assert a["conflicts"] == 1 and a["quality"]["incompatible"] == 1
    assert a["issues"] == {"invalid:KeyError": 1, "conflict": 1}
    assert db.execute("SELECT count(*) FROM payloads").fetchone()[0] == 4


def test_isolated_targeted_and_card_filters(db, battle):
    record(db, battle, panel="targeted")
    assert report(db)["contexts"] == 0
    record(db, battle, "primary")
    assert report(db, "--panel", "targeted")["contexts"] == 1
    assert report(db, "--card", "Minion Horde", "--form", "base")["contexts"] == 0
    assert report(db, "--card", "minion horde", "--form", "evolution")["contexts"] == 1
    assert report(db, "--start", "2026-12-22")["contexts"] == 0
    assert report(db, "--end", "2026-12-21")["contexts"] == 0
    assert report(db, "--league", "7")["contexts"] == 0
    assert report(db, "--patch", "trial")["contexts"] == 1
    deck = report(db)["records"][0]["deck"]
    cli.manage(db, 1, cli.arguments(["target", "--deck", deck]))
    assert monitor.players(db)[0]["panel"] == "targeted"


def test_context_and_leakage(db, battle):
    record(db, battle)
    record(db, dict(battle, battleTime="20261222T100000.000Z", leagueNumber=6), "changed")
    record(db, dict(battle, battleTime="20261223T100000.000Z"), "next")
    assert report(db)["contexts"] == 2
    args = cli.arguments(
        ["split-audit", "--calibration", "2026-12-22", "--validation", "2026-12-23"]
    )
    split = split_audit(db, args, CFG)["blocks"]
    assert split["calibration"]["recurring_players"] == 1
    assert split["validation"]["retained_strict"] == 0
    assert split["validation"]["seven_card_overlap"] == 1


def test_concentration_and_calendar():
    from collections import Counter

    c = concentration(Counter(a=9, b=1))
    assert c["hhi"] == pytest.approx(0.82) and c["effective_pilots"] == pytest.approx(1 / 0.82)
    assert c["dominant_share"] == 0.9
    assert wilson(5, 10) == pytest.approx([0.236593, 0.763407], abs=1e-6)
    assert tiers(300, 19) == ["10/3", "30/5", "100/10"]
    assert tiers(9, 20) == []
    assert context_period("2026-12-20", CFG) == "trial"
    assert context_period("2026-12-25", CFG) == "unknown/2026-12-25"
    with pytest.raises(RuntimeError):
        cli.validate(dict(CFG, patch=CFG["patch"] * 2))


class Fake:
    run = 1

    def get(self, path, kind):
        if kind == "locations":
            return {"items": [{"countryCode": "BR", "id": 1}]}
        if kind == "ranking":
            return {"items": [{"tag": f"#{i}"} for i in range(5)]}
        return {"items": []}


def test_rotation_and_shortfall(db):
    collector.discover(db, Fake(), CFG)
    first = monitor.players(db)
    collector.discover(db, Fake(), CFG)
    assert first == monitor.players(db)
    db.execute("UPDATE membership SET since='2020-01-01T00:00:00+00:00'")
    db.commit()
    with pytest.raises(RuntimeError):
        collector.discover(db, Fake(), dict(CFG, rotating=10))
    assert all(not p["until"] for p in monitor.players(db))
    collector.discover(db, Fake(), CFG)
    players = monitor.players(db)
    assert len(players) == 3
    assert [p["panel"] for p in players if p["until"]] == ["rotating"]
    assert len({p["tag"] for p in players}) == 3


@pytest.mark.parametrize("code", [403, 429, 503])
def test_http_safety(db, monkeypatch, code):
    monkeypatch.setenv("CLASH_ROYALE_API_KEY", "mock-private")
    monkeypatch.setattr(collector.time, "sleep", lambda s: None)
    client = collector.Source(db, 1, 1)

    def fail(req, timeout):
        assert timeout > 0
        raise HTTPError(req.full_url, code, "mock-private", {"Retry-After": "4"}, io.BytesIO())

    client.open = fail
    if code == 503:
        assert client.get("/locations", "locations") is None
    else:
        with pytest.raises(RuntimeError) as exc:
            client.get("/locations", "locations")
        assert "mock-private" not in str(exc.value)
    if code == 429:
        with pytest.raises(RuntimeError, match="cooldown"):
            client.get("/locations", "locations")
    assert db.execute("SELECT count(*) FROM requests").fetchone()[0] == (3 if code == 503 else 1)


def test_lock_and_personal_isolation(db, tmp_path, monkeypatch):
    import fcntl

    with cli.PATH.with_suffix(".lock").open("a") as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(RuntimeError, match="already running"):
            cli.execute(db, cli.arguments(["discover"]), CFG)
    path = tmp_path / "personal.sqlite"
    path.touch()
    monkeypatch.setattr(storage, "PATH", path)
    with pytest.raises(RuntimeError):
        storage.database()
    assert path.stat().st_size == 0


def test_milestones_count_unique_events_not_appearances(db, battle):
    for i in range(10):
        b = deepcopy(battle)
        b["battleTime"] = f"20261221T1100{i:02}.000Z"
        b["opponent"][0]["tag"] = f"#X{i % 2}"
        record(db, b, str(i))
    row = report(db)["records"][0]
    assert (row["games"], row["appearances"], row["pilots"]) == (10, 20, 3)
    assert row["coverage"] == ["10/3"]
    counts = monitor.status(db, CFG)["total"]
    assert counts["new_panel_eligible"] == 10
    assert counts["reached_10_3"] == 1
    assert counts["reached_10_3_per_1000"] == 100


def test_ladder_and_unknown_windows_do_not_pool(db, battle):
    b = dict(battle, type="PvP", gameMode={"id": 8, "name": "Ladder"})
    b["team"][0]["startingTrophies"] = 6000
    b["opponent"][0]["startingTrophies"] = 5999
    record(db, b)
    b["opponent"][0]["startingTrophies"] = 6001
    record(db, dict(b, battleTime="20261221T120000.000Z"), "later")
    assert report(db)["contexts"] == 2
    assert report(db, "--group", "trophies-6000-7999")["contexts"] == 1
    for i in (1, 2):
        record(db, dict(b, battleTime=f"2026120{i}T120000.000Z"), f"old{i}")
    assert report(db, "--patch", "unknown")["contexts"] == 2


def test_repeated_identity_but_variant_slot_changes(db, battle):
    record(db, battle)
    b = deepcopy(battle)
    b["team"][0]["cards"][0].pop("evolutionLevel")
    record(db, dict(b, battleTime="20261221T120000.000Z"), "new")
    assert report(db)["contexts"] == 2
    assert summarize(db, cli.arguments(["decks"]), CFG)["contexts"] == 1


def test_gap_and_disjoint_history(db, battle):
    record(db, battle)
    record(
        db, dict(battle, battleTime="20261223T100000.000Z"), "fresh", at="2026-12-23T11:00:00+00:00"
    )
    db.execute("UPDATE runs SET state='ok',finished=started")
    db.commit()
    result = monitor.status(db, CFG)
    assert result["total"]["possible_losses"] == 1
    assert result["daily"]["2026-12-22"]["active_24h"] == 1


def test_distinct_snapshot_import(tmp_path, db, battle, monkeypatch):
    import gzip
    import json

    monkeypatch.chdir(tmp_path)
    folder = tmp_path / "data/phase3a"
    folder.mkdir(parents=True, exist_ok=True)
    record_json = {"path": "/players/%23A/battlelog", "at": AT, "body": [battle]}
    (folder / "log00.json.gz").write_bytes(gzip.compress(json.dumps(record_json).encode()))
    storage.import_legacy(db, 1)
    storage.import_legacy(db, 1)
    assert db.execute("SELECT count(*) FROM captures").fetchone()[0] == 1
    assert report(db)["contexts"] == 0
    assert report(db, "--panel", "legacy")["contexts"] == 1
