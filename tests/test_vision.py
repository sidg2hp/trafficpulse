from pulse.vision import scene, inspect_clip


def test_detect():
    hit = inspect_clip(scene("TP304"))
    assert hit["plate"] == "TP304"
    assert inspect_clip(scene(None))["plate"] is None
    assert inspect_clip(scene("TP014", crossing=True)) is None
