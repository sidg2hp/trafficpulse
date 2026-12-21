from random import Random
from xml.etree.ElementTree import Element, SubElement, ElementTree
from .network import EAST, WEST


def write_demand(cfg, folder, duration):
    rng = Random(cfg.seed)
    root = Element("routes")
    for kind, length in [
        ("car", 4.6),
        ("bus", 11),
        ("ambulance", 5.4),
        ("obstruction", 5),
    ]:
        # Passenger class for ambulance: no implicit privileges or blue-light device.
        SubElement(
            root,
            "vType",
            id=kind,
            length=str(length),
            sigma="0",
            speedFactor="1",
            speedDev="0",
        )
    times = {}

    def add(kind, t, route, edge=False):
        uid = f"{kind[0]}{len(times)}"
        v = SubElement(
            root,
            "vehicle",
            id=uid,
            type=kind,
            depart=str(t),
            departLane="best",
            departSpeed="max",
        )
        SubElement(v, "route", edges=route)
        if kind == "obstruction":
            SubElement(v, "stop", lane="J2J3_0", endPos="130", until="180")
        else:
            times[uid] = (t, kind, edge)

    for t in range(duration):
        if cfg.incident and t == 60:
            # Park a synthetic obstruction on the eastbound outer lane.
            v = SubElement(
                root,
                "vehicle",
                id="blocked",
                type="obstruction",
                depart="60",
                departLane="0",
                departPos="130",
                departSpeed="0",
            )
            SubElement(v, "route", edges="J2J3 J3J4 J4E")
            SubElement(v, "stop", lane="J2J3_0", endPos="130", until="180")
        if cfg.ambulance and t == 80:
            add("ambulance", t, EAST)
        if t % 50 == 10:
            add("bus", t, EAST)
        for path, p in [(EAST, 0.49), (WEST, 0.31)]:
            if rng.random() < p * cfg.demand / 100:
                add("car", t, path)
        for i in range(1, 5):
            for a, b in [("S", "T"), ("T", "S")]:
                if rng.random() < 0.08 * cfg.demand / 100:
                    via = [f"{a}{i}", f"J{i}", f"N{i}", f"{b}{i}"]
                    if a == "T":
                        via[1:3] = via[2:0:-1]
                    add("car", t, " ".join(u + v for u, v in zip(via, via[1:])), True)
    ElementTree(root).write(folder / "routes.xml")
    return times
