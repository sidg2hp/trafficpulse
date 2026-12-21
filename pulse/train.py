"""Rebuild with python -m pulse.train. Each seed is a separate simulation."""

from concurrent.futures import ProcessPoolExecutor
from tempfile import TemporaryDirectory
from statistics import mean
from pathlib import Path
import json
from .forecast import fit_tree, features, estimate, MODEL
from .engine import Scenario, network, write_demand, simulate


def sample(args):
    seed, level, policy = args
    cfg = Scenario(seed=seed, demand=level)
    with TemporaryDirectory() as d:
        folder = Path(d)
        network(folder)
        times = write_demand(cfg, folder, 1320)
        frames = simulate(folder, cfg, times, policy, 1320)["frames"]
        return {
            m: [
                (
                    features(frames[:k], level, policy, i),
                    frames[k - 1 + m * 30]["queues"][i],
                )
                for i in range(4)
                for k in range(30, 211, 15)
            ]
            for m in [5, 15]
        }


if __name__ == "__main__":
    tasks = [
        (1000 + i * 10 + j, level, policy)
        for i, level in enumerate([60, 100, 130, 85, 115, 90, 120])
        for j, policy in enumerate(["priority", "fixed", "pressure"])
    ]
    with ProcessPoolExecutor(max_workers=3) as pool:
        data = list(pool.map(sample, tasks))
    result = {}
    for m in (5, 15):
        rows = lambda batch: [pair for s in batch for pair in s[m]]
        tree = fit_tree(rows(data[:9]))

        def score(batch):
            values = rows(batch)
            return {
                method: round(mean(abs(fn(x) - y) for x, y in values), 3)
                for method, fn in [
                    ("tree", lambda x: round(estimate(tree, x))),
                    ("persistence", lambda x: x[0]),
                ]
            }

        val = score(data[9:15])
        result[m] = dict(
            tree=tree,
            validation=val,
            test=score(data[15:]),
            selected=min(val, key=val.get),
        )
    MODEL.write_text(json.dumps(result, indent=2) + "\n")
