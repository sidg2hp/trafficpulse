"""Generate paired comparisons without selecting a favourable seed."""

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from random import Random
from statistics import mean
import json
from .engine import Scenario, experiment


def summary(values):
    rng = Random(31)
    samples = sorted(mean(rng.choices(values, k=len(values))) for _ in range(2000))
    return {
        "mean": round(mean(values), 2),
        "low": round(samples[49], 2),
        "high": round(samples[1949], 2),
        "n": len(values),
    }


def measure(cfg):
    result = experiment(cfg)
    base, controlled = result.pop("runs")
    return {**result, "fixed": base["metrics"], "candidate": controlled["metrics"]}


def report():
    jobs = [
        Scenario(seed=i, policy=p, routing=r)
        for i in range(301, 309)
        for p, r in [
            ("priority", "fixed"),
            ("priority", "adaptive"),
            ("pressure", "adaptive"),
        ]
    ]
    with ProcessPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(measure, jobs))
    comparisons = {}
    for i, key in enumerate(
        ["priority_fixed_route", "priority_adaptive_route", "pressure_adaptive_route"]
    ):
        paired = rows[i::3]
        comparisons[key] = {}
        for metric in (
            "busDelay",
            "wait95",
            "completed",
            "pending",
            "unfinished",
            "ambulanceTime",
            "meanDelay",
        ):
            diff = [
                a["candidate"][metric] - a["fixed"][metric]
                for a in paired
                if None not in (a["candidate"][metric], a["fixed"][metric])
            ]
            comparisons[key][metric] = summary(diff) if diff else None
    return dict(
        description="Candidate minus fixed timing, 95% percentile bootstrap across paired seeds. Travel times include only complete ambulance pairs.",
        comparisons=comparisons,
        rows=rows,
    )


if __name__ == "__main__":
    folder = Path(__file__).resolve().parents[1] / "data"
    (folder / "report.json").write_text(json.dumps(report(), indent=2) + "\n")
    (folder / "replay.json").write_text(
        json.dumps(experiment(Scenario()), separators=(",", ":"))
    )
