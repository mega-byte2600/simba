# Loop 4 — The other thresholds: U.S. Code coverage

**Hypothesis:** the FMLA coverage rule generalizes. If the corpus carries the
U.S. Code sections that define "employer," the same deterministic mechanism
answers the EEO and WARN threshold questions with no model and no new reasoning
code.

**Pre-registered threshold:** of the bench threshold items whose controlling
statute is ingested, 5/5 must produce the gold covered/not-covered status with a
verified quote. Fewer than 5/5 is a fail.

## Build

- **U.S. Code ingest.** `simba/ingest.py` resolves a section through the GPO
  link service, rewrites the edition PDF target to its HTML sibling, and keeps
  only `statutory-body` paragraphs. Amendment notes, editorial notes, source
  credits and navigation boilerplate are excluded: they are not law.
- **Four new rules**, each with a verbatim quoted sentence and a named authority:
  Title VII (15 employees), ADA (15), ADEA (20), WARN (100, excluding part-time).
- **Retrieval cannot rank the controlling provision out.** When a coverage rule
  fires, its authority is inserted into the evidence set before composition.
- **A retrieved paragraph must earn its place.** Next to a verified threshold it
  is appended only if it shares two substantive (non-boilerplate) terms with the
  question. Otherwise the answer is the threshold alone, plus a next step.
- **Word-boundary keyword matching.** "Canada" no longer triggers the ADA.

## Measure

| Metric | Before | After |
|---|---|---|
| Authorities in corpus | 10 regulations | 14 (10 regulations + 4 statutes) |
| Coverage rules grounded in corpus | 1 | 5 |
| Bench threshold items with the controlling statute ingested | — | **5/5 correct status + verified quote** |
| Unit tests | 45 | 53 |
| Gold-oracle | 1.000 | 1.000 |

The five items, run against the fetched corpus:

| Item | Headcount | Law | Engine | Gold |
|---|---:|---|---|---|
| A-THRESH-001 | 12 | Title VII | not covered | "Not federally" |
| A-THRESH-002 | 12 | ADA | not covered | "Not under the federal ADA" |
| A-THRESH-012 | 16 | ADA | covered | "Yes to coverage" |
| A-THRESH-003 | 18 | ADEA | not covered | "Not federally" |
| A-THRESH-006 | 90 | WARN | not covered | "No" |

Not measurable yet: COBRA, FLSA enterprise coverage, CA pay transparency, NYC
LL144, PUMP — their controlling provisions are not in the corpus. They are
unchanged, not passed.

## Learn

1. **The mechanism generalizes; the content is still the constraint.** Adding
   four statutes cost one parser and four data records. Every remaining
   threshold needs a source, not code.
2. **Retrieval is not a truth mechanism.** BM25 ranked the Title VII definitions
   above the ADA definitions for an ADA question because the Title VII section
   is longer and repeats "employees". Forcing the rule's authority into evidence
   fixed it. Any future rule must carry its authority id, not a search query.
3. **A verified threshold plus an unrelated quotation is worse than the
   threshold alone.** The first version appended a Title VII passage about
   abortion benefits to an ADA accommodation answer, with a green "verified"
   badge, because the quote really was in the source. Verification proves the
   words, not the relevance. The on-topic gate is now part of the composer
   contract.
4. **The composer still cannot answer "what does this require".** It quotes, it
   does not reason. Coverage questions are now answered well; duty questions are
   answered only when one span happens to carry the rule.

## Decide (loop 5)

- Ingest 29 U.S.C. § 2102 (WARN notice), 29 U.S.C. § 2612 (FMLA entitlement),
  and 42 U.S.C. § 12112 (ADA duties) so covered answers have an operative rule
  to quote.
- Add COBRA and FLSA enterprise coverage once their provisions are ingested.
- Add a coverage scorer to the bench: today the five results above were run by
  hand, which is how a measurement becomes a story.
- The content bottleneck is now explicit: 64 items are still
  `draft_unreviewed`. Engineering can keep widening coverage, but nothing here
  is publishable until an employment attorney and an SHRM-SCP sign items off.
