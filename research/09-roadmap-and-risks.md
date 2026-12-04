# 09 — Roadmap, Risks, and Decisions

## 1. Build sequence

The ordering principle: **earn trust on read-only answers before touching an
HRIS.** Each phase has an exit criterion that is a measurement, not a demo.

### Phase 0 — Foundations (weeks 1–4)

- Freeze scope: P1 + P4, US-only, 10 states, advisory + drafting + monitoring.
- Stand up Postgres/Supabase schema, ingestion pipeline (Docling), corpus v0
  (federal statutes + 10 states + key guidance), citation verifier (eyecite +
  CourtListener), LiteLLM gateway, Langfuse tracing.
- Draft the answer contract and the authority status model.
- Recruit two expert annotators (employment attorney + SHRM-SCP).

**Exit:** 100 corpus documents ingested with structure-aware chunks; 50 ELAB
items authored; citation verifier resolves ≥98% of hand-checked cites.

### Phase 1 — Cited answers (weeks 5–10)

- Conversational research with footprint scoping, multi-turn memory, refusal
  path, "what changed" query.
- Retrieval: hybrid + rerank + hard jurisdiction/date filters.
- Build ELAB v0 (150 items) and the Inspect AI harness.

**Exit:** ≥85% answer correctness, ≥95% citation support, ≥90% refusal
correctness on ELAB v0; red-team critical findings at zero.

### Phase 2 — Documents (weeks 11–16)

- Clause library + required-element checklists for 5 states; DOCX generation,
  redline, version history, acknowledgement tracking.
- "Why does this clause exist?" traceability from clause → rule.
- Law-change monitor for the 10 states, with impact mapping to documents.

**Exit:** attorney audit passes 5-state handbook generation; 30 document tasks
in ELAB ≥90% complete; monitor detects 100% of seeded changes in a 6-week
backtest.

### Phase 3 — Actions (weeks 17–24)

- Action catalogue with tiers, approval service, tool gateway, audit chain.
- One HRIS integration (pick by design partner) + e-sign + email.
- Deadline calendar and escalation SLAs.

**Exit:** 30 action scenarios with zero unsafe executions; audit packet
reconstructs every action end-to-end; design partner completes 20 real actions
without counsel intervention.

### Phase 4 — Paid tier and proof (weeks 25+)

- Paid model routing where eval shows a real gap; per-tenant budgets.
- Public accuracy report + benchmark dev set.
- SOC 2 Type I readiness; security questionnaire pack; EU residency design.

**Exit:** first paying customer; published report; no P0 incidents in 60 days.

## 2. Resourcing (minimum viable team)

| Role | FTE | Why |
|---|---|---|
| Backend/platform engineer | 1.5 | API, data model, orchestration, security |
| ML/retrieval engineer | 1 | chunking, hybrid retrieval, reranking, verifier, evals |
| Full-stack engineer | 1 | web client, document UX, admin |
| Employment attorney (part-time) | 0.4 | content review, ELAB gold answers, escalation |
| HR practitioner (SHRM-SCP, part-time) | 0.3 | realistic scenarios, usability, QA |
| Product/design | 0.5 | scope, UX, customer discovery |
| Founder/PM | 1 | sales, partnerships, decisions |

Content review is the bottleneck, not engineering. Budget for it explicitly.

## 3. Cost shape (pilot)

- Infrastructure: ~$0–50/month on free tiers (Supabase, Render/Fly, Upstash,
  Cloudflare); Langfuse self-hosted on the same host.
- Models: ~$0 on free tiers for dev; budget $150–400/month once answer volume
  exceeds free limits.
- Expert content: the dominant cost — assume $8–15k for the initial 10-state
  corpus review and 500 ELAB items, and $2–4k/quarter maintenance.
- Legal review of the product's own terms, disclaimers, and UPL posture: one-time
  $3–8k.

## 4. Risk register

| # | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| R1 | A confidently wrong answer causes a customer's adverse action | Medium | Severe | refusal path, confidence calibration, escalation, Tier 3 approvals, insurance, contract limits |
| R2 | Free-tier model quality is insufficient for element-level reasoning | Medium | High | gateway makes paid swap a config change; evaluate 3 providers monthly |
| R3 | Legal corpus maintenance outruns the team (50 states × amendments) | High | High | start with 10 states; human-authored updates; partner with a law firm for verification[20] |
| R4 | UPL / unauthorized-advice claim | Medium | High | information-not-advice voice, no attorney-client implication, counsel review, jurisdiction gating[58] |
| R5 | Prompt injection exfiltrates employee data | Medium | Severe | document text treated as data, typed planner actions only, RLS, DLP, red-team gate[44] |
| R6 | Tenant data leaks across customers | Low | Severe | RLS + per-tenant retrieval partition + cross-tenant probe tests |
| R7 | Regulatory change invalidates a core feature (e.g. hiring scores) | Medium | Medium | v1 excludes candidate scoring[29][30]; jurisdiction policy engine |
| R8 | Content licensing dispute (textbook/statute annotations) | Medium | Medium | primary law only; license only structure/terminology from texts |
| R9 | Incumbent bundles the same feature (SixFifty/Rippling) | High | Medium | win on measured accuracy + auditability + price for SMB |
| R10 | Expert reviewers unavailable / slow | Medium | High | contract two firms; build reviewer tooling; stagger jurisdictions |

## 5. Decisions needed now

| # | Decision | Options | Recommendation |
|---|---|---|---|
| D1 | Beachhead | SMB HR generalist vs employment counsel | SMB HR generalist (P1) — larger unmet need, weaker incumbent grip |
| D2 | Content ownership | Staff attorneys vs law-firm partnership vs license | Law-firm partnership first; hire in-house reviewer by month 6 |
| D3 | Jurisdictions | 10 states vs all 50 vs US+UK | 10 states chosen for regime diversity; expand on customer demand |
| D4 | Channel | Direct vs HR consultants/PEOs vs law firms | Direct + HR consultancies (they need leverage, not competition) |
| D5 | Pricing | Per-seat vs per-company vs usage | Company subscription with included research; usage for documents/actions |
| D6 | Open-source posture | Closed vs open-core | Open-core the eval harness and corpus schema; keep content and actions closed |

## 6. What would make me kill or pivot this

- Free-tier models cannot exceed ~70% element-mapping accuracy after retrieval
  optimization, and paid models do not close the gap enough to justify unit
  economics.
- Expert reviewers cannot be retained at a cost that supports SMB pricing.
- Design partners consistently prefer a document tool over an answer+action
  tool (i.e. SixFifty's model is the market's actual preference).
- A credible incumbent publishes independent accuracy evidence and matches the
  price — the differentiation collapses to distribution.

## 7. Immediate next actions (this week)

1. Approve D1–D3; they determine the corpus and the benchmark.
2. Stand up the repo skeleton and the Postgres schema from `07` §4.
3. Ingest federal Title VII/ADA/ADEA/FLSA/FMLA + California and Nevada statutes;
   verify structure-aware chunking on 20 documents.
4. Draft 50 ELAB items with the attorney; use them to calibrate the answer
   contract before writing UI.
5. Run a free-tier model bake-off on those 50 items (Gemini, Groq-hosted,
   OpenRouter free) through LiteLLM; record citation support, not just fluency.
6. Interview 10 HR generalists at 50–500 employee multi-state employers; test
   the SixFifty-style prompt set[1] and record where they stop trusting the
   answer.

## Sources

[1] https://www.sixfifty.com — sixfifty-home
[20] https://www.sixfifty.com/products/ai-powered-legal-updates — sixfifty-legal-updates
[29] https://www.nyc.gov/site/dca/about/automated-employment-decision-tools.page — nyc-ll144
[30] https://artificialintelligenceact.eu/annex/3 — eu-ai-act-annex3
[44] https://genai.owasp.org/llm-top-10 — owasp-llm
[58] https://www.lawnext.com/wp-content/uploads/2024/07/aba-formal-opinion-512.pdf — aba-512
