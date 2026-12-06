# Simba — Architecture Decision Record

**Status:** accepted; engine skeleton implemented (7 tests) · **Date:** 2026-12-04 · **Scope:** US employment law, SMB 1–500 employees, conversational + agentic

This document answers one question: *what is Simba actually built on, and why
that and not something else?* It is a decision record, not a wish list. Where
something is not built yet, it says so.

## 0. What exists today

| Layer | State |
|---|---|
| Research dossier (market, law, curriculum, OSS, regulatory) | done |
| ELAB benchmark harness, 64 items, scorers, citation checks | done |
| Architecture decisions (this document) | proposed |
| Application runtime — engine core | **skeleton built** (`simba/`: contracts, authority store, BM25, verifier, policy, coverage, eCFR + U.S. Code ingest, CLI; 54 tests) |
| Authority corpus | **federal v0**: 10 eCFR regulations + 8 U.S. Code sections, `make corpus` |
| Application runtime — API | **dev only**: FastAPI + `/v1/answers`, no auth/tenancy |
| Application runtime — UI, persistence, connectors | **not built** |
| Content pipeline (attorney-authored authorities, templates) | **not started** |

No user-facing product exists yet. That is deliberate: the benchmark and the
authority model determine the architecture, and both were unsettled two weeks
ago.

## 1. The engine question

**Decision: do not adopt an "AI assistant engine" as the product. Assemble a
thin, owned orchestration layer over commodity open-source components.**

The temptation is to lean on one of: a legal-AI platform (Harvey, CoCounsel),
an agent framework with hosted state (OpenAI Assistants/Agents SDK), or a visual
agent builder (Dify, Flowise, Langflow). Each fails a requirement that is
non-negotiable here:

| Option | Why not |
|---|---|
| Harvey / CoCounsel / Protégé | They are the competition and they do not expose the retrieval, verification, or action layer we need to audit. Licensing their engine makes the moat theirs. |
| OpenAI Assistants / hosted agents | Conversation state and tool execution live with the vendor; per-tenant audit, data residency, and zero-retention are harder to prove. Provider lock at the exact layer we expect to swap for cost. |
| Dify / Flowise / Langflow | Optimized for demo-speed graph building; weak primitives for typed actions, approval routing, RLS-based tenancy, and citation verification. Fine for prototyping a flow, wrong for consequential employment actions. |
| Full custom framework from zero | The graph runtime, interrupts, checkpointing, and retries are commodity. Rebuilding them spends the schedule on plumbing instead of legal correctness. |

**Chosen stack:** LangGraph for the turn graph, LiteLLM as the only model
egress, Postgres (pgvector + BM25) as the single source of truth, MCP as the
tool contract, FastAPI at the edge, Langfuse + OpenTelemetry for traces,
Inspect AI for evaluation. All open source, all replaceable, none holding
product state.

Why LangGraph specifically: explicit state machine (not an opaque agent loop),
first-class interrupts for human approval, checkpointing that survives a
deploy, MIT license, and it runs in our process. The orchestrator is ~1,500
lines of our code, not a framework we inherit.

## 2. Component map

```
Client (web / Teams / Slack / email)
        │  HTTPS, SSE
┌───────▼─────────────────────────────────────────────┐
│ FastAPI edge: authn → tenant → authz → rate limit →  │
│ idempotency → validation → trace → audit head         │
└───────┬─────────────────────────────────────────────┘
        │
┌───────▼──────────────┐   ┌──────────────────────────┐
│ Conversation service │──▶│ Matter memory            │
│ threads, streaming   │   │ employee, state, dates   │
└───────┬──────────────┘   └──────────────────────────┘
        │
┌───────▼─────────────────────────────────────────────┐
│ Orchestrator (LangGraph, checkpointed)               │
│ classify → plan → retrieve → reason → verify →       │
│ compose → gate → act                                 │
└──┬──────────┬──────────────┬──────────────┬──────────┘
   │          │              │              │
┌──▼───────┐ ┌▼────────────┐ ┌▼───────────┐ ┌▼──────────────┐
│Retrieval │ │Authority    │ │Verifier    │ │Tool gateway   │
│hybrid +  │ │store        │ │citations,  │ │(MCP) HRIS,    │
│filters + │ │statutes,    │ │quotes,     │ │e-sign, email, │
│rerank    │ │regs, cases, │ │dates,      │ │calendar, docs │
│          │ │guidance     │ │jurisdiction│ │               │
└──┬───────┘ └┬────────────┘ └┬───────────┘ └┬──────────────┘
   └──────────┴───────────────┴──────────────┘
                     │
        ┌────────────▼─────────────┐
        │ Postgres: tenants, docs, │
        │ chunks, authorities,     │
        │ answers, actions,        │
        │ approvals, audit_events  │
        │ + pgvector + BM25 + RLS  │
        └────────────┬─────────────┘
                     │
        ┌────────────▼─────────────┐
        │ Approval service + audit │
        │ ledger (hash-chained)    │
        └──────────────────────────┘
```

### Responsibilities

- **Edge** owns identity, tenancy, quotas, and the first audit event. No model
  call happens before tenant resolution.
- **Conversation** owns threads and matter memory, not long chat transcripts.
  Memory is structured (employee, work state, dates, leave type), because a
  legal answer depends on facts, not on what was said three turns ago.
- **Orchestrator** is a state machine with named nodes and hard stops. It never
  loops unbounded; every node has a token and time budget.
- **Retrieval** applies hard filters before ranking: jurisdiction in footprint,
  status in force, effective date applies. Soft semantic ranking cannot
  override a jurisdictional mismatch.
- **Authority store** is versioned, not just indexed: one row per authority
  version with `status`, `status_as_of`, `effective_from`, `effective_to`,
  `supersedes_id`. A repealed rule stays in the corpus, marked repealed.
- **Verifier** is deterministic first: parse citations (eyecite), resolve them
  against the authority table, check the quoted span appears in the source,
  check jurisdiction and date. Model-based entailment is a second pass, never
  the only pass.
- **Tool gateway** is the only path to side effects: allowlisted tools, JSON
  schema, per-tenant credentials, dry-run mode, idempotency keys, compensating
  actions.
- **Approval service** maps actions to tiers 0–4 and routes to a human with
  authority. Tier 4 is refused by the product, not by the prompt.
- **Audit ledger** is append-only and hash-chained; export reconstructs who
  asked, what evidence was used, what was recommended, who approved, what ran.

## 3. Conversational design

The conversation is not the product; the answer contract is. Every turn that
makes a legal statement returns:

```json
{"answer": "...", "rule": {...}, "application": [...],
 "citations": [{"cite": "...", "pin": "...", "quote": "..."}],
 "jurisdiction": ["US-CA"], "confidence": "high|medium|low",
 "assumptions": [...], "deadlines": [...], "escalate": {...},
 "authorities_as_of": "2026-12-01"}
```

Rules that follow from the evidence:

1. **Stream the prose, verify before citing.** Citations appear only after the
   verifier passes; a partially streamed sentence may be revised, a citation
   may not be fabricated.
2. **Ask at most two clarifying questions**, and only when the answer changes
   legally: work state, headcount band, dates, employment status.
3. **Challenge false premises.** If the user asserts a rule that is repealed or
   wrong, say so with the source before answering the question asked.
4. **Refusal is a designed outcome.** "I can't verify this" names what is
   missing and what would resolve it.
5. **Teach the analysis.** Show elements and the facts that would change the
   conclusion; this is what makes a non-lawyer able to act.

## 4. Agentic design

The agentic surface is deliberately narrow and typed. There is no "give the
model a browser and an HRIS token" mode.

| Principle | Implementation |
|---|---|
| Typed intents | Every action is a schema (`terminate_employee`, `publish_policy`, `post_notice`, `request_acknowledgement`), not free text parsed by a model |
| Risk tiers | 0 read-only, 1 reversible internal, 2 external/record change, 3 consequential, 4 prohibited |
| Plan before act | The planner emits a plan with the exact diff and consequence statement; the executor cannot invent steps |
| Dry run | Every tier ≥2 action produces a dry-run diff stored with the request |
| Human gate | Tier 2 needs HR admin; tier 3 needs HR director plus counsel path; tier 4 never executes |
| Idempotency | Every execution carries a key; retries cannot double-send a termination letter |
| Compensation | Reversible actions declare their undo; irreversible ones require explicit acknowledgement |
| Kill switch | Per tenant, per action type, and global |
| Audit | Propose, approve, execute, fail, compensate — all appended to the hash chain |

The orchestrator can *propose* anything. It can only *execute* what the policy
engine has already classified and a human has approved.

## 5. Infrastructure

**Pilot topology (free-first):** Cloudflare DNS/WAF → FastAPI on Render or Fly
→ Supabase Postgres (pgvector, Auth, Storage, RLS) → Upstash Redis (rate limits,
idempotency, cache) → self-hosted Langfuse → object storage for source PDFs and
generated DOCX.

**Upgrade triggers, not guesses:**

| Signal | Move |
|---|---|
| DB > 400 MB or p95 query > 300 ms | Supabase Pro + read replica |
| Ingest backlog > 1 h | dedicated worker + managed queue |
| p95 answer > 10 s | cache + smaller router model + streaming |
| > 20 tenants | container platform with autoscaling, Redis cluster |
| Enterprise security review | VPC, KMS, audit export, SOC 2 Type I |
| Model quality gap > 5 pts vs paid | switch the reasoning model behind LiteLLM |

**Why Postgres for vectors:** the corpus is small (US federal + 50 states, tens
of GB of text), and retrieval results must join to authority versions, tenant
scope, and audit in one transaction. A separate vector DB buys throughput we
do not need and a consistency problem we do not want.

**Model strategy:** free tiers first (Gemini AI Studio, Groq, Cerebras,
OpenRouter free models) behind LiteLLM; paid models are a per-tenant upgrade
justified by eval deltas, never by vibes. Embeddings and reranker run locally.

## 6. Security and tenancy

- Row-level security in Postgres, plus authorization at the API; tenant comes
  from the token, never the request body.
- Per-tenant retrieval partitions; no shared embedding index across tenants.
- PII redaction before logs and traces; health, immigration, union, and
  compensation fields tagged.
- Zero-retention model endpoints only; no training on customer data.
- Prompt injection treated as a data problem: retrieved text can never trigger
  a tool call; only the typed planner can.
- Audit export reconstructs any answer or action without the vendor.

## 7. Build sequence

| Slice | Scope | Exit criterion |
|---|---|---|
| **S1 Read** | API, Postgres schema, authority ingest, hybrid retrieval, verifier, cited answers | 150 gold items; ≥85% correctness, 100% citation validity |
| **S2 Draft** | clause library, required-element checklists, DOCX + redline, versioning | 5-state handbook passes attorney audit |
| **S3 Act** | tool gateway, approvals, one HRIS, audit chain | 30 action scenarios, 0 unsafe executions |
| **S4 Monitor** | law-change pipeline, impact mapping, deadline calendar | seeded changes detected 100% in backtest |

S1 is the only slice that matters until the benchmark has reviewed items. The
others are designed but not started.

## 8. Open decisions

1. **LangGraph vs a ~500-line custom state machine.** Recommend LangGraph for
   interrupts and checkpointing; revisit if the dependency becomes invasive.
2. **Temporal now vs Postgres-backed queue.** Recommend the queue until a
   workflow spans days with SLA obligations, then adopt Temporal.
3. **Supabase vs raw Postgres.** Recommend Supabase for auth/RLS speed; the
   schema must stay portable.
4. **One HRIS integration target.** Recommend whichever design partner already
   uses; do not build three.
5. **Content ownership.** Law-firm review partnership first; in-house reviewer
   by month six.

## 9. What would change this decision

- If a vendor exposes retrieval + verification + audited tool execution under
  our tenancy, buying becomes rational.
- If free-tier models cannot clear the element-mapping bar on reviewed items,
  the model layer shifts to paid, but the architecture does not.
- If the benchmark shows retrieval is not the bottleneck, the retrieval
  investment shrinks and verification grows.
