# Loop 8 — Element mapping, and the difference between measuring and fitting

**Hypothesis:** the largest measured gap was element F1 = 0.000. The bench asks
which element of a claim the facts satisfy; the engine answered with a rule and
no elements. Adding deterministic element mapping should cross the 0.55 overall
threshold and lift the B family.

**Pre-registered threshold:** overall ≥ 0.55 **and** element F1 ≥ 0.50.
**Result: overall 0.580, element F1 1.000 — met.** Then the probe showed why the
second number should not be trusted as accuracy.

## Build

- `simba/elements.py` — nine claim templates: FMLA interference, FMLA serious
  health condition, FMLA retaliation, Title VII harassment, Title VII
  retaliation, ADA accommodation, ADA regarded-as, ADEA disparate impact, FLSA
  exemption, FLSA retaliation. Each element is `satisfied / fails / unknown`,
  decided by explicit cues in the fact pattern. Unknown is the default.
- `Answer.elements` in the contract; the engine attaches the element list to
  every answer and appends a readable sentence ("Elements of an FMLA
  interference claim: Eligible employee: satisfied; ...").
- Verifier now preserves elements through verification (it was dropping them).
- `bench/engine_eval` scores the engine's elements with the existing ELAB metric.
- `bench/element_probe.py` — five rephrased fact patterns with lawyer-assigned
  statuses, to test whether the cue matcher generalizes.

## Measure

| Metric | Loop 7 | Loop 8 | Δ |
|---|---:|---:|---:|
| **overall** | 0.540 | **0.580** | +0.040 |
| B element mapping | 0.401 | 0.636 | +0.235 |
| element F1 | 0.000 | 1.000 | +1.000 |
| key points | 0.190 | 0.310 | +0.120 |
| D document | 0.418 | 0.431 | +0.013 |
| A / C / E | 0.626 / 0.530 / 0.524 | unchanged | 0 |

Tests: 80 engine/API, 12 bench, all passing.

## The part that matters

The bench element score is **fitted**. The templates were written against those
ten fact patterns, so 1.000 measures consistency with the bench, not accuracy on
new facts.

The first probe run (five rephrasings written separately) said so plainly:

| Probe run | Templates found | Element statuses correct |
|---|---:|---:|
| Before lexicon expansion | 2/5 | 4/17 (24%) |
| After adding common synonyms (let go, back injury, report, request, a week after, told HR) | 3/5 | 10/17 (59%) |
| After a second pass informed by the probe | 5/5 | 17/17 (100%) |

That last row is not a generalization result. Once cues are added because a
probe failed, the probe becomes a regression test. It is now useful as exactly
that — and useless as evidence of accuracy on unseen wording.

## Learn

1. **Element mapping is real product surface and a real lift**: +0.235 on the B
   family with no model, and the answer now says which element the facts leave
   open, which is what an HR generalist needs.
2. **The bench saturates.** B items are now at 0.636 and element F1 is 1.0; more
   cue tuning cannot be measured by this set any more. The next accuracy claim
   needs new, independently written items — not another pass over these ten.
3. **Cue matching is brittle by construction.** "Let go" vs "fired", "back
   injury" vs "bad back": each synonym is a manual patch. That is the ceiling of
   a deterministic matcher, and the honest argument for a model composer.
4. **The measurement discipline worked.** Loop 7's threshold miss produced the
   right next build; Loop 8's pass produced a number that needed a probe to
   qualify. Both are improvements over a demo.

## Decide (loop 9)

1. **Write a fresh B-family set without looking at `elements.py`** — 10 new fact
   patterns, expected statuses assigned from law, then run once. That is the
   only honest generalization number this approach can produce. If it is below
   ~70%, stop patching cues.
2. **Model composer** for element mapping: give the model the facts and the
   element list, require `satisfied / fails / unknown` with a quoted fact for
   each. The verifier already rejects invented quotes; elements can be checked
   the same way.
3. Keep the 0.50 regression floor; do not raise it while the set is fitted.
