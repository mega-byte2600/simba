"""SQLite persistence: tenants, API keys, answers, usage, audit chain.

Deliberately stdlib sqlite3, no ORM, so the schema is portable to Postgres
later and the pilot needs no managed database. One process, one file; swap the
connection layer for Postgres when concurrency demands it.
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS tenants (
    id          TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    states      TEXT NOT NULL DEFAULT '[]',
    headcount   INTEGER,
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS api_keys (
    id          TEXT PRIMARY KEY,
    tenant_id   TEXT NOT NULL REFERENCES tenants(id),
    key_hash    TEXT NOT NULL UNIQUE,
    label       TEXT,
    created_at  TEXT NOT NULL,
    revoked_at  TEXT
);
CREATE INDEX IF NOT EXISTS idx_api_keys_hash ON api_keys(key_hash);
CREATE TABLE IF NOT EXISTS answers (
    id          TEXT PRIMARY KEY,
    tenant_id   TEXT NOT NULL REFERENCES tenants(id),
    question    TEXT NOT NULL,
    footprint   TEXT NOT NULL,
    facts       TEXT NOT NULL,
    contract    TEXT NOT NULL,
    halted      TEXT,
    created_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_answers_tenant ON answers(tenant_id, created_at);
CREATE TABLE IF NOT EXISTS usage_events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    tenant_id   TEXT NOT NULL,
    kind        TEXT NOT NULL,
    units       INTEGER NOT NULL DEFAULT 1,
    at          TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_usage_tenant ON usage_events(tenant_id, at);
CREATE TABLE IF NOT EXISTS audit_events (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    tenant_id    TEXT NOT NULL,
    actor        TEXT NOT NULL,
    event        TEXT NOT NULL,
    payload      TEXT NOT NULL,
    body_hash    TEXT NOT NULL,
    chain_hash   TEXT NOT NULL,
    prev_hash    TEXT NOT NULL,
    created_at   TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_audit_tenant ON audit_events(tenant_id, id);
CREATE TABLE IF NOT EXISTS idempotency (
    key         TEXT PRIMARY KEY,
    tenant_id   TEXT NOT NULL,
    response    TEXT NOT NULL,
    created_at  TEXT NOT NULL
);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def db_path() -> Path:
    return Path(os.environ.get("SIMBA_DB", "data/simba.db"))


def connect(path: Path | str | None = None) -> sqlite3.Connection:
    p = Path(path) if path else db_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(p), timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def connection(path: Path | str | None = None):
    conn = connect(path)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init(path: Path | str | None = None) -> None:
    with connection(path) as conn:
        conn.executescript(SCHEMA)


def create_tenant(name: str, states: list[str], headcount: int | None,
                  path: Path | str | None = None) -> str:
    tenant_id = f"t_{uuid.uuid4().hex[:12]}"
    with connection(path) as conn:
        conn.execute("INSERT INTO tenants (id, name, states, headcount, created_at) "
                     "VALUES (?, ?, ?, ?, ?)",
                     (tenant_id, name, json.dumps(states), headcount, now()))
    return tenant_id


def tenant_by_id(tenant_id: str, path: Path | str | None = None) -> dict | None:
    with connection(path) as conn:
        row = conn.execute("SELECT * FROM tenants WHERE id = ?", (tenant_id,)).fetchone()
    return _tenant(row) if row else None


def _tenant(row: sqlite3.Row) -> dict:
    return {"id": row["id"], "name": row["name"],
            "states": json.loads(row["states"]), "headcount": row["headcount"],
            "created_at": row["created_at"]}


def save_answer(tenant_id: str, question: str, footprint: list[str], facts: dict,
                contract: dict, halted: str | None,
                path: Path | str | None = None) -> str:
    answer_id = f"a_{uuid.uuid4().hex[:12]}"
    with connection(path) as conn:
        conn.execute(
            "INSERT INTO answers (id, tenant_id, question, footprint, facts, contract, "
            "halted, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (answer_id, tenant_id, question, json.dumps(footprint), json.dumps(facts),
             json.dumps(contract), halted, now()))
        _usage(conn, tenant_id, "answer")
    return answer_id


def _usage(conn: sqlite3.Connection, tenant_id: str, kind: str, units: int = 1) -> None:
    conn.execute("INSERT INTO usage_events (tenant_id, kind, units, at) VALUES (?, ?, ?, ?)",
                 (tenant_id, kind, units, now()))


def get_answer(tenant_id: str, answer_id: str,
               path: Path | str | None = None) -> dict | None:
    with connection(path) as conn:
        row = conn.execute("SELECT * FROM answers WHERE id = ? AND tenant_id = ?",
                           (answer_id, tenant_id)).fetchone()
    if not row:
        return None
    return {"id": row["id"], "question": row["question"],
            "footprint": json.loads(row["footprint"]), "facts": json.loads(row["facts"]),
            "halted": row["halted"], "created_at": row["created_at"],
            "answer": json.loads(row["contract"])}


def list_answers(tenant_id: str, limit: int = 25,
                 path: Path | str | None = None) -> list[dict]:
    with connection(path) as conn:
        rows = conn.execute(
            "SELECT id, question, halted, created_at FROM answers "
            "WHERE tenant_id = ? ORDER BY created_at DESC LIMIT ?",
            (tenant_id, limit)).fetchall()
    return [dict(r) for r in rows]


def usage_summary(tenant_id: str, path: Path | str | None = None) -> dict:
    with connection(path) as conn:
        rows = conn.execute(
            "SELECT kind, SUM(units) AS units FROM usage_events WHERE tenant_id = ? "
            "GROUP BY kind", (tenant_id,)).fetchall()
    return {r["kind"]: r["units"] for r in rows}


def _canonical(actor: str, event: str, payload: dict) -> str:
    return json.dumps({"actor": actor, "event": event, "payload": payload},
                      sort_keys=True, separators=(",", ":"))


def audit(tenant_id: str, actor: str, event: str, payload: dict,
          path: Path | str | None = None) -> str:
    """Append an event to the tenant's hash chain. Returns the chain hash.

    body_hash covers actor + event + payload, so editing any of them breaks the
    chain. chain_hash = sha256(prev_chain + body_hash) links events.
    """
    body = _canonical(actor, event, payload)
    body_hash = hashlib.sha256(body.encode()).hexdigest()
    with connection(path) as conn:
        prev = conn.execute(
            "SELECT chain_hash FROM audit_events WHERE tenant_id = ? "
            "ORDER BY id DESC LIMIT 1", (tenant_id,)).fetchone()
        prev_hash = prev["chain_hash"] if prev else "0" * 64
        chain_hash = hashlib.sha256((prev_hash + body_hash).encode()).hexdigest()
        conn.execute(
            "INSERT INTO audit_events (tenant_id, actor, event, payload, body_hash, "
            "chain_hash, prev_hash, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (tenant_id, actor, event, json.dumps(payload, sort_keys=True),
             body_hash, chain_hash, prev_hash, now()))
    return chain_hash


def list_audit(tenant_id: str, limit: int = 100,
               path: Path | str | None = None) -> list[dict]:
    with connection(path) as conn:
        rows = conn.execute(
            "SELECT id, actor, event, body_hash, chain_hash, prev_hash, created_at "
            "FROM audit_events WHERE tenant_id = ? ORDER BY id DESC LIMIT ?",
            (tenant_id, limit)).fetchall()
    return [dict(r) for r in rows]


def verify_audit_chain(tenant_id: str, path: Path | str | None = None) -> bool:
    with connection(path) as conn:
        rows = conn.execute(
            "SELECT actor, event, payload, body_hash, chain_hash, prev_hash FROM audit_events "
            "WHERE tenant_id = ? ORDER BY id ASC", (tenant_id,)).fetchall()
    prev = "0" * 64
    for row in rows:
        body = _canonical(row["actor"], row["event"], json.loads(row["payload"]))
        body_hash = hashlib.sha256(body.encode()).hexdigest()
        if body_hash != row["body_hash"] or row["prev_hash"] != prev:
            return False
        if hashlib.sha256((prev + body_hash).encode()).hexdigest() != row["chain_hash"]:
            return False
        prev = row["chain_hash"]
    return True


def get_idempotent(tenant_id: str, key: str,
                   path: Path | str | None = None) -> dict | None:
    with connection(path) as conn:
        row = conn.execute(
            "SELECT response FROM idempotency WHERE key = ? AND tenant_id = ?",
            (key, tenant_id)).fetchone()
    return json.loads(row["response"]) if row else None


def put_idempotent(tenant_id: str, key: str, response: dict,
                   path: Path | str | None = None) -> None:
    with connection(path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO idempotency (key, tenant_id, response, created_at) "
            "VALUES (?, ?, ?, ?)",
            (key, tenant_id, json.dumps(response), now()))
