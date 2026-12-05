# Loop 3 — From retrieved paragraph to decided question

**Hypothesis:** the first question a 1–500 employee employer asks is *does this
law apply to me at all*, and it is a threshold question, not a semantic one. A
deterministic coverage check, grounded in a verbatim sentence of primary law,
turns a vague answer into a decision — and it can be built without a model.

**Pre-registered threshold:** the three FMLA coverage items in the bench set are
answered with the correct covered/not-covered status and a verified citation.
Threshold: 3/3. Anything less is a fail, not a partial.

## Build

- **Corpus ingest, end to end.** `simba/ingest.py` fetches eCFR sections at a
  point-in-time date, parses heading + paragraphs verbatim, and records the date
  actually served. eCFR has no snapshot for the current day, so the fetcher
  steps back until a version resolves rather than claiming a date it did not
  read. `make corpus` writes `data/authorities/federal.jsonl`.
- **Validated corpus format.** `simba/corpus.py` loads JSONL, rejects unknown
  fields, bad jurisdictions, inverted effective windows, duplicate ids, and
  merges by id on save.
- **A product surface.** `python3 -m simba ask "..." --state OH --employees 40`
  returns the answer contract as text or `--json`; `python3 -m simba corpus`
  summarizes coverage of the corpus.
- **Coverage rules.** `simba/coverage.py` holds typed threshold rules with the
  exact quoted sentence that states the line. Missing facts produce "unclear",
  never a guess. When coverage is negative the engine suppresses the entitlement
  passage instead of quoting law that does not bind the employer.
- **Composer v2.** The extractive fallback now splits numbered enumerators,
  prefers operative sentences over examples, is asked unit-aware duration
  questions, and caps quote length. It still cannot invent a citation.

## Measure

| Metric | Before | After |
|---|---|---|
| Authorities in corpus | 0 (test fixtures only) | 10 federal regulations, fetched |
| User-facing surface | none | `python3 -m simba ask`, text + JSON |
| Coverage rules grounded in corpus | 0 | 1 (FMLA employer coverage) |
| FMLA coverage items correct + cited | — | **3/3** (A-FMLA-001, A-THRESH-005, A-THRESH-011) |
| Unit tests | 10 | 45 |
| Bench gold-oracle | 1.000 (64 items) | 1.000 (unchanged) |
| Credential scan | 0 | 0 |

The three items, run against the fetched corpus:

| Item | Facts | Engine status | Gold |
|---|---|---|---|
| A-FMLA-001 | 40 employees, OH | not covered | "Probably not under the FMLA" |
| A-THRESH-005 | 55 total, 30 within 75 miles | not covered | "Not on these facts" |
| A-THRESH-011 | 52 total, 50 within 75 miles | covered | "Yes" |

Each answer carries a verified quote from 29 C.F.R. § 825.104.

## Learn

1. **Threshold logic is cheap and high-value.** The expensive part of SMB
   employment law is not doctrine, it is applicability. One deterministic rule
   already answers the most common FMLA question better than the composer did.
2. **The corpus, not the model, is the constraint.** Only one rule could be
   grounded because only federal regulations are ingested. Title VII, ADA, ADEA,
   COBRA, WARN and FLSA enterprise coverage live in the U.S. Code, which is not
   in the corpus. The next content task is a USC ingester, not a prompt change.
3. **The composer is still the weak link on multi-part questions.** It will cite
   a procedurally correct but non-responsive paragraph (e.g. the rolling
   12-month method) when the question mixes coverage and entitlement. The
   coverage block hides that on threshold questions; it does not fix it.
4. **Contract changes were necessary and small:** `Authority.retrieved_at` and
   `TurnState.coverage`. Neither changes the answer contract shape.

## Decide (loop 4)

- Add a U.S. Code ingester (govinfo `uscode` XML or Cornell LII) so coverage
  rules for Title VII (15), ADA (15), ADEA (20), COBRA (20), WARN (100) and FLSA
  enterprise coverage ($500k) can be grounded and cited.
- Add a coverage scorer to the bench so the 12 threshold items are measured, not
  inspected by hand.
- Keep the composer deterministic until an API key exists. Improve selection
  with a second-pass "does this span answer the question asked" check rather
  than a larger synonym table.
