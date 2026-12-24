import json
import sys
from pathlib import Path

import pytest

from clash_royale_stats import __main__ as cli
from clash_royale_stats.knowledge import coverage, inventory, load, validate, view
from research.catalog import inventory as project


@pytest.fixture
def data() -> dict:
    return load("2026-12-24")


def test_pilot(data: dict) -> None:
    validate(data)
    names = {
        "Minion Horde",
        "Minions",
        "Tesla",
        "Miner",
        "Fireball",
        "Zap",
        "Arrows",
        "Valkyrie",
        "Skeleton Barrel",
        "Dart Goblin",
        "Barbarian Barrel",
        "Royal Hogs",
        "Earthquake",
        "Hunter",
        "Royal Delivery",
        "Hog Rider",
        "P.E.K.K.A",
        "Golem",
        "Knight",
        "Wall Breakers",
        "Archer Queen",
        "Tower Princess",
    }
    assert names == {c["name"] for c in inventory(data) if c["pilot"]}
    totals = coverage(data)
    assert totals["signals"] == {"base": 128, "evolution": 46, "hero": 18}
    assert totals["sheets"] == {"base": 22, "hero": 3, "evolution": 12}
    assert view(data, "Archer Queen")["inventory"]["champion"]
    assert view(data, "Tower Princess")["inventory"]["slot"] == "tower"
    assert view(data, "Golem")["sheets"]["base"]["entities"][0]["count"] == 2


def test_horde(data: dict) -> None:
    card = view(data, "26000022", "evolution")
    evo = card["sheets"]["evolution"]
    assert evo["facts"]["reported_dps"] == 97
    assert evo["calculation"]["nominal_dps_per_unit"] == 89.1667
    assert evo["inherited_source"] in card["sources"]
    assert evo["cycles"] == 1 and evo["hypotheses"]
    assert evo["mechanics"][0]["trigger"] == "first_nonlethal_hit_per_unit"
    assert evo["mechanics"][0]["duration"] == 3
    assert view(data, "minion horde")["sheets"]["base"]["mechanics"] == []


def test_forms(data: dict) -> None:
    knight = view(data, "Knight")["sheets"]
    assert "shield_hp" in knight["hero"]["facts"]
    assert "shield_hp" not in knight["evolution"]["facts"]
    assert view(data, "Mirror")["sheets"]["base"] == {"state": "unknown"}
    with pytest.raises(ValueError):
        view(data, "Minions", "hero")


@pytest.mark.parametrize(
    "error",
    [
        "source",
        "slot",
        "role",
        "duplicate",
        "inherit",
        "cycle",
        "form",
        "number",
        "conflict",
        "unknown_field",
        "axis",
    ],
)
def test_bad_release(data: dict, error: str) -> None:
    base = data["pilot"][0]
    evo = base["forms"]["evolution"]
    match error:
        case "source":
            evo["mechanics"][0]["source"] = "missing"
        case "slot":
            del data["rules"][0]["slots"]
        case "role":
            base["roles"].append("imaginary")
        case "duplicate":
            data["catalog"].append(data["catalog"][0])
        case "inherit":
            evo["facts"]["hp"] = 300
        case "cycle":
            del evo["cycles"]
        case "form":
            base["forms"]["hero"] = evo
        case "number":
            base["facts"]["interval"] = 0
        case "conflict":
            del base["notes"]
        case "unknown_field":
            evo["facts"]["quality"] = 100
        case "axis":
            data["taxonomy"]["axes"]["defense"].append("missing")
    with pytest.raises(ValueError):
        validate(data)


def test_projection() -> None:
    item = {"id": 1, "iconUrls": {"medium": "url"}, "private": "ignore"}
    assert project({"items": [], "supportItems": [item]}) == [
        {"id": 1, "slot": "tower", "assets": ["medium"]}
    ]


def test_offline_cli(
    data: dict, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("CLASH_ROYALE_API_KEY", raising=False)
    monkeypatch.setattr(sys, "argv", ["stats", "knowledge", "--release", data["release"], "export"])
    cli.main()
    assert json.loads(capsys.readouterr().out) == data
    assert not list(tmp_path.iterdir())


def test_levels(data: dict) -> None:
    sheets = view(data, "Minion Horde")["sheets"]
    assert sheets["base"]["other_levels"]["10"]["damage"] == 97
    assert sheets["evolution"]["other_levels"] == {}
    data["pilot"][0]["other_levels"]["11"] = {"damage": 999}
    with pytest.raises(ValueError):
        validate(data)
