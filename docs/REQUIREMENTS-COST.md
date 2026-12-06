# Simba — requirements and monthly cost

**Scope:** US employment law, employers with 1–500 employees, web first.
Prices are list prices verified 2026-12-06 (Supabase, Render, Fly, Vercel,
Upstash, Clerk, Resend, OpenAI). They move; re-check before committing.

What exists today: engine, corpus (20 authorities), CLI, FastAPI skeleton,
static Pyodide demo on Pages. What does not: auth, tenancy, persistence, UI,
billing, documents, approvals.

---

## 1. Frontend

### Required screens (pilot)

| Screen | Behaviour | Notes |
|---|---|---|
| Sign in / up | email + Google, magic link | delegate to auth provider |
| Onboarding | company name, work states, headcount band, industry, counsel contact | states + headcount drive every answer |
| Ask | question box, state selector, headcount, optional facts (within 75 miles, gross volume) | mobile-friendly |
| Answer | coverage findings, answer, confidence, assumptions, deadlines, escalate, evidence panel with verbatim quote + source link | stream prose, render citations only after verification |
| History | list of questions, reopen answer, export PDF | tenant-scoped |
| Admin | users/roles, usage, kill switch, audit export | owner/admin only |
| Billing (later) | plan, seats, invoices | Stripe |

### Required screens (production, after pilot)

Documents (draft, version, redline, approve, acknowledge), approvals inbox,
deadline calendar, law-change feed, multi-user review notes.

### Stack

- Next.js (App Router) + TypeScript, Tailwind, shadcn/ui.
- Server-side session; no tokens in localStorage.
- SSE or streaming fetch for answers; the answer contract is the render model.
- Accessibility: keyboard nav, contrast, screen-reader labels on evidence.
- Hosting: Vercel Hobby (free, fine to start) or Pages for the marketing/demo
  only. The product app and the demo are separate surfaces.

### Effort

Pilot UI: ~3–4 weeks for one full-stack developer. Production surfaces
(documents/approvals/admin): +6–8 weeks. This is the largest engineering line,
not the infrastructure.

---

## 2. Backend

### Services

| Service | Responsibility | Today |
|---|---|---|
| API (FastAPI) | authn/authz, tenant, ask, answer contract, actions | skeleton exists |
| Worker | corpus ingest, law-change polling, embeddings, eval runs | not built |
| Postgres | tenants, users, answers, authorities, actions, audit | not built |
| Object storage | source PDFs, generated DOCX/PDF | not built |
| Redis | rate limits, idempotency keys, cache | not built |
| LLM gateway | routing, fallback, per-tenant budget (LiteLLM or direct) | adapter exists |
| Auth | identity, sessions, orgs | not built |

### Data model (minimum)

```
tenants(id, name, states[], headcount, industry, created_at)
users(id, email, name)
memberships(tenant_id, user_id, role)           -- owner/admin/member/viewer
matters(id, tenant_id, title, facts jsonb)
answers(id, tenant_id, matter_id, question, contract jsonb, model, cost_cents,
        created_at)
citations(answer_id, authority_id, quote, verified)
authorities(id, citation, jurisdiction, type, status, effective_from,
            effective_to, source_url, text, retrieved_at)
actions(id, tenant_id, type, tier, payload, status, approved_by, executed_at)
audit_events(id, tenant_id, actor, event, payload_hash, prev_hash, created_at)
documents(id, tenant_id, type, state_snapshot, version, storage_path)
usage_events(tenant_id, kind, tokens_in, tokens_out, cost_cents, at)
```

Row-level security on `tenant_id`; tenant comes from the token, never the body.
Audit chain: `prev_hash` + `payload_hash`, append-only.

### Jobs

- Corpus ingest on a schedule (eCFR daily; USC per release point; state sources
  need a licensed API or curated imports).
- Law-change diff → impact mapping to affected answers/documents.
- Nightly eval run on the bench; publish pass rate per model.
- Usage rollups for billing.

---

## 3. API middleware requirements

These are the difference between a demo and a product. Each is small; skipping
one is how a legal product leaks another tenant's data.

| # | Middleware | Requirement | Implementation |
|---|---|---|---|
| 1 | Authentication | verify JWT signature + expiry, cache JWKS | auth provider SDK, 60s JWKS cache |
| 2 | Tenant resolution | tenant id from token claim only; reject if body disagrees | dependency on every route |
| 3 | Authorization | RBAC per route; action tier gates | policy table, 403 with code |
| 4 | Rate limiting | per tenant + per IP; token bucket | Redis (Upstash) |
| 5 | Quotas / metering | answers/month, tokens/month; 429 on overage | usage_events + counter |
| 6 | Idempotency | required on POST actions; 24h key store | Redis key → response |
| 7 | Validation / limits | schema-validated body; ≤32 KB question; facts whitelist | Pydantic |
| 8 | Budgets / timeouts | per-turn token + wall-clock cap; max steps | engine config, hard stop |
| 9 | CORS / headers | allowlist origins; HSTS, nosniff, frame-deny | middleware |
| 10 | CSRF | required if cookie sessions | double-submit token |
| 11 | Audit head | request id, tenant, user, model, evidence ids, latency, cost | event written before response |
| 12 | PII redaction | strip emails/SSNs/health from logs and traces | logging filter |
| 13 | Error envelope | stable codes, no stack traces, no PII | exception handler |
| 14 | Tracing | traceparent propagation to Langfuse/OTel | instrumentation |
| 15 | Kill switch | per tenant, per action type, global | feature flags table |
| 16 | Webhook verification | Stripe/email signatures | provider SDK |

Non-negotiable for this domain: 2, 3, 6, 8, 11, 15. The rest can land in the
first two weeks of the pilot.

---

## 4. Monthly cost

### Assumptions

- Answer = 4,000 input tokens (5 authorities + prompt) and 400 output tokens.
- +20% for retries, evals, and failed calls.
- Model prices: Luna $0.10/$0.50 per 1M; Terra $1.00/$5.00; Sol $2.00/$10.00.
- No embeddings assumed; BM25 runs in-process. Add ~$1–5/mo if pgvector is used.
- Excludes people, legal review, insurance, incorporation.

Per-answer model cost: **$0.0006 (Luna), $0.006 (Terra), $0.012 (Sol)**.

### Scenarios

| Scenario | Tenants | Answers/mo | Stack | Total/mo | Per answer |
|---|---:|---:|---|---:|---:|
| Demo (now) | 0 | 0 | GitHub Pages, extractive composer | **$0** | — |
| Pilot lean | 5 | 2,000 | Fly 512MB, Supabase Free, Upstash Free, Clerk Free, Resend Free, Terra | **$19** | $0.009 |
| Pilot standard | 20 | 5,000 | Fly 1GB, Supabase Pro, Upstash $10, Clerk Pro, Vercel Hobby, Terra | **$105** | $0.021 |
| Production | 50 | 15,000 | Render Starter ×2, Supabase Pro + compute, Upstash, Clerk Pro, Resend Pro, Vercel Pro, observability | **$262** | $0.017 |
| Production, frontier model | 50 | 15,000 | same, Sol instead of Terra | **$370** | $0.025 |
| Growth | 250 | 60,000 | Render Standard ×3, Supabase Pro + compute, Upstash 1GB, Clerk, Resend, Vercel, observability, storage | **$757** | $0.013 |
| Growth, frontier model | 250 | 60,000 | same, Sol | **$1,189** | $0.020 |

Line-item detail for production ($262):

```
Render Starter x2 (API + worker)        $14
Supabase Pro + small compute            $35
Upstash Redis (fixed 250MB)             $10
Clerk Pro                               $25
Resend Pro                              $20
Vercel Pro                              $20
Observability (Sentry/Langfuse)         $30
Model, Terra, 15k answers + 20%        $108
```

### What is not in those numbers

| Cost | Range | When |
|---|---|---|
| Employment attorney review | $2,000–7,000/mo (10–20 h at $200–350/h) | from first design partner; this is the real content cost |
| Full-stack engineer | $8,000–15,000/mo contract, or founder time | until funding |
| SOC 2 Type I | $15,000–40,000 one-time, then audit | enterprise deals |
| Supabase Team (SOC 2, SSO) | $599/mo | when a buyer asks |
| Domain | ~$12/yr | now |
| Stripe fees | 2.9% + $0.30/txn | at first payment |

**Break-even:** at $199/mo per SMB, 2 paying customers cover the production
scenario ($262/mo infra+model). The cost that does not scale down is attorney
review.

### Cost controls that must be built with the API

- Per-tenant monthly token budget, hard 429, not a warning.
- Model routing: cheap model for extraction/classification, better model only
  for the final composition, cached evidence packs.
- Cache identical (question, footprint, as-of) answers for 24h: in a pilot,
  repeat questions are common and free.

---

## 5. Build order and what it costs to get to first paying customer

1. **Weeks 1–2 — tenancy + auth + persistence.** Supabase (DB + auth + RLS),
   tenant middleware, answers/history. Cost: $0–25/mo.
2. **Weeks 2–4 — real UI.** Ask, answer, evidence, history. Vercel Hobby $0.
3. **Weeks 4–5 — model composer live.** One key, budget caps, evals. $15–40/mo.
4. **Weeks 5–6 — actions + approvals (tier 0–2 only).** Audit chain. No HRIS yet.
5. **Week 6+ — documents.** DOCX/PDF generation, versioning, acknowledgement.

Target at first customer: **$20–110/mo** infrastructure, $260/mo at 50 tenants.
The product is not expensive to run. It is expensive to make legally correct.
