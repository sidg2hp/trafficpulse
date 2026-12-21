"""Controlled synthetic camera benchmark. No real plates or camera uploads."""

import cv2 as cv
import numpy as np
from PIL import Image
from pathlib import Path
import json

DATA = Path(__file__).resolve().parents[1] / "data"
LANE = np.array([(0, 100), (480, 100), (480, 188), (0, 188)], np.int32)


def glyph(char):
    mask = np.zeros((20, 14), np.uint8)
    cv.putText(mask, char, (1, 16), cv.FONT_HERSHEY_SIMPLEX, 0.55, 255, 1, cv.LINE_AA)
    return mask


def scene(reg, crossing=False):
    for t in range(24):
        img = np.full((240, 480, 3), (38, 46, 56), np.uint8)
        cv.fillPoly(img, [LANE], (100, 63, 51))
        for x in range(0, 480, 70):
            cv.line(img, (x, 99), (x + 38, 99), (210, 208, 204), 2)
        cv.putText(
            img, "BUS ONLY", (14, 157), cv.FONT_HERSHEY_SIMPLEX, 0.7, (216, 165, 145), 2
        )
        cv.putText(
            img,
            f"CAM 03    SIMULATION    +{t / 5:.1f}s",
            (16, 222),
            cv.FONT_HERSHEY_SIMPLEX,
            0.48,
            (206, 215, 224),
            1,
            cv.LINE_AA,
        )
        x = 125 + int(min(t, 11) * 13)
        y = 10 + 7 * t if crossing else min(120, 40 + 10 * t)
        cv.rectangle(img, (x, y), (x + 106, y + 50), (32, 172, 240), -1)
        cv.rectangle(img, (x + 9, y + 4), (x + 97, y + 18), (47, 56, 69), -1)
        if reg:
            for k, ch in enumerate(reg):
                mask = glyph(ch)
                img[y + 23 : y + 43, x + 18 + 14 * k : x + 32 + 14 * k] = (
                    255 - mask[:, :, None]
                )
        yield img


TEMPLATES = {ch: glyph(ch) for ch in "TP0123456789"}


def decode(img, x, y):
    templates = TEMPLATES
    chars = []
    scores = []
    gray = 255 - cv.cvtColor(img, cv.COLOR_BGR2GRAY)
    for k in range(5):
        sample = gray[y + 23 : y + 43, x + 18 + 14 * k : x + 32 + 14 * k]
        if sample.shape != (20, 14):
            return dict(plate=None, confidence=0)
        score, ch = max(
            (
                float(cv.matchTemplate(sample, template, cv.TM_CCOEFF_NORMED)[0, 0]),
                ch,
            )
            for ch, template in templates.items()
        )
        scores.append(score)
        chars.append(ch)
    confidence = round(max(0, min(scores)), 3)
    return dict(
        plate="".join(chars) if confidence > 0.85 else None, confidence=confidence
    )


def detect(frames):
    """Track coloured fixture vehicles by proximity and recognised identity."""
    active = []
    events = []
    emitted = set()
    for t, img in enumerate(frames):
        components, _ = cv.findContours(
            cv.inRange(
                cv.cvtColor(img, cv.COLOR_BGR2HSV), (15, 180, 110), (25, 255, 255)
            ),
            cv.RETR_EXTERNAL,
            cv.CHAIN_APPROX_SIMPLE,
        )
        current = []
        for contour in components:
            x, y, w, h = cv.boundingRect(contour)
            if w < 70 or h < 35:
                continue
            kind = "bus" if w / h > 2.8 else "car"
            point = (x + w / 2, y + h / 2)
            reg = decode(img, x, y)
            plate = reg["plate"]
            candidates = [
                (np.linalg.norm(np.subtract(tr["trajectory"][-1], point)), i)
                for i, tr in enumerate(active)
                if tr["plate"] == plate and tr["kind"] == kind
            ]
            distance, idx = min(candidates, default=(1000, None))
            # Only widen the jitter tolerance for an unambiguous match.
            if distance < (42 if len(candidates) == 1 else 30):
                track = active.pop(idx)
            else:
                track = dict(**reg, kind=kind, trajectory=[], dwell=0, start=t)
            current.append(track)
            track["trajectory"].append(point)
            inside = cv.pointPolygonTest(LANE, point, False) >= 0
            track["dwell"] = track["dwell"] + 1 if inside else 0
            if track["dwell"] != 14 or kind == "bus":
                continue
            if plate and plate in emitted:
                continue
            if plate:
                emitted.add(plate)
            events.append(
                dict(**reg, kind=kind, track=track["trajectory"][:], endFrame=t)
            )
        active = current
    return events


def inspect_clip(frames):
    return next(iter(detect(frames)), None)


def build():
    events = []
    for i, plate in enumerate(["TP304", None, "TP871", "TP026"]):
        frames = list(scene(plate))
        detection = inspect_clip(frames)
        file = f"event-{i}.gif"
        images = [Image.fromarray(img[:, :, ::-1]) for img in frames]
        images[0].save(
            DATA / "clips" / file,
            save_all=True,
            append_images=images[1:],
            duration=200,
            loop=0,
        )
        events.append(
            dict(
                id=f"EV-0{i + 1}",
                **detection,
                reason="Bus lane occupied for at least 2.8 s",
                clip="/clips/" + file,
                at=70 + i * 26,
                status="pending",
                note="",
                challan=None,
            )
        )
    (DATA / "incidents.json").write_text(json.dumps(events, indent=2) + "\n")


if __name__ == "__main__":
    build()
