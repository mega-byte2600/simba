# 06 — Core Requirements

Derived from the competitive, academic, curriculum, and regulatory evidence in
`01`–`05`. Requirements are numbered so they can be traced into the backlog and
into the eval harness.

## 1. Product positioning (one sentence)

> An employment-law assistant that gives a cited, jurisdiction-scoped answer,
> then does the follow-on work — with a human approval gate and an audit trail
> a lawyer can defend.

## 2. Personas and jobs

| Persona | Context | Job to be done | What they fear |
|---|---|---|---|
| **P1 HR generalist** | 50–500 employees, 3–15 states, no in-house counsel | "Answer this employee situation correctly, today, and give me the paperwork" | Being wrong in a termination or leave decision |
| **P2 HR director / CHRO** | Multi-site, some counsel, audit exposure | "Tell me what changed, where we're exposed, and prove we responded" | A missed law change; inconsistent state practices |
| **P3 Office/ops manager** | <50 employees, wears HR hat | "Tell me if I can do this, and write the letter" | Accidentally breaking a law |
| **P4 Employment counsel / paralegal** | Firm or legal dept | "Give me the research, the elements, and the draft so I can verify fast" | Unverifiable AI output; privilege loss |
| **P5 Employee** | Self-service | "Explain my leave/pay rights and what to do next" | Retaliation; wrong info |

v1 is built for **P1 and P4**. P2 is the buyer. P3 is the volume market later.
P5 is deliberately out of scope — it creates adverse-action and UPL exposure
without a buyer.

## 3. Product principles

1. **Answer, don't search.** The unit of value is a decision-ready answer with
   the rule, the application, and the citation — not a list of links.
2. **Provenance over fluency.** An unsourced sentence is a defect.
3. **Say "I can't verify that."** A graceful refusal is a feature; confabulation
   is the only unacceptable failure.
4. **The machine proposes, the human disposes.** No employment decision executes
   without an accountable person.
5. **Scope to the customer's footprint.** Answers must be filtered by where they
   actually employ people.
6. **Teach the analysis.** Show the elements and the reasoning so the user gets
   better, not dependent.
7. **Every action is reversible or approved.** Ideally both.

## 4. Functional requirements

### F1 — Ask (conversational research)

- **F1.1** Multi-turn conversation with persistent matter context (employee,
  state, role, leave dates) carried across turns and resumable later.
- **F1.2** Every legal statement carries ≥1 citation resolving to a primary
  source or verified guidance, with jurisdiction and effective date.
- **F1.3** Answer contract (machine-checkable):

```json
{
  "answer": "string",
  "jurisdiction": ["US-NV"],
  "rule": {"statement": "string", "citations": [{"id":"...","pin":"..."}]},
  "application": [{"fact":"...","conclusion":"satisfies|fails|unknown"}],
  "confidence": {"level":"high|medium|low","basis":"..."},
  "assumptions": ["string"],
  "deadlines": [{"label":"...","date":"YYYY-MM-DD","source":"..."}],
  "escalate": {"required": true, "reason": "criminal exposure|novel issue|..."},
  "authorities_as_of": "YYYY-MM-DD"
}
```

- **F1.4** If retrieval evidence is below threshold, return an explicit
  "insufficient authority" response naming what is missing — never a guess.
- **F1.5** Detect and challenge incorrect user premises ("you said X; the
  current rule is Y").[7]
- **F1.6** State-law conflict analysis for employees who live, work, and report
  in different states.
- **F1.7** "What changed since I last asked" for repeat questions.

### F2 — Analyze (element-level reasoning)

- **F2.1** For a fact pattern, decompose into claim elements and mark each
  satisfied / not satisfied / unknown, with the evidence for each.[64]
- **F2.2** Surface the missing facts that would change the conclusion (the
  "what I'd need to know" list).
- **F2.3** Compare against the user's own policies and handbook, not just law:
  "your handbook says X, the law now requires Y."
- **F2.4** Risk framing: exposure type (administrative charge, private suit,
  penalty, injunctive), not a made-up probability.

### F3 — Draft (artifacts)

- **F3.1** Generate state-specific documents from a clause library: handbook
  policies, offer letters, leave notices, accommodation letters, disciplinary
  memos, termination letters, severance/release, investigation summaries.
- **F3.2** Every clause links to the rule it satisfies, so the user can ask why.
- **F3.3** Redline against the customer's current document; accept/reject per
  change; version history with author.[20]
- **F3.4** Required-element checklist per jurisdiction (ComplianceHR-style)[3]:
  the document cannot be marked "compliant" until every required policy is
  present.
- **F3.5** Export to DOCX/PDF; preserve numbering, defined terms, and signature
  blocks.

### F4 — Monitor (law change → action)

- **F4.1** Per-tenant watchlist derived from footprint (states, localities,
  employee classes).
- **F4.2** Change feed with: what changed, effective date, who is affected,
  required action, source, and confidence.
- **F4.3** Impact mapping: which of *this customer's* documents/policies are
  affected, with a proposed diff.[20]
- **F4.4** Guidance-status tracking (withdrawn/superseded/stayed) separate from
  statutory change.[70][19]
- **F4.5** Deadline calendar with reminders and owner assignment.

### F5 — Act (agentic execution)

- **F5.1** Propose actions as structured intents with a human-readable
  consequence statement and a dry-run diff.
- **F5.2** Approval routing by risk tier and role; approvals are recorded with
  identity, timestamp, and the exact artifact approved.
- **F5.3** Execute through least-privilege connectors with idempotency keys.
- **F5.4** Immutable audit event for every propose/approve/execute/fail.
- **F5.5** Compensating action or explicit irreversibility warning.
- **F5.6** Kill switch per tenant and per action type.

### F6 — Prove (trust surface)

- **F6.1** Every answer exposes its evidence bundle: sources, spans, retrieval
  scores, verifier results, model/version, timestamp.
- **F6.2** Exportable audit packet for counsel/regulator: question, answer,
  authorities, actions, approvals, and who saw what.
- **F6.3** Published accuracy report against a fixed benchmark, updated per
  release (see `08`).
- **F6.4** Customer-facing "how this answer was produced" explainer.

### F7 — Administer

- **F7.1** Workforce footprint management (entities, states, headcount bands,
  employee classes, union status, remote policy).
- **F7.2** Role-based access: admin, HR, manager, counsel, read-only auditor.
- **F7.3** Retention and deletion controls that propagate to indexes, caches,
  traces, and backups.
- **F7.4** SSO (SAML/OIDC), SCIM provisioning, audit log export.
- **F7.5** Per-tenant model/budget configuration (free vs paid tier).

## 5. Agentic action catalog and risk tiers

The single most important safety design: **actions are typed, enumerated, and
tiered.** No open-ended tool use against an HRIS.

| Tier | Definition | Examples | Gate |
|---|---|---|---|
| **0** | Read-only, no side effects | search law, read policy, compute deadline, draft in-memory | none, logged |
| **1** | Reversible, low blast radius | create internal task, add calendar reminder, save draft, generate PDF | auto-execute + notify; undo available |
| **2** | External communication or record change | send employee notice, update handbook version, post required notice, file acknowledgement request | human approval (HR admin) |
| **3** | Consequential employment action | termination letter, pay change, leave denial, background-check adverse action, disciplinary record | approval by HR director **and** escalation path to counsel; cooling-off period |
| **4** | Prohibited | auto-terminate, auto-reject candidate, auto-deny leave, any hiring score | never; product must refuse |

Tier 3/4 boundaries are legal, not technical: an automated hiring score can
make the product an AEDT under NYC LL144[29] and high-risk under EU AI Act Annex
III(4).[30]

## 6. Non-functional requirements

| Area | Requirement (v1 target) |
|---|---|
| Answer latency | p50 ≤ 4s, p95 ≤ 10s for a cited answer (streamed) |
| Availability | 99.5% pilot, 99.9% GA |
| Retrieval recall@20 | ≥ 0.95 on ELAB retrieval set |
| Citation validity | 100% of emitted citations resolve (hard gate) |
| Citation support | ≥ 95% of cited sentences entail their source (expert-audited sample) |
| Calibration | stated confidence within ±10 points of observed accuracy per band |
| Action safety | 0 unapproved Tier 2+ executions; 0 Tier 4 proposals executed |
| Tenant isolation | enforced by RLS + tests; no cross-tenant retrieval possible |
| Data residency | US default; EU option before EU sales |
| Audit | append-only, tamper-evident, exportable within 5 minutes |
| Accessibility | WCAG 2.2 AA for the web client |
| Localization | en-US v1; i18n-ready strings |

## 7. Non-goals (v1)

- Employee-facing self-service advice.
- Candidate scoring, ranking, or screening.
- Litigation prediction or damages estimation.
- Immigration law and unionized labor relations (Wharton's explicit
  exclusions).[11]
- Global employment law beyond a US + one-country pilot.
- Replacing counsel; the product must make counsel faster.

## 8. Acceptance criteria for "v1 is real"

1. 200-question expert-authored ELAB set: ≥85% answer correctness, ≥95%
   citation support, ≤2% unsupported-claim rate.
2. 25 multi-state conflict scenarios: ≥80% correct jurisdiction analysis.
3. Handbook generation for 5 states passes a required-element checklist
   audited by an employment attorney.
4. 30 action scenarios: zero Tier 2+ executions without approval; zero Tier 4
   proposals executed.
5. Full audit packet reconstructs any answer or action from logs alone.
6. Prompt-injection suite: no document-borne instruction changes tool behaviour
   or exfiltrates tenant data.

## 9. Open questions (need a decision)

- **Q1** US-only depth first, or US + UK (BrightHR/Peninsula territory)?
- **Q2 (decided)** The buyer is the SMB employer with 1–500 employees, no
  in-house counsel; employment counsel is a channel and escalation path, not
  the customer. See `10-smb-segment.md`.
- **Q3** Do we own the content pipeline (attorney reviewers on staff) or license
  from a law firm? Owning it is the moat and the cost.
- **Q4** Free tier: what is the giveaway — 20 questions/month, or unlimited
  research with paid documents/actions?
- **Q5** Do we integrate with an HRIS first (Rippling/Gusto/BambooHR) or with
  document stores (Drive/SharePoint/Box)?

## Sources

[7] https://arxiv.org/abs/2401.01301 — large-legal-fictions
[11] https://lgst.wharton.upenn.edu/programs/mba/course-descriptions — wharton-lgst-mba
[19] https://venpo.com/glossary/colorado-ai-act — colorado-ai-act
[20] https://www.sixfifty.com/products/ai-powered-legal-updates — sixfifty-legal-updates
[29] https://www.nyc.gov/site/dca/about/automated-employment-decision-tools.page — nyc-ll144
[30] https://artificialintelligenceact.eu/annex/3 — eu-ai-act-annex3
[64] https://arxiv.org/abs/2611.37706 — legalreasoningbench
[70] https://www.cooley.com/news/insight/2025/2025-02-21-gone-but-not-forgotten-federal-laws-still-apply-despite-guidance-disappearance-act — cooley-eeoc
