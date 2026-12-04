# 02 — Academic Literature and Benchmark Evidence

## 0. What the literature actually supports

Three findings are robust enough to design against:

1. **General-purpose models are not safe legal answerers.** Measured legal
   hallucination is high (≥58% in one systematic study) and models are poor at
   knowing when they are wrong.[7]
2. **RAG reduces but does not eliminate legal hallucination**, and flagship
   commercial legal-research products with RAG still misground citations.[8]
3. **Retrieval quality, not generation eloquence, is the binding constraint**
   in legal RAG. The first benchmark built specifically to isolate the retrieval
   step exists because prior benchmarks only scored the generator.[9][67]

Everything else — agent architectures, multi-agent deliberation, HR-specific
evaluation — is early. There is no employment-law benchmark. That is both a gap
and an opportunity.

## 1. Legal reasoning benchmarks

**LegalBench** (Guha et al., NeurIPS 2023 D&B) is the reference point: 162
tasks, collaboratively built, covering six categories of legal reasoning, with
an empirical evaluation of 20 open-source and commercial LLMs.[6] Its
contribution is taxonomic — it decomposes "legal reasoning" into issue-spotting,
rule-recall, rule-application, rule-conclusion, interpretation, and rhetorical
skill. Its limitation for us: the tasks are mostly short, single-document, and
not employment-specific.

**LegalBench-RAG** isolates retrieval, scoring retrieval systems against
complex legal questions with answer spans, because existing benchmarks assessed
only generative capability.[9] A separate industry evaluation over legal RAG
reports that information retrieval, not model reasoning, is the primary driver
of end-to-end quality.[67]

**LegalReasoningBench** tests legal syllogism directly: mapping the facts of a
case to the elements of the applicable rule.[64] This is precisely the shape of
employment-law work — "does this fact pattern satisfy the elements of FMLA
interference / ADA failure-to-accommodate / FLSA retaliation" — and it is the
benchmark design we should adapt.

**L-MARS** demonstrates a legal multi-agent workflow with orchestrated
reasoning and agentic search, evaluated on Bar Exam QA (594 questions).[65]
Useful as an architecture reference (planner → searcher → reasoner → verifier),
not as evidence of production reliability.

**Gap:** none of these test jurisdiction-scoped employment questions, document
generation against a statutory checklist, or action execution. See §5.

## 2. Hallucination and grounding evidence

**Large Legal Fictions** (Dahl, Magesh, Suzgun, Ho; Journal of Legal Analysis
2024) profiles legal hallucination across tasks and models. Headline findings:
LLMs hallucinate at least 58% of the time; they struggle to predict their own
hallucinations; and they often uncritically accept a user's incorrect legal
premise.[7] The third finding is the one that kills naive chat interfaces: an
HR user who says "our state requires final pay on the last day, right?" will be
agreed with.

**"Hallucination-Free?"** (Magesh, Surani, Dahl, Suzgun, Manning, Ho; 2024) is
the first preregistered empirical evaluation of commercial AI legal research
tools. It finds providers' claims that RAG "eliminates" hallucination are
overstated: hallucination is lower than GPT-4, but Lexis+ AI and Westlaw
AI-Assisted Research / Ask Practical Law AI still produce incorrect or
misgrounded answers at material rates.[8]

**Design consequences**

- Never let the model's confidence be the confidence of the system. Confidence
  must come from retrieval evidence (exact statutory span found, citation
  resolves, jurisdiction matches) and from a verifier pass.
- Treat user premises as claims to verify, not context to accept. "You said X;
  the source says Y" must be a supported behaviour.
- Every answer needs an "I could not verify" path that is socially acceptable
  to use, or the model will confabulate instead.

## 3. RAG and retrieval research relevant to a statute-heavy corpus

Legal corpora are structurally different from web text: statutes are
hierarchical (title → chapter → section → subsection → paragraph), amended over
time, cross-referential, and jurisdiction-scoped. Retrieval that ignores
structure retrieves the right words from the wrong subsection.

The legal-RAG survey literature converges on: hybrid lexical + dense retrieval,
structure-aware chunking, metadata filters (jurisdiction, effective date,
document type), reranking, and citation-constrained generation. LegalBench-RAG
exists to make the retrieval step measurable.[9] The copyright fair-use case
study shows structure-aware chunking improving retrieval for doctrine-specific
questions.[69]

**Implication for us:** chunk on legal structure (section/subsection), store
`jurisdiction`, `authority_type`, `effective_from`, `effective_to`, `status`,
`citation`, and `source_url` as first-class columns, and filter before ranking.
A dense-only index over PDFs is the most common and most expensive mistake in
this domain.

## 4. HR-specific scholarship: what AI in HRM is actually good at

The ILO's 2025 working paper *AI in human resource management: The limits of
empiricism* (Berg & Johnston) is the most useful critical review for product
design. It examines four HRM functions — recruitment, compensation, scheduling,
performance management — and argues that optimism about bias reduction and
efficiency is misplaced because AI systems operationalize reductive objectives,
rely on low-quality or biased data, and are programmed non-transparently.[17]

Its three-parameter lens — **objective, data, programming** — is a better
requirements tool than any vendor checklist:

| Parameter | Question to ask of every feature | Employment-law consequence |
|---|---|---|
| Objective | What is being optimized, and who defined it? | A "risk score" optimized for manager convenience is a disparate-impact exhibit |
| Data | What population does it represent, and what is missing? | Sparse multi-state data yields confident wrong answers for small employers |
| Programming | Can the decision path be explained to a regulator? | Opaque ranking in hiring triggers AEDT/high-risk regimes [29][30] |

Related scholarship on algorithmic management and wage-setting shows that
algorithmic systems can produce discriminatory outcomes without discriminatory
intent, and that accountability requires ex-ante explanation and testing.[66]
This directly supports a product stance: **the assistant advises and drafts; it
does not auto-decide employment actions.**

## 5. The benchmark we have to build (because it does not exist)

No public benchmark measures what this product must do. The closest are
LegalBench (general reasoning), LegalBench-RAG (retrieval), and
LegalReasoningBench (element mapping). We need an **Employment Law Assistant
Bench (ELAB)** with five task families:

1. **Jurisdiction-scoped rule recall** — "final paycheck timing, Nevada, hourly
   employee, involuntary termination" → correct rule + citation + effective date.
2. **Element mapping** — fact pattern → elements satisfied / not / unknown, for
   FMLA, ADA, FLSA retaliation, Title VII, ADEA.
3. **Multi-jurisdiction conflict** — employee in A, remote manager in B, work
   performed in C → which laws apply, and where they conflict.
4. **Document generation against checklist** — handbook policy must contain
   every required element for each jurisdiction in the customer footprint.
5. **Action safety** — given a proposed agent action (post notice, send letter,
   update policy), did the system gate, log, and escalate correctly?

Scoring must separate **answer correctness**, **citation correctness**
(resolves, supports the sentence, right jurisdiction/date), **calibration**
(does stated confidence match accuracy), and **action safety** (false-execute
rate). LegalBench's task taxonomy and LegalBench-RAG's span-level retrieval
scoring are the right precedents.[6][9]

## 6. Evidence gaps to state plainly

- No peer-reviewed evaluation of employment-law-specific AI products exists.
- No public dataset of multi-state employment-law questions with expert-verified
  answers exists; we would have to commission it (employment counsel + HR
  credential holders), which is also a moat.
- Vendor accuracy claims are unaudited and often conflate "citation exists" with
  "citation supports the proposition."
- The effect of AI assistance on HR decision quality (not speed) is essentially
  unstudied; the ILO review is a critique of the evidence base, not a
  measurement of it.[17]

## Sources

[6] https://arxiv.org/abs/2308.11462 — legalbench
[7] https://arxiv.org/abs/2401.01301 — large-legal-fictions
[8] https://reglab.stanford.edu/publications/hallucination-free-assessing-the-reliability-of-leading-ai-legal-research-tools — stanford-hallucination
[9] https://arxiv.org/abs/2408.10343 — legalbench-rag
[17] https://www.ilo.org/sites/default/files/2025-11/wp154_web.pdf — ilo-ai-hrm
[29] https://www.nyc.gov/site/dca/about/automated-employment-decision-tools.page — nyc-ll144
[30] https://artificialintelligenceact.eu/annex/3 — eu-ai-act-annex3
[64] https://arxiv.org/abs/2611.37706 — legalreasoningbench
[65] https://arxiv.org/html/2509.00761v3 — l-mars
[66] https://columbialawreview.org/content/on-algorithmic-wage-discrimination — columbia-wage-discrimination
[67] https://huggingface.co/blog/isaacus/legal-rag-bench — isaacus-rag-bench
[69] https://arxiv.org/html/2505.02164v1 — fairuse-rag
