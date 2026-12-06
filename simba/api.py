"""HTTP API for the Simba engine.

Run locally:   .venv/bin/uvicorn simba.api:app --port 8000
Corpus dir:    SIMBA_CORPUS_DIR (default data/authorities)

No authentication yet: this is a development surface. Tenancy, auth, rate limits
and persistence are deliberately not faked here.
"""
from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .authority import AuthorityStore
from .coverage import RULES
from .corpus import load_dir
from .engine import Engine
from .model import ModelError, OpenAICompatibleComposer

CORPUS_DIR = Path(os.environ.get("SIMBA_CORPUS_DIR", "data/authorities"))
VERSION = "0.1.0"

app = FastAPI(title="Simba", version=VERSION,
              description="Cited US employment-law answers for employers with 1-500 employees.")
_store: AuthorityStore | None = None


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
    states: list[str] = Field(default_factory=list, max_length=50,
                              description="work states, e.g. ['CA'] or ['US-CA']")
    employees: int | None = Field(default=None, ge=0, le=1_000_000)
    facts: dict = Field(default_factory=dict,
                        description="matter facts, e.g. {'employees_within_75_miles': 30}")


def _footprint(states: list[str]) -> list[str]:
    out = ["US"]
    for s in states:
        s = s.strip().upper()
        if not s:
            continue
        out.append(s if s.startswith("US-") else f"US-{s}")
    return list(dict.fromkeys(out))


@app.get("/health")
def health() -> dict:
    try:
        st = store()
    except HTTPException as exc:
        return {"status": "degraded", "detail": exc.detail, "version": VERSION}
    return {"status": "ok", "version": VERSION, "authorities": len(st.all()),
            "coverage_rules": len(RULES)}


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


@app.post("/v1/answers")
def answer(req: AskRequest) -> dict:
    footprint = _footprint(req.states)
    facts = dict(req.facts)
    if req.employees is not None:
        facts["employees"] = req.employees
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
