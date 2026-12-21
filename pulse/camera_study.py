"""Stress the fixture tracker on single-event clips with known ground truth."""

import json
import random

import cv2 as cv
import numpy as np

from .vision import detect, scene


def disturb(frames, condition):
    for t, frame in enumerate(frames):
        if condition == "dark":
            frame = cv.convertScaleAbs(frame, alpha=0.65)
        elif condition == "occlusion" and 12 <= t <= 14:
            frame = frame.copy()
            frame[:, 235:380] = (38, 46, 56)
        elif condition == "jitter":
            # Shift the whole sensor frame while leaving the configured ROI fixed.
            shift = 12 if t % 2 else -12
            frame = cv.warpAffine(
                frame, np.float32([[1, 0, shift], [0, 1, 0]]), (480, 240)
            )
        elif condition == "blur":
            frame = cv.GaussianBlur(frame, (5, 5), 1.2)
        yield frame


def evaluate(plates=10):
    result = {}
    numbers = random.Random(410).sample(range(1000), plates)
    for condition in ("clean", "dark", "occlusion", "jitter", "blur"):
        row = dict(
            positive=0,
            negative=0,
            detected=0,
            false_alerts=0,
            duplicates=0,
            readable=0,
            exact=0,
            unreadable_preserved=0,
            wrong_nonempty=0,
        )
        for number in numbers:
            reg = f"TP{number:03d}"
            for case in ("violation", "unreadable", "crossing", "brief"):
                plate = None if case == "unreadable" else reg
                frames = list(scene(plate, crossing=case == "crossing"))
                if case == "brief":
                    frames = frames[:16]
                hits = detect(disturb(frames, condition))
                if case in ("brief", "crossing"):
                    row["negative"] += 1
                    row["false_alerts"] += len(hits)
                    continue
                row["positive"] += 1
                row["readable"] += int(plate is not None)
                if hits:
                    row["detected"] += 1
                    row["duplicates"] += len(hits) - 1
                    read = hits[0]["plate"]
                    row["exact"] += int(plate is not None and read == plate)
                    row["unreadable_preserved"] += int(plate is None and read is None)
                    row["wrong_nonempty"] += int(read is not None and read != plate)
        result[condition] = row
    return result


if __name__ == "__main__":
    cv.setNumThreads(1)
    print(json.dumps(evaluate(), indent=2))
