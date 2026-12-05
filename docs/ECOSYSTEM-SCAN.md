# Ecosystem Scan — GitHub and Published Literature

**Date:** 2026-12-04 · **Method:** authenticated `gh search repos` (18 queries × 12
results, plus 30 pinned repositories fetched via the API) and OpenAlex
`title_and_abstract.search` (12 queries, 2021+, 96 works). Raw data:
`docs/data/github_repos.json`, `docs/data/literature.json`.

Stars and licenses are as returned by the GitHub API on that date. They are
popularity and legal signals, not quality judgments.

## 1. Bottom line

**No open-source project is a US employment-law assistant for 1–500 employee
employers.** The 203 repositories cluster into six adjacent layers, and the
closest architectural analogues are either wrong jurisdiction (Taiwan, China),
wrong buyer (law firms), or wrong layer (document parsing, generic RAG).

Simba should **borrow the commodity layers, own the legal answer engine, the
action policy, and the benchmark.** That is also where every serious project in
this scan has left a gap.

## 2. GitHub map

### 2.1 Legal assistants and legal RAG

| Repo | ★ | License | Last push | What it is | Verdict |
|---|---:|---|---|---|---|
| `PKU-YuanGroup/ChatLaw` | 7,641 | AGPL-3.0 | 2025-01 | Chinese legal LLM + retrieval | Research reference only; AGPL and wrong jurisdiction |
| `aa0101181514/tw-legal-rag` | 387 | other | 2026-12-05 | Taiwan legal MCP server + CLI: judgments, statutes, citation checking | **Closest architecture to Simba** (MCP, citation check, CLI). Wrong jurisdiction, non-standard license |
| `thomasunise/casecite` | 353 | Apache-2.0 | 2026-11 | Self-hosted legal RAG for caselaw research and document analysis | Useful reference for corpus + UI; no employment content, no actions |
| `lawglance/lawglance` | 344 | Apache-2.0 | 2026-09 | Free RAG legal assistant | Thin; good for a quick read of the naive pattern |
| `Ali-Marandi/FinLegal-Chat` | 107 | none | — | Financial legal document chatbot | Not relevant |
| `Vaquill-AI/ms-word-addin` | 83 | Apache-2.0 | — | Legal AI assistant as a Word add-in | Reference for document UX |

**Observation:** every one is a *research tool*. None has jurisdiction
versioning, attorney-authored content, approval gates, or an audit trail.
`tw-legal-rag` is the only one that treats citation checking as a first-class
feature, which is the right instinct.

### 2.2 Document intelligence

| Repo | ★ | License | Verdict |
|---|---:|---|---|
| `docling-project/docling` | 71,455 | MIT | **Adopt** for PDF/DOCX/OCR ingestion |
| `datalab-to/marker` | 41,184 | Apache-2.0 | Fallback for high-fidelity PDF → Markdown |
| `Unstructured-IO/unstructured` | 15,817 | Apache-2.0 | Fallback for exotic formats |
| `Open-Source-Legal/OpenContracts` | 1,572 | MIT | Reference for annotation, document intelligence, agentic DMS |

### 2.3 Citation infrastructure

| Repo | ★ | License | Last push | Verdict |
|---|---:|---|---|---|
| `freelawproject/eyecite` | 307 | BSD-2 | 2026-12 | **Adopt** — citation extraction, tested at scale |
| `unitedstates/citation` | 255 | CC0 | 2020 | Reference; stale |
| `unitedstates/uslaw.link` | 84 | CC0 | 2022 | Reference for citation resolution URLs |
| CourtListener / Free Law Project | — | API terms | active | Case corpus + resolver; read API terms before production |

### 2.4 Benchmarks and datasets

| Repo | ★ | License | What it gives us |
|---|---:|---|---|
| `HazyResearch/legalbench` | 663 | none stated | 162-task legal reasoning taxonomy — reuse the task design, not the data |
| `The-Atticus-Project/cuad` | 580 | none stated | Clause extraction methodology |
| `zeroentropy-ai/legalbenchrag` | 221 | MIT | Span-level retrieval scoring — the right shape for our retrieval eval |

**None covers employment law, jurisdiction-scoped questions, document
completeness, or action safety.** That is the ELAB gap, confirmed.

### 2.5 Generic RAG / agent platforms

| Repo | ★ | License | Why not adopt as the engine |
|---|---:|---|---|
| `infiniflow/ragflow` | 95,176 | Apache-2.0 | Excellent ingestion/RAG, but no hard jurisdiction/date filtering semantics, no action policy or audit chain |
| `onyx-dot-app/onyx` | 33,668 | other | Enterprise search assistant; wrong product shape |
| `letta-ai/letta` | 25,650 | Apache-2.0 | Stateful agents with memory; interesting for matter memory, not for legal verification |
| `langchain-ai/langgraph` | 45,839 | MIT | Candidate orchestration runtime; Simba is currently building a smaller deterministic engine instead (see `docs/ARCHITECTURE.md`) |
| `temporalio/temporal` | 24,883 | MIT | Durable workflows for multi-day obligations; adopt later, not now |

### 2.6 Model gateway, eval, safety

| Repo | ★ | License | Role |
|---|---:|---|---|
| `BerriAI/litellm` | 64,510 | other (custom) | **Adopt** as the only model egress; read license terms |
| `vllm-project/vllm` | 98,226 | Apache-2.0 | Self-hosted inference when volume justifies |
| `promptfoo/promptfoo` | 28,009 | MIT | Prompt/agent red-teaming and regression |
| `vibrantlabsai/ragas` | 16,547 | Apache-2.0 | Retrieval/generation triage metrics |
| `UKGovernmentBEIS/inspect_ai` | 3,424 | MIT | **Adopt** as the evaluation runner |
| `guardrails-ai/guardrails` | 7,668 | Apache-2.0 | Output schema/validators |
| `NVIDIA-NeMo/Guardrails` | 7,638 | other | Conversational rails; optional |
| `protectai/llm-guard` | 3,223 | MIT | Input/output scanning |
| `data-privacy-stack/presidio` | 12,196 | MIT | **Adopt** for PII detection/redaction |
| `pgvector/pgvector` | 23,930 | PostgreSQL | **Adopt** for vector search in Postgres |

### 2.7 HR and compliance domain

| Repo | ★ | License | What it is | Verdict |
|---|---:|---|---|---|
| `frappe/hrms` | 9,197 | GPL-3.0 | HR + payroll | Data-model reference only; GPL is a distribution trap for a closed product |
| `orangehrm/orangehrm` | 1,166 | GPL-3.0 | HRM suite | Same |
| `odoo/odoo` | 56,324 | other (LGPL/custom) | ERP with HR | Integration target, not a dependency |
| `stepanogil/autonomous-hr-chatbot` | 463 | MIT | Toy HR agent with tools | Pattern reference for tool calling; not production |
| `strongdm/comply` | 1,596 | Apache-2.0 | SOC 2 compliance automation | Useful for our own SOC 2 later |
| `theopenlane/core` | 343 | Apache-2.0 | Compliance automation platform | Same |

**Observation:** the HR open-source world is HRIS/payroll, not employment-law
advice. Nobody is assembling a 50-state legal corpus with provenance. That is
the moat, and it is a content moat more than a code moat.

## 3. Literature

| Work | Year | Venue | Citations | Finding that matters |
|---|---|---:|---|---|
| *Large Legal Fictions: Profiling Legal Hallucinations in LLMs* | 2024 | J. Legal Analysis | 964 | LLMs hallucinate legal content at ≥58%; they cannot reliably predict their own errors and accept false premises |
| *LegalBench* | 2023 | NeurIPS D&B | 710 | Legal reasoning decomposes into six task types; 162 tasks; 20 LLMs evaluated |
| *LegalBench-RAG* | 2024 | arXiv | 274 | Isolates retrieval quality; retrieval is the measured bottleneck |
| *CBR-RAG: Case-Based Reasoning for RAG in Legal QA* | 2024 | Lecture Notes CS | 299 | Case-based retrieval structures improve legal QA over flat chunking |
| *A Survey on Legal Judgment Prediction* | 2023 | IEEE Access | 221 | LJP datasets/metrics are mature; outcome prediction is not our product |
| *Enhancing Precision and Interpretability of RAG in Legal Technology: A Survey* | 2025 | IEEE Access | 153 | Precision and interpretability are the open problems, not fluency |
| *LexRAG: Benchmarking RAG in Multi-Turn Legal Consultation* | 2025 | SIGIR | 57 | Multi-turn legal consultation is now measurable — conversation quality is a benchmark, not a vibe |
| *Auditing Work: NYC's Algorithmic Bias Audit Regime* | 2024 | FAccT | 112 | Bias-audit regimes are operational reality; AEDT documentation is a product requirement |
| *AI in HRM* | 2021 | Int. J. HRM | 1,900 | HRM's AI adoption is broad but evidence on outcomes is thin |
| *HRM in the Age of Generative AI* | 2023 | HRM Journal | 1,532 | GenAI shifts HR work toward judgment and verification |
| *Better Call GPT: Comparing LLMs Against Lawyers* | 2024 | arXiv | 108 | Models can match lawyers on some narrow tasks; verification remains the differentiator |
| *LexEval* | 2024 | NeurIPS | 142 | Chinese legal benchmark with cognitive levels; useful taxonomy |

## 4. Five conclusions

1. **Retrieval is the product.** Every serious project and paper converges on
   retrieval precision and source structure, not model size.
2. **RAG does not remove hallucination.** Citation *support* (not citation
   existence) is the failure mode; a verifier is mandatory.
3. **Nobody benchmarks employment advice.** LegalBench measures reasoning,
   LegalBench-RAG measures retrieval, LexRAG measures multi-turn consultation.
   None measures "does this law apply to my 40-person Ohio company."
4. **Multi-turn consultation is now a first-class benchmark surface** (LexRAG),
   which validates the conversational requirement and gives us a design model.
5. **Action safety has no open benchmark at all.** The AEDT audit literature
   covers hiring tools; nothing covers "agent executes an HR action." ELAB's
   action family is genuinely novel.

## 5. Build vs borrow (decision)

| Simba component | Decision | Pick |
|---|---|---|
| Turn engine / state machine | **Build** | `simba/` — deterministic pipeline, no framework |
| Authority store + versioning | **Build** | Postgres schema in `docs/ARCHITECTURE.md` |
| Retrieval fusion + hard filters | **Build** | BM25 + pgvector behind one interface |
| Citation verifier | **Build** on eyecite | quote-span check + resolver |
| Ingestion | **Borrow** | Docling (MIT) |
| Model gateway | **Borrow** | LiteLLM |
| Eval runner | **Borrow** | Inspect AI |
| Observability | **Borrow** | Langfuse |
| PII redaction | **Borrow** | Presidio |
| Durable workflows | **Borrow later** | Temporal |
| HRIS connectors | **Build thin MCP servers** | Never fork a GPL HRIS |
| Content (authorities, templates) | **Own** | attorney-reviewed pipeline |

## 6. Licensing red flags

- **AGPL-3.0:** ChatLaw, LexNLP. Network use triggers source obligations; do
  not embed in a closed product without legal review.
- **GPL-3.0:** frappe/hrms, OrangeHRM. Distribution of a derivative is
  copyleft; use as a data-model reference, not a dependency.
- **Custom/“other”:** LiteLLM, pgvector, Onyx, NeMo Guardrails, Odoo. Read the
  actual text before shipping; GitHub's label is not the license.
- **No license stated:** LegalBench, CUAD. Absence is not permission; cite the
  papers, do not redistribute the data.

## 7. Read these first

1. *LegalBench* (task taxonomy)
2. *LegalBench-RAG* (retrieval scoring)
3. *Large Legal Fictions* (failure modes)
4. *LexRAG* (multi-turn consultation)
5. *Auditing Work* (NYC bias audits — the action-safety analogue)

## 8. Limits of this scan

Stars are not quality; the search API caps at 12 results per query; OpenAlex
relevance ranking is imperfect and English-biased; private repositories and
non-GitHub projects are invisible; licenses and activity change. Re-run the
scan quarterly and diff `docs/data/`.
