from pulse.camera_study import evaluate


def test_camera_study_distinguishes_misses_from_abstentions():
    results = evaluate(plates=1)
    clean = results["clean"]
    assert clean["positive"] == 2 and clean["negative"] == 2
    assert clean["detected"] == 2 and clean["exact"] == 1
    assert clean["unreadable_preserved"] == 1
    assert clean["duplicates"] == clean["false_alerts"] == 0
    assert results["occlusion"]["detected"] == 0
    assert results["occlusion"]["unreadable_preserved"] == 0
    for condition in ("dark", "jitter"):
        assert results[condition]["detected"] == 2
        assert results[condition]["exact"] == 1
        assert results[condition]["false_alerts"] == 0
