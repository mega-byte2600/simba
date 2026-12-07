# Loop 9 — Held-out element set: the matcher does not generalize

**Hypothesis (from loop 8):** the element matcher's bench score was fitted; on
independently worded fact patterns it would fall well below the bench.

**Pre-registration:** `bench/heldout_elements.jsonl` was written and committed
before running the matcher. 12 fact patterns, split 6 `dev` / 6 `final`. Dev may
be used to fix the matcher. **Final is run once and reported as-is.** No tuning
after the final run.

## Measure

| Split | Claims correct | Element statuses | Use |
|---|---:|---:|---|
| Dev, baseline | 4/6 | 9/22 (41%) | diagnosis |
| Dev, after general fixes | 6/6 | 22/22 (100%) | expected: dev is for tuning |
| **Final, run once** | **2/6** | **6/19 (32%)** | **the honest number** |
| Bench (fitted) | — | element F1 1.000 | not an accuracy measure |

Final misses, and what they show:

| Item | Wording | Why it missed |
|---|---|---|
| f1 | "hours were cut in half" after a minimum-wage complaint | FLSA retaliation template required "overtime"; minimum-wage complaints are the same claim |
| f2 | "looks disabled", "moved him off the client team" | regarded-as cues are phrase-bound; "looks disabled" is not in the list |
| f5 | "paid hourly ... calls her an assistant manager" | plural cue ("assistant managers"); and the schema has no way for `Salary basis` to *fail*, only be satisfied or unknown |
| f6 | "deaf employee requested a captioned phone" | "deaf" appears in the Disability element but not in the template's detection cues, so no template fired |

## Learn

1. **The matcher is a demo, not an accuracy strategy.** It speaks only when its
   cues fire, so it does not invent statuses — but on unseen wording it stays
   silent 4 times out of 6. Silence is safer than a wrong element, and still not
   a product.
2. **Cue lists cannot be completed by patching.** Every miss above is a synonym
   or a paraphrase. Fixing them one at a time is a treadmill, and any fix made
   after seeing the final split destroys the measurement.
3. **The schema was too weak.** `ElementRule` had no `fails` path in practice;
   "paid hourly" is the clearest case where a fact defeats an element and the
   engine cannot say so.
4. **The harness is the durable output.** A pre-registered, split, reproducible
   held-out set is now in the repo; the next approach (model or otherwise) can be
   measured against the same final split without moving the goalposts.

## Decide (loop 10)

- **Stop tuning cues.** Final 32% is below any threshold worth shipping.
- **Model path:** element mapping is a constrained extraction task — facts in,
  nine elements out, each `satisfied / fails / unknown` with the quoted fact that
  decided it. The verifier already rejects invented quotes; elements can be
  checked against the same evidence. This needs a model key.
- **Until then:** keep the matcher behind the existing behavior (no template, no
  element output) and label the capability beta in the README. Do not raise the
  bench floor or cite element F1 as accuracy.
- **Bench hygiene:** the B family is saturated for this approach; new B items
  should be written by someone who has not read `elements.py`.
