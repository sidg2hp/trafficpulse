"""Compare a shallow regression tree and persistence on independent SUMO traces."""

from pathlib import Path
from statistics import mean
import json

MODEL = Path(__file__).resolve().parents[1] / "data" / "forecast.json"


def fit_tree(data, depth=3):
    if depth == 0 or len(data) < 12:
        return mean(y for _, y in data)
    best = None
    for i in range(len(data[0][0])):
        order = sorted(data, key=lambda t: t[0][i])
        total = sum(v for _, v in order)
        left = 0
        for k, (x, y) in enumerate(order[:-1], 1):
            left += y
            if k < 5 or len(order) - k < 5 or x[i] == order[k][0][i]:
                continue
            gain = left * left / k + (total - left) ** 2 / (len(order) - k)
            if best is None or gain > best[0]:
                best = (gain, i, x[i], order[:k], order[k:])
    if best is None:
        return mean(y for _, y in data)
    _, i, threshold, a, b = best
    return [i, threshold, fit_tree(a, depth - 1), fit_tree(b, depth - 1)]


def estimate(tree, x):
    while isinstance(tree, list):
        i, target, left, right = tree
        tree = left if x[i] <= target else right
    return tree


def features(frames, demand, policy, i):
    return [
        frames[-1]["queues"][i],
        mean(f["queues"][i] for f in frames[-15:]),
        demand,
        i,
        int(policy == "fixed"),
    ]


def predict(frames, demand, policy):
    model = json.loads(MODEL.read_text()) if MODEL.exists() else {}
    results = []
    for m in (5, 15):
        rec = model.get(str(m), {})
        selected = rec.get("selected", "persistence")
        values = [features(frames, demand, policy, i) for i in range(4)]
        q = [
            round(estimate(rec["tree"], x)) if selected == "tree" else x[0]
            for x in values
        ]
        results.append(dict(minutes=m, queues=q, method=selected))
    return results
