from pulse.network import network
from xml.etree.ElementTree import parse


def test_restricted_lane(tmp_path):
    doc = parse(network(tmp_path))
    lane = doc.find(".//lane[@id='J2J3_0']")
    assert lane.get("allow") == "bus"
