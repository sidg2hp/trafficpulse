from pulse.engine import Scenario, experiment
import pytest


def test_replay():
    cfg = Scenario()
    pair = experiment(cfg)
    assert pair == experiment(cfg)
    assert [r["policy"] for r in pair["runs"]] == ["fixed", "priority"]
    for run in pair["runs"]:
        assert run["metrics"]["completed"] > 0
        assert (
            sum(run["metrics"][k] for k in ("pending", "completed", "unfinished"))
            == pair["scheduled"]
        )
        assert run["frames"][-1]["t"] == 300
        assert any(
            v[1] == "ambulance" for frame in run["frames"] for v in frame["vehicles"]
        )
        assert len(run["frames"][0]["lights"]) == 4


def test_bounds():
    for args in [dict(demand=200), dict(seed=-1), dict(policy="bad")]:
        with pytest.raises(ValueError):
            Scenario(**args)
