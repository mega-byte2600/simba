# BML Plan — Build / Measure / Learn (loop 1)

Lean Startup in one line: **the unit of progress is a validated learning, not a
feature.** This plan defines what we are building, what we measure, and the
threshold at which we change course.

## 1. The loop

```
   HYPOTHESIS  →  BUILD (smallest test)  →  MEASURE (one metric)  →  LEARN
        ↑                                                              │
        └──────────────  persevere / pivot / kill  ←───────────────────┘
```

Cadence: **weekly**. Monday build, Wednesday measure, Friday decide. One
primary metric per loop; secondary metrics are diagnostic only.

Rules:

- No experiment runs longer than two weeks without a decision.
- Every experiment has a pre-registered threshold. Moving the threshold after
  seeing the data is how founders lie to themselves.
- A failed experiment that produces a clear "no" is a success.
- Ship the smallest artifact that can produce the signal. A landing page beats a
  prototype; a concierge answer beats a pipeline.

## 2. Hypothesis register

| ID | Hypothesis | Test | Threshold (pre-registered) | If false |
|---|---|---|---|---|
| H1 | SMB HR generalists spend ≥2 hrs/week on employment-law questions and are not confident in their answers | 10 interviews | ≥7 report ≥2 hrs/week; ≥5 rate confidence ≤3/5 | Problem is not acute; stop |
| H2 | A cited answer gets them to a decision faster than their status quo | Concierge MVP, 20 real questions | median time-to-decision <15 min; confidence +1.5 on 5-point scale | Value is marginal; pivot to documents |
| H3 | Citations + explicit uncertainty are what make them willing to act | A/B: same answer with/without evidence panel | ≥60% would act with evidence vs <30% without | Trust is brand-driven, not provenance-driven; rethink wedge |
| H4 | They will pay for finished work (letter, handbook update), not chat | 10 design partners, 2 weeks | ≥5 request ≥1 action | Stay a research/document tool; drop agentic roadmap |
| H5 | $99–$299/month company subscription is acceptable | Price ladder + LOI ask | ≥3 of 10 sign an LOI at ≥$199 | Repackage: per-document pricing |
| H6 | HR consultants/PEOs will distribute rather than compete | 5 consultant interviews | ≥3 willing to refer or white-label | Direct-only GTM; higher CAC |
| H7 | A published accuracy report increases trust | Show dev-set report to 10 buyers | ≥6 say it increases trust "a lot" | Benchmark stays an internal tool |

## 3. Experiment cards

### EXP-1 — Concierge MVP (week 1–2) · tests H1, H2

**Build:** a form (state, headcount, question) and a human-in-the-loop pipeline:
retrieve authority → draft answer with citations → attorney spot-check 100% for
the first 10, then 20% → deliver a one-page PDF.

**Measure:** time-to-first-answer, time-to-decision (self-reported), confidence
before/after, follow-up questions, whether they acted.

**Learn:** which 5 questions recur; where the answer failed to be actionable;
whether they asked "can you just write it for me" (early H4 signal).

**Cost:** ~2 days engineering, 6 hours attorney review, $0 infra.

### EXP-2 — Evidence A/B (week 3) · tests H3

**Build:** two versions of the same five answers: (A) answer only, (B) answer +
evidence panel (citation, quoted span, effective date, confidence, "what would
change this").

**Measure:** stated willingness to act; time to read; trust rating; which panel
element they open first.

**Learn:** whether provenance is the trust mechanism or just reassurance.

### EXP-3 — Action demand (week 4–5) · tests H4

**Build:** a "do it for me" button on three tasks: termination letter, handbook
update, notice posting. Wizard + human execution. No integrations.

**Measure:** click-through, completion, willingness to pay separately, and the
moment they hesitate (approval is the product).

**Learn:** which actions are safe enough to automate and which need a human.

### EXP-4 — Price ladder (week 5) · tests H5

**Build:** three packaging pages ($99 research, $199 research + docs, $499
multi-state + actions), with a real "request access" that asks for an LOI.

**Measure:** conversion by tier, objection reasons, willingness to pay monthly
vs annual.

**Learn:** the price anchor and the feature that justifies the step-up.

### EXP-5 — Benchmark credibility (week 6) · tests H7

**Build:** publish the dev-set report (150 items after review): methodology,
per-family results, known failures. No marketing claims beyond the data.

**Measure:** inbound requests, trust rating from 10 buyers, citations by
consultants.

**Learn:** whether measured accuracy is a wedge or table stakes.

## 4. Metrics that matter (in order)

1. **Activation:** first question asked within 24 hours of signup.
2. **Time to verified answer (TTVA):** median minutes from question to cited answer.
3. **Action rate:** share of answers followed by a document or action request.
4. **Trust delta:** confidence before vs after, 5-point scale.
5. **Week-4 return rate:** did they come back without a nudge.
6. **Escalation quality:** of cases escalated to counsel, share where counsel agreed.
7. **Unit cost per answer:** model + infra + review time.

Vanity metrics to ignore: messages sent, documents generated, seat count,
"engagement".

## 5. Decision rules

| Signal after 6 weeks | Decision |
|---|---|
| H1, H2, H3 true; H4 false | Persevere as a cited research + document tool; drop actions |
| H1, H2 true; H3 false | Pivot trust mechanism: brand/attorney-review, not citations |
| H2 false, H4 true | Pivot to "done-for-you compliance ops" |
| H5 false at $199 | Repackage per-document; test $49/answer |
| H6 false | Direct-only; budget CAC accordingly |
| H1 false | Kill or narrow to a different segment (e.g. 100–500 with an HR hire) |

Kill criteria (any two): fewer than 3 of 10 interviewees report the pain;
concierge answers take >60 min each; no one asks for a second answer; no one
will pay $99.

## 6. Build sequence inside the loop

Loop 1: benchmark harness + seed set + SMB scope. **Done.**
Loop 2: authority verification + model bake-off. **Half done.** Citation
verification is complete (45/45 checkable citations resolve; 3/3 quotes
verbatim; 28 state-code cites await a resolver). The model bake-off is blocked:
no API credentials are available to the harness, and project code is not
permitted to read the Hermes credential store. Provide `OPENAI_API_KEY` +
`OPENAI_BASE_URL` (or a LiteLLM proxy) and it runs in minutes.
Loop 3: 150 reviewed items + citation resolution; publish dev-set report.
Loop 4: concierge MVP with 5 SMBs; H1/H2 data.
Loop 5: documents; H4/H5 data.

## 7. What "lean" does not mean here

It does not mean shipping a legally unreliable answer to learn faster. The
domain's failure mode is asymmetric: one bad termination letter can cost a
customer more than a year of subscription revenue. Speed applies to scope and
experiments, not to verification. The benchmark exists to keep the loop honest
while it moves fast.
