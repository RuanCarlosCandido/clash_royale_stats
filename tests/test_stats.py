import copy
import io
import json
from urllib.error import HTTPError

import pytest

from clash_royale_stats import api
from clash_royale_stats.analysis import load, report
from clash_royale_stats.domain import battle_id, signatures, variant
from clash_royale_stats.store import connect, ingest
from clash_royale_stats.__main__ import parser, run


@pytest.fixture
def sample():
    cards = [dict(id=i, name=f"Card {i}", level=4, elixirCost=3) for i in range(8)]
    cards[0].update(maxEvolutionLevel=3, evolutionLevel=1,
                    iconUrls=dict(evolutionMedium="e", heroMedium="h"))
    cards[1]["rarity"] = "champion"
    player = dict(tag="#AAA", cards=cards, crowns=2, elixirLeaked=0,
                  supportCards=[dict(id=30, name="Tower")])
    rival = dict(tag="#BBB", cards=cards, crowns=1)
    battle = dict(gameMode=dict(id=4, name="Test"), team=[player], opponent=[rival],
                  battleTime="20260501T120000.000Z", future={"x": 1})
    return dict(tag="#AAA", cards=cards), battle


def test_identity(sample):
    p, b = sample
    original = battle_id(b)
    player = b["team"][0]
    deck, config = signatures(player)
    card = player["cards"][0]
    assert variant(card) == "evolution"
    player["cards"].reverse()
    card["level"] += 1
    assert signatures(player) == (deck, config)
    card["evolutionLevel"] = 2
    assert variant(card) == "hero"
    assert signatures(player)[0] == deck and signatures(player)[1] != config
    card["evolutionLevel"] = 1
    player["supportCards"][0]["id"] += 1
    assert signatures(player)[1] != config
    assert battle_id(b) == original
    assert variant(dict(evolutionLevel=3)) == "unknown-3"
    assert variant(dict(evolutionLevel=1)) == "unknown-1"
    assert variant(dict(maxEvolutionLevel=1)) == "base"


def test_history_and_analysis(sample):
    p, b = sample
    db = connect(":memory:")
    assert ingest(db, p, [b]) == 1
    assert ingest(db, p, [b]) == ingest(db, p, []) == 0
    assert json.loads(db.execute("SELECT raw FROM battles").fetchone()[0]) == b
    second = copy.deepcopy(b)
    second["battleTime"] = "20260502T120000.000Z"
    second["team"][0]["crowns"] = 1
    second["team"][0]["cards"][0]["evolutionLevel"] = 2
    assert ingest(db, p, [second]) == 1
    data = report(db, load(db), 2)
    assert len(data["deck"]) == 1 and len(data["config"]) == 2
    assert data["summary"]["win_pct"] == 50
    assert data["summary"]["avg_leaked"] == 0
    assert data["summary"]["opponent_leaked_n"] == 0
    assert len(data["pair"]) == 28
    assert report(db, load(db), 3)["card"] == []
    assert len(load(db, end="2026-05-02", mode="Test")) == 1
    assert len(load(db, config=data["config"][0]["config"])) == 1
    run(db, parser().parse_args(["note", battle_id(b), "counter", "Test"]))
    run(db, parser().parse_args(["experiment", "add", "x", "--name", "trial",
        "--hypothesis", "defense", "--deck", data["deck"][0]["deck"],
        "--start", "2026-05-01", "--end", "2026-05-02"]))
    final = report(db, load(db), 2)
    assert final["experiments"][0]["id"] == "x"
    assert final["battles"][1]["notes"][0]["category"] == "counter"


def test_atomic(sample):
    p, b = sample
    db = connect(":memory:")
    with pytest.raises(KeyError):
        ingest(db, p, [b, {}])
    assert not load(db)


@pytest.mark.parametrize("code,attempts", [(403, 1), (429, 3), (503, 3)])
def test_retry(monkeypatch, code, attempts):
    monkeypatch.setenv("CLASH_ROYALE_API_KEY", "test-only")
    client = api.Client()
    waits = []
    calls = []
    monkeypatch.setattr(api.time, "sleep", waits.append)

    def fail(req, timeout):
        calls.append(req)
        assert req.full_url.endswith("/players/%23ABC/battlelog")
        assert timeout > 0 and req.get_header("Authorization") == "Bearer test-only"
        raise HTTPError(req.full_url, code, "test-only", {"Retry-After": "4"}, None)

    client.open = fail
    with pytest.raises(RuntimeError) as err:
        client.battlelog("#ABC")
    assert "test-only" not in str(err.value)
    assert len(calls) == attempts and waits == [4]*(attempts-1)
    client.open = lambda req, timeout: io.BytesIO(b'{"items":[]}')
    assert client.cards() == {"items": []}
