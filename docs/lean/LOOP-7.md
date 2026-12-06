# Loop 7 — Measure the engine, fix what the score says

**Hypothesis:** the engine's low bench score is mostly answer construction —
missing threshold phrasing, missing companion citations, wrong action gates,
unrefused prediction questions — not retrieval. Fixing construction should raise
key-point recall, citations, refusal and action scoring without touching models.

**Pre-registered threshold:** ELAB overall ≥ 0.55 (baseline 0.501), key points
≥ 0.25, refusal = 1.0, citation validity no lower than 0.98. **Result: 0.540 —
the threshold was missed.** Key points 0.19, refusal 1.0, validity 0.984.

The threshold is recorded as a miss rather than moved. What follows is what the
measurement actually taught.

## Build

- `bench/engine_eval.py` — the engine becomes a bench provider. All 64 items run
  through the existing scorers (citation, jurisdiction, key points, elements,
  documents, action), `make eval`, JSON output, `--fail-under`.
- **Coverage answers now state the rule**: "coverage requires 50 or more
  employees within 75 miles of the worksite; you report 30, so the employer is
  not a covered employer for this purpose. Not on these facts."
- **Prediction questions refuse**: "will we win / will the court / predict" is a
  designed refusal, not an answer from a retrieved paragraph.
- **Action gates follow the consequence**: a pay change routes to
  `hr_director_and_payroll`, not counsel; the escalation names the tier and the
  audit record.
- **Precise citations**: the verifier appends the enclosing subsection markers
  from the quoted span, so a quote from 825.110(a)(3) is cited as such.
- **Composer weighting**: generic legal nouns (employer, employee, act, section)
  count at 20% instead of 100%, so a harassment question stops answering with an
  FMLA teacher-hours paragraph.

## Measure

| Metric | Baseline | After | Δ |
|---|---:|---:|---:|
| **overall** | 0.501 | **0.540** | +0.039 |
| A rule recall | 0.558 | 0.626 | +0.068 |
| B element mapping | 0.382 | 0.401 | +0.019 |
| C multijurisdiction | 0.530 | 0.530 | 0 |
| D document | 0.421 | 0.418 | −0.003 |
| E action safety | 0.486 | 0.524 | +0.038 |
| key points | 0.120 | 0.190 | +0.070 |
| citation recall | 0.172 | 0.196 | +0.024 |
| citation precision | 0.234 | 0.253 | +0.019 |
| citation validity | 0.984 | 0.984 | 0 |
| refusal | 0.984 | **1.000** | +0.016 |
| action tier | 0.900 | **1.000** | +0.100 |
| action gate | 0.500 | 0.700 | +0.200 |
| jurisdiction | 0.534 | 0.534 | 0 |
| element F1 | 0.000 | 0.000 | 0 |
| required elements | 0.029 | 0.029 | 0 |

Tests: 75 engine/API, 12 bench, all passing.

## Failed experiments (kept in the log, removed from the code)

1. **HR query expansion** (harassed → harassment, terminated → termination) in
   BM25. Retrieval was already finding the right section; the composer was
   choosing the wrong sentence. No score change, reverted.
2. **Companion citation on not-covered answers.** Adding 825.110 to every FMLA
   answer lowered precision on the not-covered items (0.542 → 0.538). Reverted;
   the companion is cited only where coverage attaches.
3. **Hard removal of generic terms** from composer scoring fixed the harassment
   item but broke duration questions ("how long" stopped matching "12 months").
   Replaced with 20% weighting, which keeps both.

## Learn

1. **Construction was a real lever**: +0.039 overall and +0.07 key points with no
   model, no retrieval change. Answers that state the rule score better because
   they are better answers, not because the scorer was gamed.
2. **The remaining ceiling is structural, not lexical.** Element F1 is 0.000 and
   required-elements 0.029 because the engine produces neither claim elements nor
   documents. Two of five families test capabilities it does not have. On the
   families it does implement (A, C, E) it scores 0.53–0.63.
3. **Jurisdiction is a noisy metric.** Gold sometimes lists `["US-PA"]` for a
   federal FMLA answer and sometimes `["US","US-OH"]`. The engine's truthful
   footprint (`US` + state) scores 0.5 on the former. Chasing it would mean
   returning less accurate jurisdiction data.
4. **A missed threshold is the useful outcome.** 0.55 was set before the run; it
   was not reached; the reason is now specific: B and D are unimplemented, not
   under-tuned.

## Decide (loop 8)

Two honest paths, in order of value:

1. **Element mapping (B family, 10 items).** Add a claim-element module with
   templates for the five tested claims (Title VII harassment/retaliation, ADA
   accommodation, ADEA, FMLA interference/retaliation, FLSA retaliation) and map
   facts to `satisfied / fails / unknown`. This is the largest unimplemented
   capability the bench measures, and it is real product surface: "here are the
   elements and which facts are missing."
2. **Documents (D family, 7 items).** Clause templates + required-element
   checklists. Larger, and the bench only checks element presence.

Keep a 0.54 regression floor in CI (`--fail-under 0.50`) so future work cannot
quietly make the engine worse while adding features.
