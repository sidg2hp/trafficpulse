from pulse.study import summary


def test_pairing():
    out = summary([1, -1, 3])
    assert out["n"] == 3 and out["mean"] == 1 and out["low"] <= 1 <= out["high"]


def test_complete_sample():
    import json
    from pathlib import Path

    study = json.loads(Path("data/report.json").read_text())
    assert len(study["rows"]) == 24
    for row in study["rows"]:
        for mode in ("fixed", "candidate"):
            m = row[mode]
            assert m["completed"] + m["pending"] + m["unfinished"] == row["scheduled"]
            assert m["collisions"] == 0
