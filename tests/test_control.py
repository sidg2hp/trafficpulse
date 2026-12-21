from pulse.controller import Signal


def test_clearance_and_cap():
    s = Signal()
    seq = [s.tick("priority", 10, "EW") for _ in range(70)]
    assert seq[:49] == ["EW"] * 44 + ["amber"] * 3 + ["red"] * 2
    assert seq[49:61] == ["NS"] * 12


def test_lost_sensors():
    s = Signal()
    assert [s.tick("fixed", 0, "NS") for _ in range(60)].count("red") == 4
