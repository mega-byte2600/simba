"""Tenant API keys.

No external identity provider in the pilot: an admin creates a tenant and gets
one key, shown once. Only the SHA-256 of the key is stored, so a database leak
does not leak credentials. Swap for OIDC/JWT when a real login UI exists.
"""
from __future__ import annotations

import hashlib
import os
import secrets
import uuid

from . import db

PREFIX = "sk_simba_"


def hash_key(key: str) -> str:
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def issue_key(tenant_id: str, label: str = "default") -> str:
    key = PREFIX + secrets.token_urlsafe(32)
    with db.connect() as conn:
        conn.execute(
            "INSERT INTO api_keys (id, tenant_id, key_hash, label, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (f"k_{uuid.uuid4().hex[:10]}", tenant_id, hash_key(key), label, db.now()))
    return key


def tenant_for_key(key: str) -> dict | None:
    if not key or not key.startswith(PREFIX):
        return None
    with db.connect() as conn:
        row = conn.execute(
            "SELECT t.* FROM api_keys k JOIN tenants t ON t.id = k.tenant_id "
            "WHERE k.key_hash = ? AND k.revoked_at IS NULL", (hash_key(key),)).fetchone()
    if not row:
        return None
    import json
    return {"id": row["id"], "name": row["name"], "states": json.loads(row["states"]),
            "headcount": row["headcount"], "created_at": row["created_at"]}


def admin_token_ok(token: str | None) -> bool:
    expected = os.environ.get("SIMBA_ADMIN_TOKEN", "")
    return bool(expected) and secrets.compare_digest(token or "", expected)
