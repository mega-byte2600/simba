# Executive Brief — Employment Law AI Assistant

**Date:** 2026-12-03 · **Scope:** US employment law, HR buyer, conversational + agentic
**Full evidence:** `01`–`09` in this directory; every claim below is sourced there.

## The finding that should drive the product

The market has three strong incumbents with three different moats, and each is
missing what the others have:

- **Compliance-content companies** (SixFifty, ComplianceHR/Littler, Mineral) own
  multi-state law and documents, but treat AI as merge/drafting convenience and
  publish no accuracy evidence.[1][2][3][4][20]
- **Legal-AI platforms** (Harvey, CoCounsel, Protégé) reason well over documents
  and are priced for lawyers; they do not own employment-law content, HR
  workflow, or the employee-facing surface.[5][21][22]
- **HRIS/PEO vendors** (Rippling, Gusto, G-P, Workday, ADP) own the system of
  record and permissions, but not jurisdiction depth.[23][24][25][61][62]

Nobody owns the intersection: **a cited, jurisdiction-scoped answer that is then
executed as a completed task, for a non-lawyer, with an audit trail.** That is
the product.

## Six findings that become requirements

1. **AI must not author law.** SixFifty's credibility comes from attorneys
   writing and third-party-verifying every legal update; the model only places
   changes inside documents.[20] Copy this division of labour.
2. **RAG does not eliminate hallucination.** Independent preregistered testing
   found material error in flagship legal RAG products, and legal hallucination
   in general models measured at ≥58%.[8][7] Provenance and verification are the
   product, not a feature.
3. **Retrieval is the binding constraint.** LegalBench-RAG exists because prior
   benchmarks scored generation, not the retrieval that determines correctness.[9]
   Structure-aware chunking plus hard jurisdiction/effective-date filters is the
   highest-leverage engineering work.
4. **Regulation is volatile, so versioning is a feature.** EEOC AI guidance was
   pulled from its site in 2025 while Title VII/ADA exposure remained;[70]
   Colorado repealed and replaced its AI Act before duties began.[19][72] The
   data model needs `status`, `status_as_of`, and `supersedes`.
5. **Agentic action must be tiered and human-gated.** The best incumbent pattern
   is explicit confirmation before any action executes.[24] Tier 2+ actions need
   approval; hiring scores and auto-terminations are prohibited in v1 (they
   trigger NYC LL144[29] and EU AI Act Annex III(4)[30]).
6. **The MBA canon is the information architecture.** HBS's seven-module human
   capital course (hire → socialize → perform → reward → develop/exit →
   structure → future)[13] and Wharton's LGST 8080 scope (discrimination, pay
   equity, leave/accommodation, wage-hour, multi-jurisdiction conflict)[11] are
   the lifecycle and doctrine skeleton to encode.

## What to build (v1)

- Conversational research with a strict, machine-checkable answer contract:
  rule, application, citations with pin cites, jurisdiction, effective date,
  confidence, assumptions, escalation flag.
- State-specific document generation with redline, required-element checklists,
  version history, and "why does this clause exist?" traceability.
- Law-change monitoring per customer footprint, with impact mapping into their
  documents.
- Typed agentic actions (0–4 risk tiers) with approval routing, idempotency, and
  a hash-chained audit log.
- A refusal path that is socially acceptable to use. "I cannot verify that" must
  be a designed outcome, not a failure.

Out of scope for v1: candidate scoring, employee-facing advice, litigation
prediction, immigration, unionized labor relations.

## Stack (free-first, paid on evidence)

| Layer | Choice | Upgrade trigger |
|---|---|---|
| Model gateway | LiteLLM proxy over Gemini AI Studio / Groq / Cerebras / OpenRouter free tiers[46] | eval gap > 5 pts vs paid model |
| Data | Supabase Postgres + pgvector + BM25 (`pg_search` where licensed)[54][48] | > 400 MB or p95 > 300 ms |
| Ingestion | Docling for PDF/DOCX/OCR[35] | fidelity failures on golden set |
| Orchestration | LangGraph for turns/approvals; Temporal for multi-day obligations[57][56] | workflow complexity |
| Tools | MCP gateway with allowlists and per-tenant credentials[47] | — |
| Eval | Inspect AI + RAGAS triage + custom scorers[37][52] | — |
| Observability | self-hosted Langfuse + OTel GenAI attributes[36] | — |
| Law sources | eCFR, Federal Register, CourtListener, Congress.gov, Open States[39][40][41][42][43] | — |

Infrastructure cost at pilot: roughly $0–50/month. The real cost is expert
content review — budget it as a first-class line item, not overhead.

## The number that matters

Not a benchmark score. This sentence, which no competitor can currently say:

> On 500 expert-authored employment-law tasks across 10 states and 5 task
> families, the system answers X% correctly, supports Y% of citations, is
> calibrated within Z points, refuses when it should, and has never executed an
> unapproved consequential action.

Build the benchmark (ELAB) in parallel with the product; it is both the quality
gate and the marketing asset.

## Decisions needed this week

1. Beachhead: SMB HR generalist (recommended) vs employment counsel.
2. Content ownership: law-firm partnership first, in-house reviewer by month 6.
3. Jurisdictions: 10 states chosen for regime diversity, not population.
4. Pricing: company subscription including research; usage for documents/actions.
5. Channel: direct + HR consultancies.

## Honest risks

- A confidently wrong answer that causes an adverse action is the existential
  risk; the mitigations are refusal, calibration, Tier 3 approvals, and
  insurance — not better marketing.
- Free-tier models may not clear the element-reasoning bar; the gateway makes
  the paid swap cheap, but unit economics for SMB are unproven.
- Content maintenance across 50 states can outrun a small team; start with 10.
- An incumbent can bundle the feature; the defence is measured accuracy,
  auditability, and price — in that order.

## Sources

[1] https://www.sixfifty.com — sixfifty-home
[2] https://www.sixfifty.com/products/research — sixfifty-research
[3] https://www.littler.com/products-services/compliancehr — compliancehr
[4] https://mitratech.com/products/mineral-elite — mineral-elite
[5] https://www.harvey.ai/blog/ai-for-employment-law — harvey-employment
[7] https://arxiv.org/abs/2401.01301 — large-legal-fictions
[8] https://reglab.stanford.edu/publications/hallucination-free-assessing-the-reliability-of-leading-ai-legal-research-tools — stanford-hallucination
[9] https://arxiv.org/abs/2408.10343 — legalbench-rag
[11] https://lgst.wharton.upenn.edu/programs/mba/course-descriptions — wharton-lgst-mba
[13] https://www.hbs.edu/faculty/Pages/item.aspx?teaching=205 — hbs-managing-human-capital
[19] https://venpo.com/glossary/colorado-ai-act — colorado-ai-act
[20] https://www.sixfifty.com/products/ai-powered-legal-updates — sixfifty-legal-updates
[21] https://legal.thomsonreuters.com/en/products/cocounsel-legal — cocounsel
[22] https://www.lexisnexis.com/en-us/products/protege.page — protege
[23] https://www.globalization-partners.com/gia — gp-gia
[24] https://www.rippling.com/platform/ai — rippling-ai
[25] https://gusto.com/company-news/gus-ai-assistant — gusto-gus
[29] https://www.nyc.gov/site/dca/about/automated-employment-decision-tools.page — nyc-ll144
[30] https://artificialintelligenceact.eu/annex/3 — eu-ai-act-annex3
[35] https://github.com/docling-project/docling — docling
[36] https://langfuse.com/self-hosting — langfuse
[37] https://inspect.aisi.org.uk — inspect-ai
[39] https://www.ecfr.gov/developers/documentation/api/v1 — ecfr-api
[40] https://www.federalregister.gov/developers/documentation/api/v1 — federalregister-api
[41] https://www.courtlistener.com — courtlistener
[42] https://api.congress.gov — congress-api
[43] https://docs.openstates.org/api-v3 — openstates
[46] https://docs.litellm.ai/docs/proxy/quick_start — litellm
[47] https://modelcontextprotocol.io — mcp
[48] https://www.paradedb.com/blog/hybrid-search-in-postgresql-the-missing-manual — paradedb-hybrid
[52] https://docs.ragas.io/en/stable — ragas
[54] https://supabase.com/pricing — supabase-pricing
[56] https://temporal.io/solutions/ai — temporal
[57] https://www.langchain.com/langgraph — langgraph
[61] https://www.adp.com/what-we-offer/ai-solutions/ai-agents — adp-ai-agents
[62] https://hrtechedge.com/ai-in-hr/workday-introduces-illuminate-ai-agents-to-transform-hr-finance-and-industry-workflows — workday-illuminate
[70] https://www.cooley.com/news/insight/2025/2025-02-21-gone-but-not-forgotten-federal-laws-still-apply-despite-guidance-disappearance-act — cooley-eeoc
[72] https://leg.colorado.gov/bills/sb26-189 — co-sb26-189
