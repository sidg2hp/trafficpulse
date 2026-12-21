from pulse.vision import scene, inspect_clip


def test_detect():
    hit = inspect_clip(scene("TP304"))
    assert hit["plate"] == "TP304"
    assert inspect_clip(scene(None))["plate"] is None
    assert inspect_clip(scene("TP014", crossing=True)) is None


def test_plate_switch():
    a = list(scene("TP123"))[-1]
    b = list(scene("TP456"))[-1]
    assert inspect_clip([a] * 7 + [b] * 7) is None


def test_multitarget_and_bus():
    from pulse.vision import detect
    import numpy as np

    a = list(scene("TP001"))[-1]
    b = list(scene("TP002"))[-1]
    a[:, 30:137] = b[:, 268:375]
    events = detect([a] * 40)
    assert sorted(e["plate"] for e in events) == ["TP001", "TP002"]
    a[120:171, 30:375] = (32, 172, 240)
    assert detect([a] * 18) == []
