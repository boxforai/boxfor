"""Reference Workload A: Stateful FastAPI + SQLite WAL + Outbound HTTPS probe."""
from __future__ import annotations

import os
import sqlite3
import time
import urllib.request
from pathlib import Path
from fastapi import FastAPI
from pydantic import BaseModel

DATA_DIR = Path("/data") if os.access("/data", os.W_OK) else Path("./data")
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = Path(os.environ.get("SQLITE_DB_PATH", str(DATA_DIR / "benchmark.sqlite3")))

app = FastAPI(title="Agent Hosting Benchmark — FastAPI + SQLite WAL")


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY AUTOINCREMENT, note TEXT NOT NULL, created_at REAL NOT NULL)"
    )
    return conn


class EventIn(BaseModel):
    note: str


@app.get("/health")
def health() -> dict:
    with get_conn() as conn:
        mode = conn.execute("PRAGMA journal_mode;").fetchone()[0]
        count = conn.execute("SELECT COUNT(*) FROM events;").fetchone()[0]
    return {
        "ok": True,
        "db_path": str(DB_PATH),
        "journal_mode": mode,
        "events_count": count,
    }


@app.post("/events")
def add_event(payload: EventIn) -> dict:
    with get_conn() as conn:
        cur = conn.execute("INSERT INTO events (note, created_at) VALUES (?, ?)", (payload.note, time.time()))
        conn.commit()
        return {"id": cur.lastrowid, "note": payload.note}


@app.get("/probe-outbound")
def probe_outbound() -> dict:
    req = urllib.request.Request("https://example.com", method="HEAD")
    with urllib.request.urlopen(req, timeout=5) as resp:
        return {"outbound_https": True, "status": resp.status}
