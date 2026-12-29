"""Deterministic closed-loop experiments. A single in-process SUMO simulation per worker."""

import tempfile
import hashlib
from importlib.metadata import version as package_version
from .forecast import predict
from collections import Counter
from pathlib import Path
from statistics import mean
from typing import Literal
from math import ceil
from pydantic import BaseModel, ConfigDict, Field
import libsumo as traci
import traci.constants as c
from .network import MAIN, EAST, WEST, BYPASS, network
from .controller import Signal
from .demand import write_demand


class Scenario(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    seed: int = Field(default=42, ge=1, le=9999)
    demand: int = Field(default=100, ge=40, le=160)
    incident: bool = True
    ambulance: bool = True
    policy: Literal["priority", "pressure"] = "priority"
    routing: Literal["adaptive", "fixed"] = "adaptive"
    outage: bool = False


def masks(j):
    links = traci.trafficlight.getControlledLinks(j)
    dirs = [
        "EW" if x[0][0].split("_")[0] in EAST.split() + WEST.split() else "NS"
        for x in links
    ]
    # Left turns yield to opposing through traffic. Use SUMO's protected states.
    phases = traci.trafficlight.getAllProgramLogics(j)[0].phases

    def state(d):
        best = max(
            phases,
            key=lambda p: sum(
                ch in "gG" for ch, side in zip(p.state, dirs) if side == d
            ),
        )
        return "".join(
            ch if side == d and ch in "gG" else "r"
            for ch, side in zip(best.state, dirs)
        )

    return {d: state(d) for d in ("EW", "NS")}


def simulate(folder, cfg, times, policy, duration=300):
    traci.start(
        [
            "sumo",
            "-n",
            str(folder / "net.xml"),
            "-r",
            str(folder / "routes.xml"),
            "--seed",
            str(cfg.seed),
            "--no-step-log",
            "--no-warnings",
            "--time-to-teleport",
            "-1",
            "--collision.action",
            "warn",
            "--xml-validation",
            "never",
        ],
    )
    try:
        return drive(cfg, times, policy, duration)
    finally:
        traci.close()


def drive(cfg, times, policy, duration):
    signals = {j: Signal() for j in MAIN}
    states = {j: masks(j) for j in MAIN}
    frames = []
    wait = Counter()
    loss = {}
    finished = {}
    collisions = 0
    traci.junction.subscribeContext(
        "J2",
        c.CMD_GET_VEHICLE_VARIABLE,
        1500,
        [c.VAR_POSITION, c.VAR_SPEED, c.VAR_ANGLE, c.VAR_ROAD_ID, c.VAR_TIMELOSS],
    )
    pressures = [0] * 4
    requests = {}
    rerouted = False
    queue_lengths = [0] * 4
    for t in range(1, duration + 1):
        lights = []
        for i, j in enumerate(MAIN):
            signal = signals[j]
            mode = "fixed" if cfg.outage and 120 <= t < 180 else policy
            phase = signal.tick(
                mode, pressures[i], requests.get(j) if mode == "priority" else None
            )
            mask = states[j][signal.direction]
            if phase == "amber":
                mask = "".join("y" if x != "r" else "r" for x in mask)
            if phase == "red":
                mask = "r" * len(mask)
            traci.trafficlight.setRedYellowGreenState(j, mask)
            lights.append(phase if phase in ("EW", "NS") else "clear")
        traci.simulationStep()
        collisions += traci.simulation.getCollidingVehiclesNumber()
        for uid in traci.simulation.getArrivedIDList():
            if uid in times:
                finished[uid] = t - times[uid][0]
        queue = Counter()
        requests = {}
        vehicles = []
        for uid, v in traci.junction.getContextSubscriptionResults("J2").items():
            x, y = v[c.VAR_POSITION]
            road = v[c.VAR_ROAD_ID]
            speed = v[c.VAR_SPEED]
            kind = times[uid][1] if uid in times else "bus"
            if uid in times:
                loss[uid] = v[c.VAR_TIMELOSS]
                if speed < 0.1:
                    wait[uid] += 1
                    queue[road] += 1
            if (
                kind == "ambulance"
                and road == "WJ1"
                and cfg.routing == "adaptive"
                and not rerouted
                and cfg.incident
                and t < 180
            ):
                if sum(queue_lengths) > 5:
                    traci.vehicle.setRoute(uid, BYPASS.split())
                    rerouted = True
            if kind in ("ambulance", "bus"):
                for j in MAIN:
                    if road.endswith(j) and not road.startswith(":"):
                        if kind == "ambulance" or (
                            j not in requests and abs(x - 200 * int(j[-1])) < 85
                        ):
                            requests[j] = "NS" if road.startswith(("N", "S")) else "EW"
            if t % 2 == 0:
                vehicles.append(
                    [
                        uid,
                        kind,
                        round(x, 1),
                        round(y, 1),
                        round(v[c.VAR_ANGLE]),
                        round(speed, 1),
                    ]
                )
        queue_lengths = []
        for i, j in enumerate(MAIN):
            ew = sum(queue[r] for r in (EAST.split()[i], WEST.split()[3 - i]))
            downstream = queue[EAST.split()[i + 1]] + queue[WEST.split()[4 - i]]
            ns = queue[f"S{i + 1}{j}"] + queue[f"N{i + 1}{j}"]
            pressures[i] = (
                ew - downstream - ns + queue[f"{j}S{i + 1}"] + queue[f"{j}N{i + 1}"]
            )
            queue_lengths.append(ew + ns)
        if t % 2 == 0:
            frames.append(
                dict(t=t, vehicles=vehicles, lights=lights, queues=queue_lengths)
            )
    cross = sorted(wait[u] for u in loss if times[u][2])
    buses = [v for u, v in loss.items() if times[u][1] == "bus"]
    amb = next(
        (finished.get(u) for u, (_, k, _) in times.items() if k == "ambulance"), None
    )
    metrics = dict(
        busDelay=round(mean(buses or [0]), 1),
        wait95=cross[ceil(0.95 * len(cross)) - 1] if cross else 0,
        completed=len(finished),
        unfinished=len(loss) - len(finished),
        pending=len(times) - len(loss),
        ambulanceTime=amb,
        meanDelay=round(mean(loss.values() or [0]), 1),
        collisions=collisions,
        rerouted=rerouted,
    )
    forecast = predict(frames, cfg.demand, policy)
    return dict(policy=policy, metrics=metrics, frames=frames, forecast=forecast)


def experiment(cfg):
    with tempfile.TemporaryDirectory() as d:
        folder = Path(d)
        network(folder)
        times = write_demand(cfg, folder, 300)
        runs = [simulate(folder, cfg, times, p) for p in ("fixed", cfg.policy)]
        version = package_version("eclipse-sumo")
        fingerprint = hashlib.sha256(
            (cfg.model_dump_json() + version + "v2").encode()
            + (folder / "routes.xml").read_bytes()
        ).hexdigest()[:12]
        return dict(
            id=fingerprint,
            version=version,
            config=cfg.model_dump(),
            runs=runs,
            scheduled=len(times),
        )
