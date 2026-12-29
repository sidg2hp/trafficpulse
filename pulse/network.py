"""Generate an abstract 1 km corridor with a northern bypass."""

from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, ElementTree
import os
import shutil
import subprocess

MAIN = [f"J{i}" for i in range(1, 5)]
EAST = "WJ1 J1J2 J2J3 J3J4 J4E"
WEST = "EJ4 J4J3 J3J2 J2J1 J1W"
BYPASS = "WJ1 J1N1 N1N2 N2N3 N3N4 N4J4 J4E"


def network(folder: Path):
    if source := os.environ.get("CORRIDOR_NET"):
        return shutil.copyfile(Path(source), folder / "net.xml")
    nodes, edges = Element("nodes"), Element("edges")

    def node(name, x, y):
        SubElement(
            nodes,
            "node",
            id=name,
            x=str(x),
            y=str(y),
            type="traffic_light" if name in MAIN else "priority",
        )

    def road(a, b, n=1):
        for u, v in [(a, b), (b, a)]:
            edge = SubElement(
                edges,
                "edge",
                id=u + v,
                **{"from": u, "to": v},
                numLanes=str(n),
                speed="13.9",
                priority=str(n),
            )
            if u + v == "J2J3":
                SubElement(edge, "lane", index="0", allow="bus")

    node("W", 0, 200)
    node("E", 1000, 200)
    last = "W"
    for i, j in enumerate(MAIN, 1):
        north, south = f"N{i}", f"S{i}"
        node(j, 200 * i, 200)
        node(north, 200 * i, 360)
        node(south, 200 * i, 0)
        node(f"T{i}", 200 * i, 400)
        road(south, j)
        road(j, north)
        road(north, f"T{i}")
        road(last, j, 2)
        if i > 1:
            road(f"N{i - 1}", north)
        last = j
    road(last, "E", 2)
    ElementTree(nodes).write(folder / "nodes.xml")
    ElementTree(edges).write(folder / "edges.xml")
    subprocess.run(
        [
            "netconvert",
            "-n",
            "nodes.xml",
            "-e",
            "edges.xml",
            "--no-turnarounds",
            "--offset.disable-normalization",
            "-o",
            "net.xml",
        ],
        cwd=folder,
        timeout=15,
        check=True,
        stdout=subprocess.DEVNULL,
    )
    return folder / "net.xml"
