from pathlib import Path
import os, json, sqlite3, time, threading
from contextlib import asynccontextmanager, closing, contextmanager
from uuid import UUID
from typing import Literal
from fastapi import FastAPI, HTTPException, Header, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.gzip import GZipMiddleware
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from .engine import Scenario, experiment

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def connect(uri):
    if uri:
        import psycopg

        return psycopg.connect(uri)
    return sqlite3.connect(os.getenv("DB_PATH", "cases.sqlite"), timeout=10)


def prepare_reviews():
    uri = os.getenv("DATABASE_URL")
    with closing(connect(uri)) as db:
        if uri:
            # Separate two-key lock namespace from the one-key session locks.
            db.execute("SELECT pg_advisory_xact_lock(8010, 1)")
        db.execute(
            "CREATE TABLE IF NOT EXISTS reviews (sid TEXT, incident TEXT, stamp BIGINT, payload TEXT, PRIMARY KEY(sid,incident,stamp))"
        )
        db.commit()


@asynccontextmanager
async def lifespan(app):
    await run_in_threadpool(prepare_reviews)
    yield


app = FastAPI(title="TrafficPulse", lifespan=lifespan)
app.add_middleware(GZipMiddleware, minimum_size=2000, compresslevel=4)
capacity = threading.BoundedSemaphore(1)
cases = json.loads((DATA / "incidents.json").read_text())


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/replay.json")
def replay():
    return FileResponse(DATA / "replay.json")


@app.get("/report.json")
def report():
    return FileResponse(DATA / "report.json")


@app.post("/api/run")
def run(cfg: Scenario):
    if not capacity.acquire(False):
        raise HTTPException(429, "Simulator busy. Choose replay or retry shortly.")
    try:
        return experiment(cfg)
    finally:
        capacity.release()


@app.websocket("/api/live")
async def live(ws: WebSocket):
    await ws.accept()
    try:
        cfg = Scenario.model_validate_json(await ws.receive_text())
        await ws.send_json({"state": "running"})
        result = await run_in_threadpool(run, cfg)
        for r in result["runs"]:
            for f in r.pop("frames"):
                await ws.send_json({"policy": r["policy"], "frame": f})
        await ws.send_json({"state": "complete", "summary": result})
        await ws.close()
    except WebSocketDisconnect:
        pass
    except (ValueError, HTTPException):
        await ws.close(code=1008)


class Review(BaseModel):
    decision: Literal["flagged", "approved", "rejected"]
    note: str = Field(max_length=400, pattern=r"\S")


@contextmanager
def store(session):
    uri = os.getenv("DATABASE_URL")
    db = connect(uri)

    def execute(sql, args=()):
        return db.execute(sql.replace("?", "%s") if uri else sql, args)

    try:
        if not uri:
            execute("BEGIN IMMEDIATE")
        if uri:
            execute("SELECT pg_advisory_xact_lock(?)", (session.int % (2**63 - 1),))
        execute(
            "DELETE FROM reviews WHERE stamp < ?", (time.time_ns() - 86400 * 10**9,)
        )
        history = [
            json.loads(row[0])
            for row in execute(
                "SELECT payload FROM reviews WHERE sid=? ORDER BY stamp",
                (str(session),),
            )
        ]
        yield history, execute
        db.commit()
    finally:
        db.close()


@app.get("/api/incidents")
def incidents(x_session: UUID = Header()):
    with store(x_session) as (history, _):
        return list({c["id"]: c for c in cases + history}.values())


@app.get("/api/history")
def audit(x_session: UUID = Header()):
    with store(x_session) as (history, _):
        return history


@app.post("/api/incidents/{uid}")
def review(uid: str, body: Review, x_session: UUID = Header()):
    with store(x_session) as (history, execute):
        row = {c["id"]: c for c in cases + history}.get(uid)
        if not row:
            raise HTTPException(404, "Unknown event")
        if row["status"] == body.decision and row["note"] == body.note:
            return row
        if row["status"] in ("approved", "rejected"):
            raise HTTPException(409, "Review closed")
        if (
            body.decision == "approved"
            and not (DATA / row["clip"].lstrip("/")).is_file()
        ):
            raise HTTPException(409, "Evidence unavailable")
        if body.decision == "approved" and not row["plate"]:
            raise HTTPException(409, "Unreadable plate")
        stamp = time.time_ns()
        updated = dict(
            row,
            status=body.decision,
            note=body.note,
            reviewedAt=stamp // 1000000,
            challan=f"SIM-{uid}-{str(x_session)[:8]}"
            if body.decision == "approved"
            else None,
        )
        execute(
            "INSERT INTO reviews VALUES(?,?,?,?)",
            (str(x_session), uid, stamp, json.dumps(updated)),
        )
        return updated


app.mount("/clips", StaticFiles(directory=DATA / "clips"))
if (ROOT / "web/dist").is_dir():
    app.mount("/", StaticFiles(directory=ROOT / "web/dist", html=True))
