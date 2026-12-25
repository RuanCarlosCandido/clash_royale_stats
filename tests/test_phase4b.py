import json
import shutil
import sqlite3

import pytest

from clash_royale_stats import knowledge as kb
from research.phase4b import VERSION, cases, check_db


@pytest.fixture
def data():
    return kb.load(VERSION)


def sheet(data, name, form="base"):
    return kb.view(data, name, form)["sheets"][form]


def test_release(data):
    kb.validate(data)
    result = kb.coverage(data)
    report = json.loads((kb.ROOT.parent / "reports/phase4b-coverage.json").read_text())
    assert {**result, "cases": cases(data)} == report
    p = result["profiles"]
    assert (p["total"], p["functional"], p["fundamental"]) == (192, 192, 188)
    assert sum(r["detailed"] for r in p["rows"]) == 58
    assert not any("cycles" in r["activation_gaps"] for r in p["rows"])
    assert len(report["cases"]) == 11


def test_horde(data):
    normal = sheet(data, "Minion Horde")
    evolved = sheet(data, "Minion Horde", "evolution")
    assert normal["fundamental"]["units"] == evolved["fundamental"]["units"] == 6
    assert normal["context"]["trade_hypothesis"] == "area_spell_if_lethal"
    assert not normal["mechanics"]
    event, = evolved["mechanics"]
    assert event["trigger"] == "first_nonlethal_hit_per_unit"
    assert event["duration"] == 3
    assert "invulnerable" in event["effects"] and "attack_slow" in event["effects"]
    assert evolved["context"]["cycle"] == 1
    assert evolved["conflicts"] and normal["conflicts"]


def test_provenance(data):
    assert sheet(data, "Bats")["calculation"]["nominal_dps_per_unit"] == 67.5
    assert sheet(data, "Bats")["facts"]["reported_dps"] == 62
    assert "hp" not in sheet(data, "Bats", "evolution")["facts"]
    assert sheet(data, "Goblin Hut")["conflicts"][0]["value"] == 5
    assert sheet(data, "Goblin Hut")["fundamental"]["cost"] == 4
    damage = sheet(data, "P.E.K.K.A")["conflicts"][0]
    assert [damage["table"], damage["change"]["before"], damage["change"]["after"]] == [816,842,867]


def test_states(data):
    assert sheet(data, "Mirror")["fundamental"]["cost"]["extra"] == 1
    assert sheet(data, "Spirit Empress")["fundamental"]["cost"] == {"ground": 3, "air": 6}
    assert sheet(data, "Wizard", "hero")["delta"]["active_mobility"] == "air"
    assert sheet(data, "Tombstone", "hero")["children"] == ["Skeletons", "Tomb Queen"]
    assert sheet(data, "Goblin Giant")["context"]["secondary_targets"] == "both"
    assert sheet(data, "Mighty Miner")["context"]["ability_cost"] == "unknown"
    assert sheet(data, "Cannoneer")["fundamental"]["cost"] == "na"


@pytest.mark.parametrize("issue", ["units", "role", "child", "source", "missing", "slot",
                                   "revision", "level", "form", "duplicate", "sample"])
def test_corruption(data, issue):
    p = data["profiles"]["26000001"]
    match issue:
        case "units": p["facts"]["units"] = "na"
        case "role": p["roles"].append("unregistered")
        case "child": p["children"].append("Archers")
        case "source": p["forms"]["evolution"]["parameter"]["source"] = "missing"
        case "missing": del data["profiles"]["26000001"]
        case "slot": data["rules"][0]["slots"]["hero"] = ["evolution"]
        case "revision": data["revisions"][0]["unit"] = "seconds"
        case "level": data["revisions"][0]["level"] = 12
        case "form": p["forms"].clear()
        case "duplicate": data["revisions"].append(data["revisions"][0])
        case "sample": p["sample"]["interval"] = 0
    with pytest.raises(ValueError):
        kb.validate(data)


def test_manifest(monkeypatch, tmp_path):
    folder = tmp_path / VERSION
    shutil.copytree(kb.ROOT / VERSION, folder)
    monkeypatch.setattr(kb, "ROOT", tmp_path)
    (folder / "profiles.json").write_text("{}")
    with pytest.raises(ValueError, match="Frozen file changed"):
        kb.load(VERSION)


def test_read_only(tmp_path, data):
    path = tmp_path / "snapshot.sqlite"
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE played(card,name,tower,variant,cost)")
        db.execute("INSERT INTO played VALUES(26000000,'Knight',0,'unknown-3',3)")
        db.execute("INSERT INTO played VALUES(123,'Unknown',0,'base',3)")
    before = path.read_bytes()
    audit = check_db(data, path)
    assert audit["unresolved"] == ["Knight"]
    assert audit["errors"] == [[123, "Unknown", 0, 3]]
    assert path.read_bytes() == before
    with pytest.raises(sqlite3.OperationalError):
        check_db(data, tmp_path / "missing", False)
