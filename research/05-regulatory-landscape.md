# 05 — Regulatory Landscape (the product's own compliance surface)

This is not the law the assistant advises on. It is the law the assistant must
obey while operating — plus the volatility that makes a legal-update engine a
core product, not a content marketing feature.

## 1. The substantive US employment-law surface

Wharton's MBA employment-law course description is a reliable scope statement
for what a generalist needs: anti-discrimination, harassment, and retaliation;
affirmative action and diversity initiatives; pay equity; leave and
accommodation; wage and hour; and the multi-jurisdiction consistency problem
created by overlapping federal, state, and local law.[11] Cornell's certificate
adds benefits, compensation, safety, employee relations, and the international
comparison.[33]

Minimum viable doctrinal coverage for v1:

| Domain | Core federal law | Typical state/local overlay |
|---|---|---|
| Discrimination / harassment / retaliation | Title VII, ADA, ADEA, GINA, §1981 | state civil rights acts, local human rights commissions |
| Wage & hour | FLSA, PUMP Act | state wage payment timing, meal/rest, pay transparency, final pay |
| Leave & accommodation | FMLA, ADA, PWFA, USERRA | paid family/medical leave, sick leave, pregnancy accommodation |
| Safety | OSH Act | state OSHA plans, industry-specific rules |
| Labor relations | NLRA (excluded from Wharton's course)[11] | state public-sector regimes |
| Separation | WARN, COBRA, ERISA | final pay, severance, noncompete bans, release requirements |
| Hiring / screening | FCRA, EPPA, I-9 | ban-the-box, salary-history bans, AEDT/bias-audit laws |

## 2. Guidance volatility is a first-class requirement

Federal agency guidance is not stable across administrations, and it changes
faster than statutes. In January 2025 the EEOC removed several AI-related
guidance documents from its website; practitioners emphasized that removing
guidance does not repeal Title VII or the ADA.[70] The practical consequence for
a product: an answer that cites withdrawn guidance as if it were current is
worse than no answer.

**Requirement:** every authority record carries `status ∈ {in_force, withdrawn,
superseded, proposed, vacated, stayed}`, `status_as_of`, and a `supersedes`
link. The answer contract must be able to say: "The 2023 EEOC guidance on
adverse-impact analysis was withdrawn in 2025; the underlying Title VII
disparate-impact theory remains available under *Griggs* and later cases."

Colorado is the second case study. SB 24-205 (the "Colorado AI Act") would have
imposed reasonable-care, risk-program, and impact-assessment duties on
high-risk AI, with duties due to begin February 1, 2026. A special session
delayed commencement to June 30, 2026; then SB 26-189, signed May 14, 2026,
repealed and replaced it with a narrower automated-decision-making technology
law effective January 1, 2027, with notice, adverse-outcome explanation, data
correction, human review, and three-year recordkeeping duties, enforced only by
the attorney general.[19][72]

Two lessons: (a) an "AI compliance" answer with a stale effective date is a
liability; (b) a jurisdiction-effective-date data model is not optional.

## 3. AI-in-employment regimes that constrain the product

**NYC Local Law 144** prohibits employers and employment agencies from using an
automated employment decision tool unless it has had a bias audit within the
prior year, the audit summary is public, and required notices are given to
employees/candidates; enforcement began July 5, 2023.[29] If our assistant ever
ranks, scores, or screens candidates, it becomes an AEDT and inherits audit and
notice duties. This is a reason to keep v1 strictly advisory and drafting-only
for hiring decisions.

**California FEHA automated-decision-system regulations** were approved in 2025 with an
effective date of October 1, 2025, making specific how FEHA applies to automated-decision
systems used in hiring and employment.[59] California is the strictest US
regime and the design partner for "explain the decision path."

**Illinois AIVI Act** requires disclosure before an employer uses AI to analyze a
recorded video interview, with related explanation, consent-to-sharing, and
deletion duties (820 ILCS 42).[60] Narrow, but it establishes the disclosure
pattern other states copy.

**EU AI Act, Annex III(4)** classifies as high-risk AI systems used for
recruitment or selection (including targeted job ads, application filtering,
candidate evaluation) and systems that make decisions affecting terms of work,
promotion, termination, task allocation, or performance monitoring.[30] The
European Commission's implementation timeline now lists 2 December 2027 as the
date Annex III high-risk rules apply.[63] If we support EU employers, the
product needs risk management, technical documentation, logging, human
oversight, accuracy/robustness, and post-market monitoring by design — the
Annex III obligations are essentially a specification for the audit trail
described in `04`.

**NIST AI RMF** is the voluntary US framework to map against for enterprise
procurement; it is the vocabulary security reviewers expect.[31]

## 4. Professional-responsibility constraints

**Unauthorized practice of law.** The product must not hold itself out as
providing legal advice, must not create an attorney-client relationship, and
must route judgment calls to a licensed attorney. The safe pattern is
"information + options + escalation," never "you must terminate this employee."

**ABA Formal Opinion 512** (July 2024) confirms that lawyers using generative
AI must satisfy competence, confidentiality, communication, and reasonable-fee
duties, including verifying outputs and protecting client information.[58] For
us this matters because law-firm partners are a channel: the product should make
a lawyer's verification cheaper (evidence, citations, diffs), not replace it.
It also sets the bar for confidentiality: no training on customer data, no
cross-tenant leakage, retention controls.

**Privilege.** Investigations and counsel-directed work may be privileged. The
system needs a "counsel-directed" mode with restricted access, separate
retention, and no model training — and it must be off by default.

## 5. Data protection

Employee data is special-category-adjacent: health (leave, accommodation),
immigration status, union membership, background-check data, compensation.
Baseline obligations: lawful basis, minimization, purpose limitation, retention
schedules, subject-access/deletion, processor terms, breach notification,
cross-border transfer rules. Design implications:

- Field-level encryption for health/immigration/background data.
- PII redaction before any third-party model call that is not zero-retention.
- Per-tenant data residency option (US/EU) before enterprise sales.
- Deletion must propagate to vector indexes, caches, traces, and backups —
  the most commonly broken promise in RAG systems.

## 6. Compliance requirements for the product itself

| ID | Requirement | Driven by |
|---|---|---|
| REG-1 | Authority status + effective dates on every rule; answers must state which version applies | [70][19] |
| REG-2 | No candidate scoring/ranking in v1; advisory and drafting only | [29][30] |
| REG-3 | Disclosure when AI is used in an employment decision workflow | [59][60] |
| REG-4 | Human review and adverse-outcome explanation for any automated decision | [19][59] |
| REG-5 | Immutable audit log: who asked, what evidence, what was recommended, who approved, what executed | [30][31] |
| REG-6 | No training on customer data; zero-retention model endpoints only | [58] |
| REG-7 | UPL-safe voice: information and options, escalation to counsel, no attorney-client implication | [58] |
| REG-8 | Retention/deletion propagating to indexes, caches, traces | privacy baseline |
| REG-9 | Jurisdiction-aware policy engine (block features where unlawful) | [30][59] |

## 7. The strategic read

Regulation is moving in our favour if we build the boring parts: provenance,
versioning, audit, human oversight. It is moving against any product that
guesses. The incumbents' "attorneys wrote it" claim[20] is a compliance
posture, not a measurement — and the regimes above are increasingly asking for
measurement.

## Sources

[11] https://lgst.wharton.upenn.edu/programs/mba/course-descriptions — wharton-lgst-mba
[19] https://venpo.com/glossary/colorado-ai-act — colorado-ai-act
[20] https://www.sixfifty.com/products/ai-powered-legal-updates — sixfifty-legal-updates
[29] https://www.nyc.gov/site/dca/about/automated-employment-decision-tools.page — nyc-ll144
[30] https://artificialintelligenceact.eu/annex/3 — eu-ai-act-annex3
[31] https://www.nist.gov/itl/ai-risk-management-framework — nist-ai-rmf
[33] https://ecornell.cornell.edu/certificates/human-resources/employment-law — cornell-employment-cert
[58] https://www.lawnext.com/wp-content/uploads/2024/07/aba-formal-opinion-512.pdf — aba-512
[59] https://calcivilrights.ca.gov/2025/06/30/civil-rights-council-secures-approval-for-regulations-to-protect-against-employment-discrimination-related-to-artificial-intelligence — ca-feha-ads
[60] https://www.ilga.gov/Legislation/ILCS/Articles?ActID=4015&ChapterID=68 — il-aivi
[63] https://ai-act-service-desk.ec.europa.eu/en/ai-act/timeline/timeline-implementation-eu-ai-act — eu-timeline
[70] https://www.cooley.com/news/insight/2025/2025-02-21-gone-but-not-forgotten-federal-laws-still-apply-despite-guidance-disappearance-act — cooley-eeoc
[72] https://leg.colorado.gov/bills/sb26-189 — co-sb26-189
