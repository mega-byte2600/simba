# 04 — Open Source, Reference Architecture, and What Not to Build

## 1. Reuse inventory

The category is no longer "build a RAG pipeline." It is "assemble a legal
answer machine with provenance." Most of the parts exist under permissive
licenses. Licenses below must be re-confirmed at selection time; several legal
NLP projects are copyleft and cannot be embedded in a closed product without
review.

### Ingestion and document understanding

| Component | Role | Why it wins | License status |
|---|---|---|---|
| **Docling** (IBM) | PDF/DOCX/HTML → structured text, tables, reading order, OCR | Self-contained toolkit built for AI ingestion; handles the formats HR actually has (scanned handbooks, policy PDFs, offer letters)[35] | MIT (verify) |
| **Unstructured** | 50+ file types → structured elements | Mature, wide format coverage, open-source core | Apache-2.0 core (verify) |
| **Tesseract** | OCR fallback | Ubiquitous, no vendor dependency | Apache-2.0 |
| **marker** | High-fidelity PDF → Markdown | Better table/formula fidelity than naive extraction | Copyleft/commercial dual — review |

For a legal corpus, fidelity matters more than speed: a dropped subsection
changes the answer. Build a **golden ingestion set** of 50 real documents
(scanned handbook, two-column statute PDF, offer letter, wage notice) and
regression-test extraction against it before choosing.

### Legal-specific NLP

| Component | Role | Note |
|---|---|---|
| **eyecite** (Free Law Project) | Extract and normalize legal citations from text | Tested against >50M citations; the anchor for citation verification[49] |
| **LexNLP** (LexPredict) | Statute/regulation/case extraction, dates, amounts, definitions | Copyleft — confirm before commercial embedding[50] |
| **OpenContracts** | Open document-intelligence platform: annotation, extraction, agentic document work | Reference implementation for document-centric legal workflows[51] |
| **CourtListener / Free Law Project** | Opinion corpus + citation lookup API | Free tier exists; API access terms changed in 2026 — read them[41] |

### Retrieval and storage

| Component | Role | Note |
|---|---|---|
| **PostgreSQL + pgvector** | Vector store + relational truth in one engine | One database for tenants, documents, chunks, citations, audit. Avoids sync bugs |
| **ParadeDB `pg_search`** | True BM25 inside Postgres | Enables hybrid lexical+dense without a second system; AGPL — verify[48] |
| **Qdrant** | Dedicated vector DB if scale demands | Generous free tier (0.5 vCPU/1GB/4GB) for prototype[55] |
| **Supabase** | Managed Postgres, auth, storage, RLS | Free tier: 2 projects, 500MB DB, 1GB storage, 50k MAU — enough for pilot, not production[54] |

**Decision:** start with Postgres + pgvector + `tsvector`/BM25. The corpus is
small (US federal + 50 states ≈ low tens of GB of text), and joining retrieval
results to citation/audit tables in one transaction is worth more than raw
vector throughput.

### Orchestration and execution

| Component | Role | Note |
|---|---|---|
| **LangGraph** | Stateful agent graph, human-in-the-loop interrupts, checkpointing | Best fit for "pause for approval, resume later"[57] |
| **Temporal** | Durable workflows for long-running obligations (deadline calendars, acknowledgements, escalations) | Use when a task spans days and must survive restarts[56] |
| **MCP** | Tool/data connector protocol | Standardize internal tools; one gateway, per-tenant scopes[47] |
| **LiteLLM proxy** | OpenAI-compatible gateway across providers, fallbacks, budgets | The key to free-tier-first: swap providers without touching app code[46] |
| **vLLM** | Self-hosted inference (if/when volume justifies) | OpenAI-compatible server; needs GPU[38] |

### Quality, safety, observability

| Component | Role | Note |
|---|---|---|
| **Inspect AI** (UK AISI) | Evaluation framework, solvers/scorers, reproducible runs | Use for the eval harness and red-team suites[37] |
| **RAGAS** | Faithfulness, context recall/precision metrics | Good for retrieval/generation triage; not a substitute for expert labels[52] |
| **Langfuse** | Tracing, prompt management, datasets, evals | Self-hostable, OpenTelemetry-friendly[36] |
| **Presidio** | PII detection/redaction | Employee data is PII-dense by definition[45] |
| **NeMo Guardrails / Guardrails AI / LLM Guard** | Policy rails, validators, output repair | Different layers; rails for conversation flow, validators for structured output[53] |
| **OpenTelemetry GenAI semconv** | Standard span attributes for model/tool calls | Avoids a proprietary tracing schema |

## 2. Reference architecture

```
                        ┌──────────────────────────────┐
   Web / Teams / Slack / │  API Gateway (FastAPI)       │
   Email / Mobile  ─────►│  authn · tenant resolve ·    │
                        │  rate limit · idempotency ·   │
                        │  request signing · audit head │
                        └──────────────┬───────────────┘
                                       │
                        ┌──────────────▼───────────────┐
                        │  Conversation Service        │
                        │  threads · memory · profile  │
                        │  (workforce footprint, role) │
                        └──────────────┬───────────────┘
                                       │
        ┌──────────────────────────────▼──────────────────────────────┐
        │  Agent Orchestrator (LangGraph)                             │
        │  plan → retrieve → reason → verify → draft → gate → act    │
        │  checkpointed state · interrupts · retries · budgets        │
        └───┬─────────────┬──────────────┬──────────────┬─────────────┘
            │             │              │              │
   ┌────────▼───────┐ ┌───▼──────────┐ ┌─▼───────────┐ ┌▼──────────────┐
   │ Retrieval      │ │ Legal Corpus │ │ Verifier    │ │ Tool Gateway  │
   │ hybrid BM25 +  │ │ statutes ·   │ │ citation    │ │ (MCP) HRIS,   │
   │ dense + filter │ │ regs · cases │ │ resolve ·   │ │ e-sign, email,│
   │ + rerank       │ │ guidance ·   │ │ quote-span  │ │ calendar, docs│
   │                │ │ templates    │ │ · date/juris│ │ allowlisted   │
   └────────┬───────┘ └───┬──────────┘ └─┬───────────┘ └┬──────────────┘
            │             │              │              │
   ┌────────▼─────────────▼──────────────▼──────────────▼─────────────┐
   │ Postgres: tenants · users · documents · chunks · citations ·     │
   │ rules · artifacts · actions · approvals · audit_events · evals   │
   │ + pgvector + BM25 indexes + row-level security                   │
   └────────┬──────────────────────────────────────────┬──────────────┘
            │                                          │
   ┌────────▼─────────┐                      ┌─────────▼─────────────┐
   │ Approval Service │                      │ Observability         │
   │ risk tiers ·     │                      │ traces · cost ·       │
   │ reviewers · SLA  │                      │ evals · alerts        │
   └──────────────────┘                      └───────────────────────┘
```

### Answer path (read-only)

1. Resolve tenant → workforce footprint (states, headcount, employee types,
   union status, remote arrangements).
2. Classify intent (rule question, element analysis, document task, action).
3. Retrieve with hard filters: jurisdiction ∈ footprint, `status = in_force`,
   `effective_to IS NULL OR effective_to > today`, authority type weighting.
4. Rerank; require minimum evidence score; otherwise return "insufficient
   authority" rather than generating.
5. Generate against a strict schema (answer, rule, application, citations,
   confidence, assumptions, escalation).
6. **Verify**: every citation must resolve via eyecite + CourtListener/statute
   lookup, and every quoted span must appear verbatim in the retrieved text.
   Drop or repair unsupported sentences; if repair fails, downgrade confidence.
7. Persist the answer, evidence, and model/tool trace.

### Action path (write)

1. Model proposes an action as structured intent, never as free text.
2. Policy engine assigns risk tier (see `06-core-requirements.md` §5).
3. Tier 0–1: execute with idempotency key, dry-run diff recorded.
   Tier 2–3: create approval request with the exact diff, evidence, and
   consequence statement; block until a human with authority approves.
4. Execute through the tool gateway with least-privilege credentials.
5. Record before/after state, actor, timestamp, and approval chain in
   `audit_events`; emit a compensating action where reversible.

## 3. Model strategy: free-first, paid-when-justified

The gateway abstraction is the load-bearing decision. Build against LiteLLM's
OpenAI-compatible interface and treat model choice as configuration.[46]

| Tier | Use | Initial choice | Upgrade trigger |
|---|---|---|---|
| Fast/cheap | intent classification, query rewriting, extraction | small open model on Groq/Cerebras free tier | latency SLO breach |
| Reasoning | legal analysis, element mapping, drafting | strongest free-tier model available (Gemini AI Studio / OpenRouter free) | eval gap > 5 pts vs paid |
| Embeddings | retrieval | local/open embedding model (BGE/nomic class) | recall gap on eval |
| Reranker | precision | local cross-encoder | p95 latency > 800ms |
| Verifier | citation checks | deterministic code first, model only for entailment | — |

Rules: (a) no feature may hard-code a provider; (b) every model call records
provider, model, version, prompt hash, token counts, cost; (c) per-tenant
budgets and global circuit breakers; (d) cache aggressively (exact + semantic)
because legal questions repeat across tenants; (e) fallback chains must be
tested, not assumed.

## 4. What not to build

- **Do not train a legal LLM.** The evidence says retrieval and verification
  dominate; a fine-tune would be stale within a quarter of legislative sessions.
- **Do not build a vector database.** Postgres is sufficient and keeps
  provenance joins transactional.
- **Do not build an observability stack.** Langfuse + OpenTelemetry is enough.
- **Do not build a document editor.** Generate DOCX/PDF with python-docx and
  redline via diff; integrate with Word/Google Docs rather than replacing them.
- **Do not build an HRIS.** Integrate; the system of record is the customer's.

## 5. Integration surface (the actual middleware contract)

Expose one internal API and one external one:

**Internal (service-to-service, mTLS + signed requests)**
`POST /v1/answer`, `POST /v1/actions/propose`, `POST /v1/actions/{id}/execute`,
`POST /v1/documents/generate`, `GET /v1/evidence/{id}`, `GET /v1/audit/{tenant}`.

**External (customer-facing, OAuth2 client credentials + webhooks)**
- `POST /v1/threads`, `POST /v1/threads/{id}/messages` (SSE stream)
- `POST /v1/documents` (template + jurisdiction + facts → DOCX/PDF + citations)
- `POST /v1/actions` (propose) / `POST /v1/actions/{id}/approve`
- `POST /v1/footprint` (states, entities, employee classes)
- Webhooks: `answer.completed`, `action.awaiting_approval`,
  `action.executed`, `law.changed`, `document.expiring`

Middleware responsibilities, in order: TLS termination → authn → tenant
resolution → authorization (RBAC + ABAC on footprint/jurisdiction) → rate limit
(token-bucket per tenant and per user) → idempotency → request validation →
PII redaction on logs → trace propagation → response schema validation →
audit event.

Every write endpoint takes `Idempotency-Key`. Every response carries
`X-Request-Id` and `X-Trace-Id`. Every error is a typed problem document. This
is boring, and it is what makes an agent safe to point at an HRIS.

## Sources

[35] https://github.com/docling-project/docling — docling
[36] https://langfuse.com/self-hosting — langfuse
[37] https://inspect.aisi.org.uk — inspect-ai
[38] https://docs.vllm.ai — vllm
[41] https://www.courtlistener.com — courtlistener
[45] https://github.com/data-privacy-stack/presidio — presidio
[46] https://docs.litellm.ai/docs/proxy/quick_start — litellm
[47] https://modelcontextprotocol.io — mcp
[48] https://www.paradedb.com/blog/hybrid-search-in-postgresql-the-missing-manual — paradedb-hybrid
[49] https://free.law/projects/eyecite — eyecite
[50] https://github.com/lexpredict/lexpredict-lexnlp — lexnlp
[51] https://github.com/Open-Source-Legal/OpenContracts — opencontracts
[52] https://docs.ragas.io/en/stable — ragas
[53] https://kanopylabs.com/blog/guardrails-ai-vs-nemo-guardrails-vs-llm-guard — guardrails-compare
[54] https://supabase.com/pricing — supabase-pricing
[55] https://qdrant.tech/pricing — qdrant-pricing
[56] https://temporal.io/solutions/ai — temporal
[57] https://www.langchain.com/langgraph — langgraph
