from fastapi.testclient import TestClient
from pulse.api import app
from uuid import uuid4
import pytest


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "reviews.sqlite"))
    with TestClient(app) as session:
        yield session


def test_schema_ready_before_parallel_first_requests(client):
    import os
    import sqlite3
    from concurrent.futures import ThreadPoolExecutor
    from contextlib import closing
    from threading import Barrier

    if os.environ.get("DATABASE_URL"):
        import psycopg

        db = psycopg.connect(os.environ["DATABASE_URL"])
    else:
        db = sqlite3.connect(os.environ["DB_PATH"])
    with closing(db):
        db.execute("SELECT 1 FROM reviews LIMIT 0")

    headers = {"X-Session": str(uuid4())}
    start = Barrier(2, timeout=5)

    def read(route):
        start.wait()
        response = client.get("/api/" + route, headers=headers)
        assert response.status_code == 200
        return response.json()

    with ThreadPoolExecutor(2) as pool:
        events, audit = pool.map(read, ["incidents", "history"])
    assert events and audit == []


def test_api(client):
    assert client.get("/replay.json").json()["scheduled"] > 0
    assert client.post("/api/run", json={"demand": 200}).status_code == 422


def test_review(client):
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


def test_concurrent_reviews(client):
    from concurrent.futures import ThreadPoolExecutor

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


def test_evidence_and_note_required(client, monkeypatch, tmp_path):
    import pulse.api as api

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
