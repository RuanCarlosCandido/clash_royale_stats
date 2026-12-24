import inspect
import json
import sys

import numpy as np
import pytest

from clash_royale_stats import __main__
from clash_royale_stats.simulation.bayes import Posterior
from clash_royale_stats.simulation.environment import STRESS, World
from clash_royale_stats.simulation.evaluation import compare, simulate
from clash_royale_stats.simulation.policies import POLICIES, Policy, Settings


def test_closed_form():
    uniform = Posterior()
    assert uniform.observed is None
    assert uniform.mean == .5
    assert uniform.variance == pytest.approx(1/12)
    assert uniform.interval() == pytest.approx((.025, .975))
    assert uniform.interval(.9) == pytest.approx((.05, .95))
    x = Posterior(1, 0)
    assert x.observed == 1 and x.shape == (2, 1)
    assert x.below(.5) == pytest.approx(.25)
    assert x.above(.5) == pytest.approx(.75)
    assert x.best(uniform) == pytest.approx(2/3)
    assert x.best(uniform, uniform) == pytest.approx(.5)
    assert uniform.best(*[uniform]*19) == pytest.approx(.05)
    assert Posterior(4, 2, .5, .5).shape == (4.5, 2.5)
    with pytest.raises(ValueError):
        Posterior(alpha=0)


@pytest.mark.parametrize("kind", POLICIES)
@pytest.mark.parametrize("k,b", [(1, 1), (1, 30), (20, 3), (7, 24), (5, 101)])
def test_budget_ties_and_replay(kind, k, b):
    args = ("toy", [.5]*k, b, 64, 123, [(kind, Settings())])
    first = compare(*args)[0]["metrics"]
    assert first == compare(*args)[0]["metrics"]
    assert first["matches"]["mean"] <= b
    assert sum(first["allocation"]["mean"]) == pytest.approx(first["matches"]["mean"])
    assert first["correct"]["mean"] + first["inconclusive"]["mean"] == 1
    assert first["regret"]["mean"] in (0, None)
    assert first["cumulative"]["mean"] == 0
    assert first["eliminated_all_best"]["mean"] == 0 or kind == "early"
    if kind != "early":
        assert first["matches"]["mean"] == b
        assert first["correct"]["mean"] == 1


def test_early_stop_cap_and_no_decisions():
    def trial(p, cfg):
        return compare("toy", p, 60, 10, 1, [("early", cfg)])[0]["metrics"]
    rejected = trial([0, 0], Settings())
    assert rejected["matches"]["mean"] == 6
    assert rejected["inconclusive"]["mean"] == 1
    assert rejected["regret"] == dict(n=0, mean=None, se=None)
    promoted = trial([0, 1], Settings())
    assert promoted["correct"]["mean"] == 1
    assert promoted["matches"]["mean"] == 6
    assert trial([1, 1], Settings(cap=4))["matches"]["mean"] == 8


def test_no_oracle_interface():
    assert set(inspect.signature(Policy).parameters) == {"kind", "k", "n", "budget", "cfg", "rng"}
    assert set(inspect.signature(Policy.observe).parameters) == {"self", "arm", "won"}
    assert set(inspect.signature(Policy.choose).parameters) == {"self", "t"}
    for kind in POLICIES:
        policy = Policy(kind, 5, 32, 40, Settings(), np.random.default_rng(1))
        world = World("toy", [.2]*5, 40, 32, np.random.default_rng(2))
        simulate(world, policy, (.02,))
        assert (policy.count.sum(axis=1) <= 40).all()
        if kind == "uniform":
            assert (policy.count == 8).all()
        if kind == "halving":
            assert (policy.live.sum(axis=1) <= 2).all()


def test_practical_boundary_and_cost():
    metrics = compare("toy", [.55, .60], 2, 50, 42, [("uniform", Settings())])[0]["metrics"]
    assert metrics["near_0.05"]["mean"] == 1
    assert metrics["near_0.02"]["mean"] < 1
    assert metrics["inferior"]["mean"] == 1
    assert metrics["cumulative"]["mean"] == pytest.approx(.05)


@pytest.mark.parametrize("name", STRESS)
def test_stress(name):
    row = compare(name, STRESS[name], 31, 100, 7, [("adaptive", Settings())])[0]
    assert row["metrics"]["matches"]["mean"] == 31
    assert row["metrics"]["cumulative"]["mean"] >= 0


def test_offline_cli(monkeypatch, tmp_path, capsys):
    db = tmp_path / "never.sqlite"
    args = ["stats", "--db", str(db), "simulation"]
    monkeypatch.setattr(sys, "argv", args + ["run", "--budget", "7"])
    __main__.main()
    result = json.loads(capsys.readouterr().out)
    assert len(result["trace"]) == 8
    assert sum(x["best"] for x in result["posterior"]) == pytest.approx(1)
    monkeypatch.setattr(sys, "argv", args + ["compare", "--probabilities", ".1", ".9",
                                             "--replications", "50", "--output", str(tmp_path)])
    __main__.main()
    assert len(json.loads((tmp_path/"simulation.json").read_text())["results"]) == 4
    assert (tmp_path/"simulation.md").exists()
    assert not db.exists()


def test_comparison_invariants_and_paired_replay():
    methods = [(k, Settings()) for k in POLICIES]
    rows = compare("moderate", [.40, .45, .50, .55, .60], 60, 250, 42, methods)
    baseline = rows[0]["metrics"]["correct"]["mean"]
    for row in rows:
        metrics = row["metrics"]
        means = {k: v["mean"] for k, v in metrics.items()}
        assert sum(means["allocation"]) == pytest.approx(means["matches"])
        assert means["correct"] <= means["near_0.02"] <= means["near_0.03"] <= means["near_0.05"]
        assert means["near_0.05"] + means["inconclusive"] <= 1 + 1e-12
        assert means["premature_best"] <= means["eliminated_all_best"]
        assert metrics["regret"]["n"] == round(250*(1-means["inconclusive"]))
        if row["policy"] != "uniform":
            assert means["delta_correct"] == pytest.approx(means["correct"] - baseline)
    replay = compare("moderate", [.40, .45, .50, .55, .60], 60, 250, 42, methods)
    assert [r["metrics"] for r in rows] == [r["metrics"] for r in replay]


def test_invalid_inputs():
    with pytest.raises(ValueError):
        Settings(initial=5, cap=2)
    with pytest.raises(ValueError):
        Settings(eliminate=1.1)
    with pytest.raises(ValueError):
        compare("invalid", [1.2], 2, 10, 1, [("uniform", Settings())])
    with pytest.raises(ValueError):
        compare("invalid", [.5], 0, 10, 1, [("uniform", Settings())])
