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


def test_concurrent_reviews(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor

    monkeypatch.setenv("DB_PATH", str(tmp_path / "races.sqlite"))
    h = {"X-Session": str(uuid4())}

    def decide(action):
        return client.post(
            "/api/incidents/EV-01",
            headers=h,
            json={"decision": action, "note": "checked"},
        ).status_code

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(decide, ["approved", "rejected"])) == [200, 409]
    assert len(client.get("/api/history", headers=h).json()) == 1


def test_evidence_and_note_required(monkeypatch, tmp_path):
    import pulse.api as api

    monkeypatch.setenv("DB_PATH", str(tmp_path / "notes.sqlite"))
    h = {"X-Session": str(uuid4())}
    assert (
        client.post(
            "/api/incidents/EV-01",
            headers=h,
            json={"decision": "approved", "note": "  "},
        ).status_code
        == 422
    )
    monkeypatch.setattr(api, "DATA", tmp_path)
    assert (
        client.post(
            "/api/incidents/EV-01",
            headers=h,
            json={"decision": "approved", "note": "checked"},
        ).status_code
        == 409
    )
