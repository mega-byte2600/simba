# Loop 12 — the other twelve workflows, and what "robust" means here

Status: built and measured, 2026-12-09. One commit.

## What was wrong

The catalog ranks fifteen workflows, but only three had a plan builder
(termination, leave, onboarding). The other twelve fell through
`plan.build` to an empty dated list and returned the generic checklist, so
"priority 5" and "shipped" were labels, not behavior. `route()` also matched
keywords as substrings: "warning" fired the WARN keywords, and "Canada" could
fire "ada".

## What was built

- A plan builder for every one of the fifteen workflows. Builders return legal
  gates only; the workflow's process checklist is appended by `build` — so a
  plan now has both.
- Three honest step outcomes, separated:
  - `ready` — decided, dated, citation resolved in the corpus (or undated but
    still grounded, e.g. the $684 salary-basis test).
  - `conditional` — depends on a fact or a scope the corpus does not cover
    (state law, plan terms); the note says which.
  - `blocked` — a required **fact** or a required **authority** is missing; the
    note names it. A computed-but-uncited date (I-9 three business days,
    immigration re-verification lead time) is allowed only inside a blocked
    step whose note says it is not cited.
- `required_facts` and `gaps` on each workflow: what a plan cannot start
  without, and exactly which authority would close each remaining gap.
- Word-boundary routing, longest phrase wins. "warning letter" routes to
  corrective action; "WARN notice" routes to termination; "Canada" does not
  route to the ADA.
- `bench/workflow_eval.py` + 56 pre-registered cases across all fifteen
  workflows, and `tests/test_workflow_matrix.py` (21 tests) stating the
  invariants directly.

## Measurement

Pre-registered before the build: 15/15 workflows build; every `ready` step
cites; every uncited due date is labelled; every required fact is named when
missing; all cases pass; no unknown authority id.

| Instrument | Before | After |
|---|---|---|
| Workflows with a plan builder | 3/15 | **15/15** |
| Workflow gate cases | none | **56/56** |
| Invariant checks (W1–W4, W6) | none | **110/110** |
| Unit tests | 111 | **132** |
| Routing boundary tests | 0 | 3 (`warning`/`warn`, `ada`/`canada`, `fire`/`fireplace`) |
| Fabricated dates (ready/dated without citation) | untested | **0** |

Empty-matter status by workflow: 9 blocked (a required source is not in the
corpus), 3 partial, 3 checklist. That is the honest shape of the coverage, not
a defect to paper over.

## What this does *not* prove

- The case list is fitted: it was written with the corpus and the builders in
  hand. It is a regression gate, not accuracy evidence. A separately written
  probe is still required before any generalization claim.
- The corpus is still twenty authorities. State final-pay outside CA/NY, COBRA
  notice timing, I-9, FCRA, EEO-1 and OSHA are named gaps, not answered steps.
- No legal review. All 64 bench items remain `draft_unreviewed`; the gate proves
  the workflows refuse and cite consistently, not that the law is right.

## Next build, chosen from the failures

1. Ingest 29 U.S.C. § 1166 and 8 C.F.R. § 274a.2 — they unblock the two most
   common blocked steps (COBRA notice, I-9) and both are single sections.
2. Ingest the final-pay statute for the next three largest states (TX, FL, IL)
   and extend `_termination` from CA/NY to five states.
3. Add a workflow dimension to the engine answer contract so `/v1/answers`
   returns the routed workflow and its plan status, closing the gap between the
   CLI plan surface and the answer surface.
