"""Offline detector evaluation. The app never needs access to camera images."""

import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen
from collections import defaultdict
import cv2 as cv
import numpy as np

DATA = Path(__file__).resolve().parents[1] / "data"
SOURCE = "https://huggingface.co/datasets/iisc-aim/BMD-45/resolve/3e3f6a0b4834d282890c34986216c487914c5dff/"
MODEL = "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/object_detection_yolox/object_detection_yolox_2022nov.onnx"
MAPPING = {
    "car": ([0, 1, 2, 3], 2),
    "bus": ([4, 9], 5),
    "truck": ([5], 7),
    "bike": ([11], 1),
    "motorcycle": ([7], 3),
}


def matched(targets, predictions):
    """Match detections in descending confidence order with unused ground truth."""
    available = list(targets)
    hits = 0
    for x, y, w, h in predictions:
        candidates = []
        for i, (a, b, c, d) in enumerate(available):
            area = max(0, min(x + w, a + c) - max(a, x)) * max(
                0, min(y + h, b + d) - max(y, b)
            )
            candidates.append((area / max(1e-9, w * h + c * d - area), i))
        iou, index = max(candidates, default=(0, -1))
        if iou >= 0.5:
            hits += 1
            del available[index]
    return hits


def infer(net, frame):
    height, width = frame.shape[:2]
    scale = 640 / max(height, width)
    canvas = np.full((640, 640, 3), 114, np.uint8)
    scaled = cv.resize(frame, (int(width * scale), int(height * scale)))
    canvas[: scaled.shape[0], : scaled.shape[1]] = scaled
    net.setInput(cv.dnn.blobFromImage(canvas))
    out = net.forward()[0]
    scores = out[:, 4] * out[:, 5:].max(axis=1)
    rows = np.where(scores > 0.35)[0]
    classes = out[rows, 5:].argmax(axis=1)
    grid = []
    for stride in [8, 16, 32]:
        size = 640 // stride
        grid.extend((x, y, stride) for y in range(size) for x in range(size))
    boxes = defaultdict(list)
    conf = defaultdict(list)
    for i, category in zip(rows, classes):
        x, y, s = grid[i]
        cx, cy = (out[i, :2] + [x, y]) * s / scale
        w, h = np.exp(out[i, 2:4]) * s / scale
        boxes[category].append(
            [float(cx - w / 2), float(cy - h / 2), float(w), float(h)]
        )
        conf[category].append(float(scores[i]))
    result = {}
    for label, (_, category) in MAPPING.items():
        kept = cv.dnn.NMSBoxes(boxes[category], conf[category], 0.35, 0.5)
        result[label] = [boxes[category][int(i)] for i in kept]
    return result


def fetch(url, dest, digest=None):
    if not dest.exists():
        with urlopen(url, timeout=120) as r:
            payload = r.read()
        if digest and hashlib.sha256(payload).hexdigest() != digest:
            raise ValueError("Checksum mismatch")
        dest.write_bytes(payload)
    if digest and hashlib.sha256(dest.read_bytes()).hexdigest() != digest:
        raise ValueError(dest)
    return dest


def evaluate(folder):
    folder.mkdir(exist_ok=True, parents=True)
    cv.setNumThreads(2)
    net = cv.dnn.readNetFromONNX(
        str(
            fetch(
                MODEL,
                folder / "model.onnx",
                "c5c2d13e59ae883e6af3b45daea64af4833a4951c92d116ec270d9ddbe998063",
            )
        )
    )
    val = json.loads(
        fetch(
            SOURCE + "BMD-45-Val/_annotations.coco.json",
            folder / "val.json",
            "037749672a059d85b6daaa982e9f2f6b158b959d348e67852d3141c92acc8ea9",
        ).read_text()
    )
    ids = {Path(r["file_name"]).name: r["id"] for r in val["images"]}
    truth = defaultdict(list)
    for a in val["annotations"]:
        truth[a["image_id"]].append(a)
    sample = json.loads((DATA / "bmd-sample.json").read_text())
    totals = {
        k: dict(reference=0, predicted=0, matches=0, abs_error=0) for k in MAPPING
    }
    for path in sample:
        name = Path(path).name
        frame = cv.imread(str(fetch(SOURCE + path, folder / name)))
        if frame is None:
            raise ValueError(name)
        det = infer(net, frame)
        for label, (classes, _) in MAPPING.items():
            target = [
                a["bbox"] for a in truth[ids[name]] if a["category_id"] in classes
            ]
            row = totals[label]
            row["reference"] += len(target)
            row["predicted"] += len(det[label])
            row["matches"] += matched(target, det[label])
            row["abs_error"] += abs(len(target) - len(det[label]))
    for row in totals.values():
        row["count_mae"] = round(row.pop("abs_error") / len(sample), 3)
        for k, den in [("precision", "predicted"), ("recall", "reference")]:
            row[k] = round(row["matches"] / row[den], 3) if row[den] else None
    return dict(
        frames=len(sample),
        confidence=0.35,
        iou=0.5,
        model="OpenCV Zoo YOLOX 2022nov",
        classes=totals,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("cache", type=Path)
    print(json.dumps(evaluate(cli.parse_args().cache), indent=2))
