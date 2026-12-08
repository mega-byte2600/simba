"""HTTP API for the Simba engine.

Development surface with real tenancy:
  - optional bearer tenant key; without one the API is stateless (public demo)
  - answers persisted per tenant, usage metered, audit hash chain appended
  - idempotency for keyed writes, per-tenant rate limit
No external identity provider and no cloud database: SQLite + tenant API keys.

Run locally:   .venv/bin/uvicorn simba.api:app --port 8000
Corpus dir:    SIMBA_CORPUS_DIR (default data/authorities)
Database:      SIMBA_DB (default data/simba.db)
Admin token:   SIMBA_ADMIN_TOKEN (required to create tenants)
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import auth, db, plan, workflows
from .authority import AuthorityStore
from .coverage import RULES
from .corpus import load_dir
from .engine import Engine
from .model import ModelError, OpenAICompatibleComposer

CORPUS_DIR = Path(os.environ.get("SIMBA_CORPUS_DIR", "data/authorities"))
VERSION = "0.2.0"

_store: AuthorityStore | None = None
_limiter: dict[str, list[float]] = {}
_limiter_lock = threading.Lock()
RATE_LIMIT_PER_MIN = int(os.environ.get("SIMBA_RATE_LIMIT", "60"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init()
    yield


app = FastAPI(title="Simba", version=VERSION,
              description="Cited US employment-law answers for employers with 1-500 employees.",
              lifespan=lifespan)

UI_DIR = Path("ui")
if UI_DIR.is_dir():
    app.mount("/app", StaticFiles(directory=str(UI_DIR), html=True), name="ui")


def store() -> AuthorityStore:
    global _store
    if _store is None:
        try:
            authorities = load_dir(CORPUS_DIR)
        except (OSError, ValueError) as exc:
            raise HTTPException(503, f"corpus unavailable: {exc}") from exc
        if not authorities:
            raise HTTPException(503, f"no corpus files under {CORPUS_DIR}; run make corpus")
        _store = AuthorityStore(authorities)
    return _store


def composer():
    if os.environ.get("SIMBA_COMPOSER", "extractive") != "model":
        return None
    try:
        return OpenAICompatibleComposer()
    except ModelError as exc:
        raise HTTPException(503, f"model composer unavailable: {exc}") from exc


class AskRequest(BaseModel):
    question: str = Field(min_length=5, max_length=2000)
    states: list[str] = Field(default_factory=list, max_length=50)
    employees: int | None = Field(default=None, ge=0, le=1_000_000)
    facts: dict = Field(default_factory=dict)


class TenantCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    states: list[str] = Field(default_factory=list, max_length=50)
    headcount: int | None = Field(default=None, ge=0, le=1_000_000)


def _footprint(states: list[str]) -> list[str]:
    out = ["US"]
    for s in states:
        s = s.strip().upper()
        if not s:
            continue
        out.append(s if s.startswith("US-") else f"US-{s}")
    return list(dict.fromkeys(out))


def _bearer(authorization: str | None) -> str | None:
    if not authorization:
        return None
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(401, "expected Authorization: Bearer <tenant key>")
    return token


def _tenant_from(authorization: str | None) -> dict | None:
    token = _bearer(authorization)
    if token is None:
        return None
    tenant = auth.tenant_for_key(token)
    if tenant is None:
        raise HTTPException(401, "invalid or revoked API key")
    return tenant


def _rate_limit(tenant_id: str) -> None:
    now = time.time()
    with _limiter_lock:
        hits = [t for t in _limiter.get(tenant_id, []) if now - t < 60]
        if len(hits) >= RATE_LIMIT_PER_MIN:
            raise HTTPException(429, "rate limit exceeded", headers={"Retry-After": "60"})
        hits.append(now)
        _limiter[tenant_id] = hits


def _run(req: AskRequest, tenant: dict | None) -> dict:
    states = req.states or (tenant or {}).get("states") or []
    footprint = _footprint(states)
    facts = dict(req.facts)
    employees = req.employees if req.employees is not None else (tenant or {}).get("headcount")
    if employees is not None:
        facts["employees"] = employees
    facts.setdefault("states", [f[3:] for f in footprint if f.startswith("US-")])

    engine = Engine(store(), composer=composer())
    try:
        st = engine.run(req.question, footprint, facts)
    except ModelError as exc:
        raise HTTPException(502, f"model error: {exc}") from exc

    return {
        "question": req.question,
        "footprint": footprint,
        "classification": st.classification,
        "halted": st.halted,
        "steps": st.steps,
        "evidence_ids": st.evidence_ids,
        "coverage": [f.to_dict() for f in st.coverage],
        "answer": st.answer.to_dict() if st.answer else None,
        "authorities_as_of": engine.as_of,
    }


@app.get("/health")
def health() -> dict:
    try:
        st = store()
        with db.connection() as conn:
            conn.execute("SELECT 1").fetchone()
    except Exception as exc:  # pragma: no cover - operational path
        return {"status": "degraded", "detail": str(exc), "version": VERSION}
    return {"status": "ok", "version": VERSION, "authorities": len(st.all()),
            "coverage_rules": len(RULES), "database": "ok"}


@app.get("/v1/corpus")
def corpus() -> dict:
    st = store()
    by_j: dict[str, int] = {}
    by_t: dict[str, int] = {}
    for a in st.all():
        by_j[a.jurisdiction] = by_j.get(a.jurisdiction, 0) + 1
        by_t[a.authority_type] = by_t.get(a.authority_type, 0) + 1
    return {"authorities": len(st.all()), "jurisdiction": by_j, "type": by_t,
            "coverage_rules": [{"id": r.id, "law": r.law, "threshold": r.threshold,
                                "citation": r.citation} for r in RULES]}


@app.get("/v1/workflows")
def workflow_catalog() -> dict:
    """The ranked HR workflow catalog, in frequency order."""
    items = [w.to_dict() for w in workflows.catalog()]
    return {"count": len(items), "workflows": items}


@app.get("/v1/workflows/{workflow_id}")
def workflow_detail(workflow_id: str) -> dict:
    item = workflows.get(workflow_id)
    if item is None:
        raise HTTPException(status_code=404, detail="unknown workflow")
    return item.to_dict()


class PlanRequest(BaseModel):
    state: str | None = None
    facts: dict = Field(default_factory=dict)
    as_of: str | None = None


@app.post("/v1/workflows/{workflow_id}/plan")
def workflow_plan(workflow_id: str, body: PlanRequest) -> dict:
    facts = dict(body.facts)
    if body.state:
        facts["state"] = body.state
    as_of = date.fromisoformat(body.as_of) if body.as_of else None
    try:
        return plan.build(workflow_id, facts, store(), as_of=as_of).to_dict()
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/v1/tenants", status_code=201)
def create_tenant(body: TenantCreate, x_admin_token: str | None = Header(default=None)) -> dict:
    if not auth.admin_token_ok(x_admin_token):
        raise HTTPException(403, "admin token required (SIMBA_ADMIN_TOKEN)")
    tenant_id = db.create_tenant(body.name, body.states, body.headcount)
    key = auth.issue_key(tenant_id)
    db.audit(tenant_id, "admin", "tenant.created",
             {"tenant_id": tenant_id, "name": body.name})
    return {"tenant_id": tenant_id, "api_key": key,
            "note": "store this key; it is shown once"}


@app.post("/v1/answers")
def answer(req: AskRequest, request: Request,
           authorization: str | None = Header(default=None),
           idempotency_key: str | None = Header(default=None, alias="Idempotency-Key")) -> dict:
    tenant = _tenant_from(authorization)
    if tenant is not None:
        _rate_limit(tenant["id"])
        if idempotency_key:
            cached = db.get_idempotent(tenant["id"], idempotency_key)
            if cached is not None:
                return cached

    payload = _run(req, tenant)

    if tenant is not None:
        answer_id = db.save_answer(tenant["id"], req.question, payload["footprint"],
                                   req.facts, payload["answer"] or {}, payload["halted"])
        payload["id"] = answer_id
        db.audit(tenant["id"],
                 "apikey:" + hashlib.sha256(
                     request.headers.get("authorization", "").encode()).hexdigest()[:12],
                 "answer.created",
                 {"answer_id": answer_id,
                  "question_sha256": hashlib.sha256(req.question.encode()).hexdigest(),
                  "footprint": payload["footprint"], "halted": payload["halted"],
                  "citations": [c.get("cite") for c in (payload["answer"] or {}).get("citations", [])]})
        if idempotency_key:
            db.put_idempotent(tenant["id"], idempotency_key, payload)
    return payload


@app.get("/v1/answers")
def list_answers(authorization: str | None = Header(default=None),
                 limit: int = 25) -> dict:
    tenant = _tenant_from(authorization)
    if tenant is None:
        raise HTTPException(401, "tenant API key required")
    limit = max(1, min(limit, 100))
    return {"tenant_id": tenant["id"], "answers": db.list_answers(tenant["id"], limit)}


@app.get("/v1/answers/{answer_id}")
def get_answer(answer_id: str, authorization: str | None = Header(default=None)) -> dict:
    tenant = _tenant_from(authorization)
    if tenant is None:
        raise HTTPException(401, "tenant API key required")
    found = db.get_answer(tenant["id"], answer_id)
    if found is None:
        raise HTTPException(404, "answer not found")
    return found


@app.get("/v1/usage")
def usage(authorization: str | None = Header(default=None)) -> dict:
    tenant = _tenant_from(authorization)
    if tenant is None:
        raise HTTPException(401, "tenant API key required")
    return {"tenant_id": tenant["id"], "usage": db.usage_summary(tenant["id"])}


@app.get("/v1/audit")
def audit_log(authorization: str | None = Header(default=None), limit: int = 100) -> dict:
    tenant = _tenant_from(authorization)
    if tenant is None:
        raise HTTPException(401, "tenant API key required")
    limit = max(1, min(limit, 500))
    return {"tenant_id": tenant["id"], "chain_valid": db.verify_audit_chain(tenant["id"]),
            "events": db.list_audit(tenant["id"], limit)}
