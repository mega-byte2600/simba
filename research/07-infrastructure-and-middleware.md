# 07 — Infrastructure, API Middleware, and Operating Model

Design constraint from the outset: **free tier until a customer pays for
something that requires otherwise.** Every choice below has a named upgrade
trigger so scaling is a configuration change, not a rewrite.

## 1. Deployment topology (pilot)

```
Cloudflare (DNS, WAF, TLS)
        │
        ├── Web app (Next.js) ── Render/Fly free web service
        ├── API (FastAPI, container) ── Render/Fly; 1–2 instances
        ├── Worker (ingest, eval, monitor) ── same image, different queue
        └── Cron (law-change poll, deadline sweep) ── scheduled job

Data:
  Supabase free  ── Postgres + pgvector + Auth + Storage + RLS
  Upstash/Redis free ── rate limits, cache, idempotency keys
  Object storage ── source PDFs, generated DOCX, evidence bundles
  Langfuse self-host (Docker) ── traces, prompts, eval runs
```

Why this shape: one relational store keeps tenants, chunks, citations, actions,
and audit in the same transaction boundary. Supabase's free tier (2 projects,
500 MB database, 1 GB storage, 50k MAU) is sufficient for a design-partner
pilot and forces good data discipline.[54] Qdrant's free 0.5 vCPU/1 GB cluster
is the escape hatch if vector volume outgrows Postgres.[55]

**Upgrade triggers**

| Signal | Action |
|---|---|
| DB > 400 MB or p95 query > 300 ms | Supabase Pro; add read replica |
| Ingest backlog > 1 hour | dedicated worker + queue (SQS/Cloud Tasks) |
| p95 answer > 10s | cache layer, smaller router model, streaming |
| > 20 tenants | move to container platform with autoscaling; add Redis cluster |
| Enterprise security review | dedicated VPC, KMS, audit export, SOC 2 program |

## 2. Service decomposition

Five services, not twenty. Each is a deployable container behind the gateway.

| Service | Responsibility | State |
|---|---|---|
| `api` | HTTP/SSE, auth, validation, rate limits, audit head | stateless |
| `conversation` | threads, memory, footprint resolution | Postgres |
| `orchestrator` | agent graph, planning, tool calls, approvals | Postgres checkpoints |
| `retrieval` | query rewrite, hybrid search, rerank, evidence scoring | Postgres + cache |
| `worker` | ingestion, embeddings, law-change polling, eval, exports | queue |

A separate `verifier` library (not a service) does citation resolution and
quote-span entailment; it must be deterministic-first and independently
testable.

## 3. API middleware contract

Order matters; each layer has one job.

1. **Edge**: TLS, WAF, bot rules, request size caps (1 MB JSON, 25 MB upload).
2. **AuthN**: OIDC/SAML for humans; OAuth2 client-credentials for systems;
   short-lived JWTs (15 min) + refresh; API keys hashed at rest.
3. **Tenant resolution**: `tenant_id` from token claim, never from request body.
4. **AuthZ**: RBAC (admin/HR/manager/counsel/auditor) + ABAC
   (`jurisdiction ∈ tenant.footprint`, `employee ∈ tenant`, `document.owner`).
   Enforced twice: at the API and in Postgres RLS.
5. **Rate limiting**: token bucket per tenant and per user; separate budgets for
   model tokens vs requests; 429 with `Retry-After`.
6. **Idempotency**: `Idempotency-Key` on all POSTs; 24-hour replay window;
   stored response hash.
7. **Validation**: Pydantic models; reject unknown fields; cap message length.
8. **PII redaction**: Presidio before logging/tracing; health, immigration,
   union, compensation fields tagged.[45]
9. **Trace propagation**: W3C `traceparent`; one trace per turn, one span per
   tool/model call.
10. **Response validation**: schema check before send; never stream unvalidated
    JSON for actions.
11. **Audit**: append-only event with actor, tenant, intent, evidence hash,
    approval id, outcome.

Error format: RFC 9457 problem details (`type`, `title`, `status`, `detail`,
`instance`, `trace_id`). No stack traces, no model prompts in client errors.

## 4. Data model (core tables)

```
tenants(id, name, plan, footprint jsonb, residency, created_at)
users(id, tenant_id, email, role, sso_subject, last_seen)
employees(id, tenant_id, state, work_state, class, union, hire_date)   -- minimized
documents(id, tenant_id, type, jurisdiction, version, status, sha256, storage_key)
chunks(id, document_id, section_path, text, token_count, embedding vector(1024),
       jurisdiction, authority_type, effective_from, effective_to, status)
authorities(id, citation, title, authority_type, jurisdiction, status, status_as_of,
            effective_from, effective_to, source_url, retrieved_at, supersedes_id)
answers(id, tenant_id, thread_id, question, payload jsonb, confidence, model,
        prompt_hash, created_at)
citations(answer_id, authority_id, pin, quote, verified bool, method)
actions(id, tenant_id, type, tier, payload, dry_run_diff, state, requested_by,
        approved_by, approved_at, executed_at, idempotency_key, result)
audit_events(id, tenant_id, actor, event_type, object_type, object_id, hash,
             prev_hash, created_at)              -- hash-chained
eval_runs(id, suite, model, metrics jsonb, git_sha, created_at)
```

Key decisions:

- `chunks.section_path` (e.g. `29 CFR 785.19(a)`) enables structure-aware
  citation and precise pin cites.
- `authorities` is separate from `chunks`: one authority may have many chunks
  (statute text, guidance, annotated history), and status changes over time
  without re-chunking.
- `audit_events` is hash-chained (`prev_hash`) so tampering is detectable;
  export includes the chain.

## 5. Retrieval infrastructure

- **Index**: pgvector HNSW (`m=16`, `ef_construction=64`) + GIN on
  `tsvector`; BM25 via `pg_search` where licensed.[48]
- **Chunking**: by legal structure, 300–700 tokens, 15% overlap only within a
  section; never split a subsection list across chunks without carrying the
  parent heading.
- **Query path**: intent classify → rewrite with jurisdiction/date filters →
  hybrid retrieve top 50 → rerank top 20 → evidence threshold → generate.
- **Filters are hard, not soft**: a Nevada answer must never be generated from
  California chunks, even if semantically closer.
- **Freshness**: `retrieved_at` on every authority; nightly diff against eCFR
  and Federal Register APIs[39][40]; state scrapers on a schedule with
  change-detection hashing.

## 6. Orchestration and approvals

- LangGraph for the per-turn graph and interrupts (approval pauses).[57]
- Temporal (or Postgres-backed queue) for multi-day obligations: notice
  deadlines, acknowledgement collection, escalation SLAs.[56]
- Checkpoints in Postgres so a paused approval survives deploy/restart.
- Every tool call passes through the **tool gateway**: allowlist, schema
  validation, per-tenant credentials, dry-run mode, timeout, and audit.
- MCP is the internal contract for tools (HRIS, e-sign, email, calendar,
  storage), with one gateway enforcing policy rather than N direct
  integrations.[47]

## 7. Model layer

- LiteLLM proxy as the only egress to model providers: routing, fallback,
  retries, budgets, per-tenant keys, logging.[46]
- Provider set (free first): Gemini AI Studio free tier, Groq, Cerebras,
  OpenRouter `:free` models; local embeddings/reranker served from the worker.
- No provider receives data unless it is zero-retention; the gateway enforces a
  provider allowlist per tenant plan.
- Prompt/version registry in Langfuse; every answer stores `prompt_hash` and
  `model` so regressions are attributable.[36]
- Semantic cache keyed on (normalized question, footprint, authority snapshot
  hash) — legal answers are only cacheable while the law is unchanged.

## 8. Security architecture

Map controls to OWASP LLM Top 10 (2025)[44] and NIST AI RMF[31]:

| Threat | Control |
|---|---|
| Prompt injection via uploaded documents | Treat retrieved text as data; strip instruction-like content; tool calls only from a typed planner, never from document text; injection eval suite |
| Sensitive information disclosure | RLS, per-tenant retrieval partitions, PII redaction, output DLP for SSN/health terms |
| Excessive agency | Tiered actions, allowlists, approvals, kill switch |
| Supply chain | Pinned images, SBOM, dependency scanning, model/provider allowlist |
| Unbounded consumption | Token budgets, rate limits, circuit breakers, cost alerts |
| Vector/embedding weaknesses | No cross-tenant index; embedding access via service only |
| Insecure output handling | Never render model HTML; schema validation; sandbox exports |

Additional: encryption at rest (AES-256) and in transit; KMS-managed keys;
secrets in a managed store (never env files in git); quarterly access review;
penetration test before GA; SOC 2 Type I readiness by first enterprise deal.

## 9. Observability and cost

- **Traces**: one trace per turn; spans for retrieval, rerank, each model call,
  verifier, tool call; OTel GenAI attributes.
- **Metrics**: latency p50/p95, tokens per answer, cost per answer, retrieval
  recall proxy, citation-verification failure rate, escalation rate, approval
  latency, action failure rate.
- **Alerts**: citation-verify failure > 1%, cost per tenant > budget, approval
  backlog > SLA, ingestion staleness > 24h.
- **Cost model (pilot)**: free tiers cover model calls and DB; the real cost is
  engineering time and expert content review. At ~1,000 answers/day with a
  paid reasoning model, cost is dominated by input tokens — hence aggressive
  retrieval precision (fewer, better chunks) and caching, not cheaper models.

## 10. Environments, CI/CD, and disaster recovery

- `dev` → `staging` (synthetic tenant) → `prod`; separate Supabase projects.
- Migrations: Alembic, forward-only, tested on a restored prod snapshot.
- CI gates: unit tests, schema validation, eval smoke suite (50 questions),
  citation-verification suite, container scan, license check.
- Backups: nightly logical dump + PITR if available; restore drill monthly.
- RPO 24h / RTO 4h for pilot; RPO 1h / RTO 1h for GA.
- Documented vendor-exit: Postgres dump + object storage export + prompt/model
  config export must reconstruct the system without the vendor.

## Sources

[36] https://langfuse.com/self-hosting — langfuse
[39] https://www.ecfr.gov/developers/documentation/api/v1 — ecfr-api
[40] https://www.federalregister.gov/developers/documentation/api/v1 — federalregister-api
[44] https://genai.owasp.org/llm-top-10 — owasp-llm
[45] https://github.com/data-privacy-stack/presidio — presidio
[46] https://docs.litellm.ai/docs/proxy/quick_start — litellm
[47] https://modelcontextprotocol.io — mcp
[48] https://www.paradedb.com/blog/hybrid-search-in-postgresql-the-missing-manual — paradedb-hybrid
[54] https://supabase.com/pricing — supabase-pricing
[55] https://qdrant.tech/pricing — qdrant-pricing
[56] https://temporal.io/solutions/ai — temporal
[57] https://www.langchain.com/langgraph — langgraph
