from pulse.demand import write_demand
from types import SimpleNamespace


def test_generation(tmp_path):
    cfg = SimpleNamespace(seed=7, demand=120, incident=True, ambulance=True)
    a = write_demand(cfg, tmp_path, 300)
    assert a == write_demand(cfg, tmp_path, 300)
    assert len([v for v in a.values() if v[1] == "ambulance"]) == 1
