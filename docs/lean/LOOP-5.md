# Loop 5 — Duties, and a measurement you can run

**Hypothesis:** a verified threshold is not an answer. If the corpus carries the
operative duty as well as the definition, the same extractive composer will
quote the duty for a covered employer — and the coverage results can be scored,
not inspected by hand.

**Pre-registered threshold:** (a) 9/9 pre-registered coverage cases match gold;
(b) `python3 -m bench.coverage_eval` exits 0 in CI. Both, or the loop fails.

## Build

- **Four more U.S. Code sections:** 29 U.S.C. § 2102 (WARN notice), § 2612 (FMLA
  entitlement), 42 U.S.C. § 12112 (ADA duties), 29 U.S.C. § 203 (FLSA
  definitions, for enterprise coverage).
- **FLSA enterprise-coverage rule:** $500,000 gross volume, money formatted as
  dollars, and the answer says plainly that individual coverage can still apply
  below the line.
- **Statute scoping:** when a threshold rule fires, composition stays inside the
  citation family it named (`29 U.S.C.`, `42 U.S.C.`, `29 C.F.R.`). Retrieval
  had been crossing from WARN to the FMLA because both say "60 days notice".
- **A real scorer:** `bench/coverage_eval.py` runs the engine over the threshold
  items with pre-registered expectations and exits 1 on any mismatch. Wired into
  `make bench`, `make coverage-check`, and CI.

## Measure

| Metric | Loop 4 | Loop 5 |
|---|---|---|
| Authorities in corpus | 14 | 18 (10 regulations + 8 statutes) |
| Coverage rules | 5 | 6 (adds FLSA enterprise) |
| Coverage cases scored | 5 by hand | **9/9 automated, exit 0** |
| Threshold items reported "not evaluated" | none | 4, named with the missing source |
| Tests | 53 | 66 (54 engine + 12 bench) |
| Gold-oracle | 1.000 | 1.000 |

Cases: FMLA ×3 (including both sides of the 75-mile radius), Title VII, ADA ×2,
ADEA, WARN, FLSA. Every one carries a verified citation.

Duty quoting after the additions:

| Question | Coverage | Quoted duty |
|---|---|---|
| 50 employees, ADA accommodation | yes | **42 U.S.C. § 12112(5)(A)** — reasonable accommodation, undue hardship |
| 150 employees, WARN notice | yes | none — coverage only |
| 200 employees, FMLA leave amount | yes | wrong span (29 C.F.R. § 825.300, notice of ineligibility) |

## Learn

1. **The scorer is the deliverable.** Nine results in CI is a different object
   from five results in a document. The four unmeasured items are now named
   beside their missing source instead of disappearing into a summary.
2. **Duty selection is not a threshold problem.** Coverage is deterministic and
   now passes 9/9. Choosing the operative sentence among 300 candidates is where
   the deterministic composer fails: it picked a WARN exception ("before the
   conclusion of the 60-day period") over the main rule, and an FMLA notice
   provision over the entitlement.
3. **Scope before rank.** Forcing composition into the statute's citation family
   removed the cross-statute quotes that passed verification while being
   irrelevant. Verification proves the words, not the law.
4. **The composer's failures are now visible, not hidden.** When the selected
   span is off-topic the answer is coverage-only and says the duty is not in the
   reviewed corpus. That is a worse demo and a better product.

## Decide (loop 6)

- **Content:** ingest 29 U.S.C. § 1161 (COBRA), § 218d (PUMP), and one state
  source (CA Labor Code) so four "not evaluated" items become measurable.
- **Duty selection:** stop tuning the lexical scorer. Either (a) add a
  second-pass check that asks whether the span answers the question and reject
  when it does not, or (b) wire a model behind `Composer` — the bake-off remains
  blocked on credentials.
- **Review remains the gate:** 64 items are `draft_unreviewed`. A 9/9 scorer on
  unreviewed gold is a consistency check, not an accuracy claim, and must not be
  presented as one.
