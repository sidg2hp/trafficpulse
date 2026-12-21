from fastapi.testclient import TestClient
from pulse.api import app
from uuid import uuid4
import pytest

client = TestClient(app)


def test_api():
    assert client.get("/replay.json").json()["scheduled"] > 0
    assert client.post("/api/run", json={"demand": 200}).status_code == 422


def test_review(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.sqlite"))
    h = {"X-Session": str(uuid4())}
    rows = client.get("/api/incidents", headers=h).json()
    assert client.get("/api/incidents").status_code == 422
    approve = {"decision": "approved", "note": "Evidence checked"}
    route = "/api/incidents/"
    good = next(x for x in rows if x["plate"])
    bad = next(x for x in rows if not x["plate"])
    assert client.post(route + bad["id"], headers=h, json=approve).status_code == 409
    r = client.post(route + good["id"], headers=h, json=approve).json()
    assert r["challan"].startswith("SIM-")
    assert client.post(route + good["id"], headers=h, json=approve).json() == r
    assert (
        client.post(
            route + good["id"], headers=h, json=dict(approve, decision="rejected")
        ).status_code
        == 409
    )
    assert (
        client.get("/api/incidents", headers={"X-Session": str(uuid4())}).json() == rows
    )
