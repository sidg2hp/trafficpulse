from pulse.bmd import matched, infer
import numpy as np


def test_one_object_cannot_match_twice():
    assert matched([[0, 0, 10, 10]], [[0, 0, 8, 8], [0, 0, 9, 9]]) == 1
    assert matched([[0, 0, 10, 10]], [[0, 0, 4, 4]]) == 0
    assert matched([], []) == 0


def test_filter_and_suppress():
    class Detector:
        def setInput(self, blob):
            assert blob.shape == (1, 3, 640, 640)

        def forward(self):
            out = np.zeros((1, 8400, 85), np.float32)
            out[0, :2, 4] = 1
            out[0, :2, 7] = 1
            out[0, 0, 0] = 1
            return out

    assert len(infer(Detector(), np.zeros((360, 640, 3), np.uint8))["car"]) == 1
