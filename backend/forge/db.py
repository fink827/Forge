"""SQLite persistence: projects, immutable design versions, chat transcript, saved components."""
from __future__ import annotations

import json
import os
import sqlite3
import threading
import time
import uuid
from contextlib import contextmanager
from typing import Any

DB_PATH = os.environ.get("FORGE_DB", os.path.join(os.path.dirname(__file__), "..", "data", "forge.db"))
_lock = threading.Lock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS projects (
  id TEXT PRIMARY KEY, name TEXT NOT NULL, created_at REAL NOT NULL, updated_at REAL NOT NULL,
  head_version_id TEXT
);
CREATE TABLE IF NOT EXISTS versions (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  parent_id TEXT, number INTEGER NOT NULL, spec_json TEXT NOT NULL, summary_json TEXT,
  message TEXT, source TEXT NOT NULL, created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_versions_project ON versions(project_id, number);
CREATE TABLE IF NOT EXISTS messages (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  role TEXT NOT NULL, content TEXT NOT NULL, version_id TEXT, meta_json TEXT, created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_messages_project ON messages(project_id, created_at);
CREATE TABLE IF NOT EXISTS thumbnails (
  spec_hash TEXT PRIMARY KEY, svg TEXT NOT NULL, created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS fea_runs (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  version_id TEXT NOT NULL, summary_json TEXT NOT NULL, created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_fea_version ON fea_runs(version_id, created_at);
CREATE TABLE IF NOT EXISTS shares (
  token TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  version_id TEXT NOT NULL, created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_shares_project ON shares(project_id, created_at);
CREATE TABLE IF NOT EXISTS components (
  id TEXT PRIMARY KEY, name TEXT NOT NULL, spec_json TEXT NOT NULL, summary_json TEXT,
  created_at REAL NOT NULL
);
"""


def _uid() -> str:
    return uuid.uuid4().hex[:12]


@contextmanager
def conn():
    os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
    with _lock:
        c = sqlite3.connect(DB_PATH)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys = ON")
        try:
            yield c
            c.commit()
        finally:
            c.close()


def init() -> None:
    with conn() as c:
        c.executescript(SCHEMA)
        # migration: per-browser anonymous workspaces (owner) for public deployments
        for table in ("projects", "components"):
            cols = {r["name"] for r in c.execute(f"PRAGMA table_info({table})")}
            if "owner" not in cols:
                c.execute(f"ALTER TABLE {table} ADD COLUMN owner TEXT NOT NULL DEFAULT 'local'")
        c.execute("CREATE INDEX IF NOT EXISTS idx_projects_owner ON projects(owner, updated_at)")


def _version_row(r: sqlite3.Row) -> dict:
    return {"id": r["id"], "project_id": r["project_id"], "parent_id": r["parent_id"],
            "number": r["number"], "spec": json.loads(r["spec_json"]),
            "summary": json.loads(r["summary_json"]) if r["summary_json"] else None,
            "message": r["message"], "source": r["source"], "created_at": r["created_at"]}


def create_project(name: str, owner: str = "local") -> dict:
    pid, now = _uid(), time.time()
    with conn() as c:
        c.execute("INSERT INTO projects (id, name, created_at, updated_at, head_version_id, owner) "
                  "VALUES (?,?,?,?,NULL,?)", (pid, name, now, now, owner))
    return get_project(pid)


def count_projects(owner: str) -> int:
    with conn() as c:
        return c.execute("SELECT COUNT(*) FROM projects WHERE owner = ?", (owner,)).fetchone()[0]


def list_projects(owner: str = "local") -> list[dict]:
    with conn() as c:
        rows = c.execute("""
          SELECT p.*, v.spec_json, v.summary_json, v.number,
                 (SELECT COUNT(*) FROM versions WHERE project_id = p.id) AS n_versions
          FROM projects p LEFT JOIN versions v ON v.id = p.head_version_id
          WHERE p.owner = ?
          ORDER BY p.updated_at DESC""", (owner,)).fetchall()
    out = []
    for r in rows:
        spec = json.loads(r["spec_json"]) if r["spec_json"] else None
        out.append({"id": r["id"], "name": r["name"], "created_at": r["created_at"],
                    "updated_at": r["updated_at"], "head_version_id": r["head_version_id"],
                    "template": spec["template"] if spec else None,
                    "summary": json.loads(r["summary_json"]) if r["summary_json"] else None,
                    "versions": r["n_versions"]})
    return out


def get_project(pid: str) -> dict | None:
    with conn() as c:
        p = c.execute("SELECT * FROM projects WHERE id = ?", (pid,)).fetchone()
        if not p:
            return None
        vs = c.execute("SELECT * FROM versions WHERE project_id = ? ORDER BY number", (pid,)).fetchall()
        ms = c.execute("SELECT * FROM messages WHERE project_id = ? ORDER BY created_at", (pid,)).fetchall()
    return {
        "id": p["id"], "name": p["name"], "owner": p["owner"],
        "created_at": p["created_at"], "updated_at": p["updated_at"],
        "head_version_id": p["head_version_id"],
        "versions": [_version_row(v) for v in vs],
        "messages": [{"id": m["id"], "role": m["role"], "content": m["content"],
                      "version_id": m["version_id"],
                      "meta": json.loads(m["meta_json"]) if m["meta_json"] else None,
                      "created_at": m["created_at"]} for m in ms],
    }


def rename_project(pid: str, name: str) -> None:
    with conn() as c:
        c.execute("UPDATE projects SET name = ?, updated_at = ? WHERE id = ?", (name, time.time(), pid))


def delete_project(pid: str) -> None:
    with conn() as c:
        c.execute("DELETE FROM projects WHERE id = ?", (pid,))


def add_version(pid: str, spec: dict, summary: dict | None, message: str, source: str,
                parent_id: str | None) -> dict:
    vid, now = _uid(), time.time()
    with conn() as c:
        n = c.execute("SELECT COALESCE(MAX(number), 0) + 1 FROM versions WHERE project_id = ?",
                      (pid,)).fetchone()[0]
        c.execute("INSERT INTO versions VALUES (?,?,?,?,?,?,?,?,?)",
                  (vid, pid, parent_id, n, json.dumps(spec), json.dumps(summary) if summary else None,
                   message, source, now))
        c.execute("UPDATE projects SET head_version_id = ?, updated_at = ? WHERE id = ?", (vid, now, pid))
    return get_version(vid)


def set_head(pid: str, vid: str) -> None:
    with conn() as c:
        c.execute("UPDATE projects SET head_version_id = ?, updated_at = ? WHERE id = ?",
                  (vid, time.time(), pid))


def get_version(vid: str) -> dict | None:
    with conn() as c:
        r = c.execute("SELECT * FROM versions WHERE id = ?", (vid,)).fetchone()
    return _version_row(r) if r else None


def add_message(pid: str, role: str, content: str, version_id: str | None = None,
                meta: dict | None = None) -> dict:
    mid, now = _uid(), time.time()
    with conn() as c:
        c.execute("INSERT INTO messages VALUES (?,?,?,?,?,?,?)",
                  (mid, pid, role, content, version_id, json.dumps(meta) if meta else None, now))
    return {"id": mid, "role": role, "content": content, "version_id": version_id, "meta": meta,
            "created_at": now}


def recent_messages(pid: str, n: int = 10) -> list[dict]:
    with conn() as c:
        rows = c.execute("SELECT role, content FROM messages WHERE project_id = ? "
                         "ORDER BY created_at DESC LIMIT ?", (pid, n)).fetchall()
    return [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]


def save_component(name: str, spec: dict, summary: dict | None, owner: str = "local") -> dict:
    cid, now = _uid(), time.time()
    with conn() as c:
        c.execute("INSERT INTO components (id, name, spec_json, summary_json, created_at, owner) "
                  "VALUES (?,?,?,?,?,?)",
                  (cid, name, json.dumps(spec), json.dumps(summary) if summary else None, now, owner))
    return {"id": cid, "name": name, "spec": spec, "summary": summary, "created_at": now}


def list_components(owner: str = "local") -> list[dict]:
    with conn() as c:
        rows = c.execute("SELECT * FROM components WHERE owner = ? ORDER BY created_at DESC",
                         (owner,)).fetchall()
    return [{"id": r["id"], "name": r["name"], "spec": json.loads(r["spec_json"]),
             "summary": json.loads(r["summary_json"]) if r["summary_json"] else None,
             "created_at": r["created_at"]} for r in rows]


def delete_component(cid: str, owner: str = "local") -> None:
    with conn() as c:
        c.execute("DELETE FROM components WHERE id = ? AND owner = ?", (cid, owner))


def get_thumbnail(spec_hash: str) -> str | None:
    with conn() as c:
        r = c.execute("SELECT svg FROM thumbnails WHERE spec_hash = ?", (spec_hash,)).fetchone()
    return r["svg"] if r else None


def put_thumbnail(spec_hash: str, svg: str) -> None:
    with conn() as c:
        c.execute("INSERT OR REPLACE INTO thumbnails VALUES (?, ?, ?)", (spec_hash, svg, time.time()))


def add_fea_run(pid: str, vid: str, summary: dict) -> None:
    with conn() as c:
        c.execute("INSERT INTO fea_runs VALUES (?, ?, ?, ?, ?)", (_uid(), pid, vid, json.dumps(summary), time.time()))


def latest_fea_run(vid: str) -> dict | None:
    with conn() as c:
        r = c.execute("SELECT summary_json FROM fea_runs WHERE version_id = ? ORDER BY created_at DESC LIMIT 1",
                      (vid,)).fetchone()
    return json.loads(r["summary_json"]) if r else None


# ----------------------------------------------------------------------------- share links
def create_share(pid: str, vid: str) -> dict:
    """A read-only link to one version of a project. The token is the only secret: 128 random
    bits, unguessable, and not derived from the project or the browser that made it."""
    import secrets

    with conn() as c:
        row = c.execute("SELECT token, created_at FROM shares WHERE project_id=? AND version_id=?", (pid, vid)).fetchone()
        if row:  # sharing the same version twice gives the same link
            return {"token": row["token"], "version_id": vid, "created_at": row["created_at"]}
        token, now = secrets.token_urlsafe(16), time.time()
        c.execute("INSERT INTO shares VALUES (?,?,?,?)", (token, pid, vid, now))
    return {"token": token, "version_id": vid, "created_at": now}


def list_shares(pid: str) -> list[dict]:
    with conn() as c:
        rows = c.execute("SELECT token, version_id, created_at FROM shares WHERE project_id=? ORDER BY created_at", (pid,)).fetchall()
    return [dict(r) for r in rows]


def delete_shares(pid: str) -> int:
    with conn() as c:
        return c.execute("DELETE FROM shares WHERE project_id=?", (pid,)).rowcount


def get_share(token: str) -> dict | None:
    """What a share link shows: the project's name and that one version's spec. Nothing else of
    the workspace is reachable through it: not other versions, not the chat, not the owner's
    id, and not the version's message (it can be the sentence the owner typed)."""
    with conn() as c:
        row = c.execute("SELECT s.version_id, s.created_at, p.name FROM shares s JOIN projects p ON p.id = s.project_id "
                        "WHERE s.token=?", (token,)).fetchone()
    if not row:
        return None
    v = get_version(row["version_id"])
    if not v:
        return None
    return {"name": row["name"], "version": v["number"], "spec": v["spec"], "shared_at": row["created_at"]}


def summary_from_build(b: dict) -> dict[str, Any]:
    a = b["analysis"]
    return {"volume_mm3": a["totals"]["volume_mm3"], "mass_g": a["totals"]["mass_g"],
            "bbox_size": a["totals"]["bbox_size"], "material": a["material"]["name"],
            "template": b["spec"]["template"], "spec_hash": b["spec_hash"]}
