"""
FastAPI + SQLite WAL Live Starter Template
Pre-wired for zero-signup deployment to durable /data storage on boxfor.ai
and zero-config local development on macOS / Linux / Windows.
"""
from __future__ import annotations

import datetime as dt
import os
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field


def resolve_db_path() -> Path:
    explicit = os.environ.get("SQLITE_DB_PATH")
    if explicit:
        p = Path(explicit)
        p.parent.mkdir(parents=True, exist_ok=True)
        return p
    if os.path.isdir("/data") and os.access("/data", os.W_OK):
        return Path("/data/app.sqlite3")
    local_dir = Path("./data")
    local_dir.mkdir(parents=True, exist_ok=True)
    return local_dir / "app.sqlite3"


DB_PATH = resolve_db_path()


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    conn.execute("PRAGMA busy_timeout=5000;")
    return conn


def init_db() -> None:
    with get_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'open',
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="FastAPI + SQLite WAL Live Starter",
    version="1.0.0",
    lifespan=lifespan,
)


class ItemCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=280)
    status: str = Field(default="open", max_length=40)


@app.get("/health")
def health() -> dict[str, Any]:
    init_db()
    with get_db() as conn:
        journal_mode = conn.execute("PRAGMA journal_mode;").fetchone()[0]
        count = conn.execute("SELECT COUNT(*) FROM items;").fetchone()[0]
    return {
        "ok": True,
        "db_path": str(DB_PATH),
        "persistent_data_mount": str(DB_PATH).startswith("/data/"),
        "sqlite_journal_mode": journal_mode,
        "items_count": count,
    }


@app.get("/api/items")
def list_items() -> dict[str, Any]:
    init_db()
    with get_db() as conn:
        rows = conn.execute(
            "SELECT id, title, status, created_at FROM items ORDER BY id DESC LIMIT 100"
        ).fetchall()
    return {"items": [dict(r) for r in rows], "db_path": str(DB_PATH)}


@app.post("/api/items", status_code=201)
def create_item(payload: ItemCreate) -> dict[str, Any]:
    init_db()
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO items (title, status, created_at) VALUES (?, ?, ?)",
            (payload.title.strip(), payload.status.strip() or "open", now),
        )
        conn.commit()
        item_id = cur.lastrowid
    return {"id": item_id, "title": payload.title.strip(), "status": payload.status, "created_at": now}


@app.delete("/api/items/{item_id}")
def delete_item(item_id: int) -> dict[str, Any]:
    init_db()
    with get_db() as conn:
        cur = conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
        conn.commit()
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Item not found")
    return {"deleted": item_id}


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    h = health()
    badge = "/data NVMe (durable across updates)" if h["persistent_data_mount"] else f"local ({h['db_path']})"
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>FastAPI + SQLite WAL Live Starter</title>
  <style>
    body {{ font: 15px/1.55 system-ui, -apple-system, sans-serif; max-width: 680px; margin: 40px auto; padding: 0 18px; color: #111; background: #fafafa; }}
    .card {{ background: #fff; border: 1px solid #e5e7eb; border-radius: 12px; padding: 20px; box-shadow: 0 1px 2px rgba(0,0,0,.04); margin-bottom: 16px; }}
    code {{ background: #f3f4f6; padding: 2px 6px; border-radius: 5px; font-size: 13px; }}
    form {{ display: flex; gap: 8px; margin-top: 12px; }}
    input {{ flex: 1; padding: 9px 12px; border: 1px solid #d1d5db; border-radius: 8px; font-size: 14px; }}
    button {{ padding: 9px 16px; border: 0; border-radius: 8px; background: #111827; color: #fff; font-weight: 600; cursor: pointer; }}
    ul {{ list-style: none; padding: 0; margin: 12px 0 0; }}
    li {{ display: flex; justify-content: space-between; align-items: center; padding: 8px 0; border-bottom: 1px solid #f3f4f6; }}
    .del {{ background: #fee2e2; color: #991b1b; padding: 4px 10px; font-size: 12px; }}
  </style>
</head>
<body>
  <div class="card">
    <h1 style="margin:0 0 6px;font-size:22px;">FastAPI + SQLite WAL Live Starter</h1>
    <p style="margin:0;color:#4b5563;">SQLite DB: <code>{badge}</code> · Journal: <code>{h['sqlite_journal_mode'].upper()}</code> · Docs: <a href="/docs">/docs</a> · Health: <a href="/health">/health</a></p>
    <form id="f">
      <input id="title" placeholder="Add a durable SQLite item..." required />
      <button type="submit">Save to SQLite</button>
    </form>
    <ul id="list"></ul>
  </div>
  <script>
    async function load() {{
      const r = await fetch('/api/items');
      const d = await r.json();
      const ul = document.getElementById('list');
      ul.innerHTML = d.items.map(i =>
        `<li><span><strong>#${{i.id}}</strong> ${{i.title.replace(/</g,'&lt;')}} <small style="color:#6b7280">(${{i.created_at}})</small></span>` +
        `<button class="del" onclick="delItem(${{i.id}})">Delete</button></li>`
      ).join('') || '<li style="color:#6b7280">No items yet — add one above to test durable SQLite WAL persistence.</li>';
    }}
    async function delItem(id) {{
      await fetch('/api/items/' + id, {{ method: 'DELETE' }});
      load();
    }}
    document.getElementById('f').addEventListener('submit', async (e) => {{
      e.preventDefault();
      const input = document.getElementById('title');
      await fetch('/api/items', {{
        method: 'POST',
        headers: {{ 'Content-Type': 'application/json' }},
        body: JSON.stringify({{ title: input.value }})
      }});
      input.value = '';
      load();
    }});
    load();
  </script>
</body>
</html>"""
