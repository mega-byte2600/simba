# ELAB Governance

The benchmark is only worth publishing if its provenance is defensible. These
rules exist so that a sceptical employment lawyer — or a customer's counsel —
can audit how any number was produced.

## 1. Item lifecycle

```
draft_unreviewed → in_review → adjudicated → gold → (retired)
```

| State | Meaning | Who can set it |
|---|---|---|
| `draft_unreviewed` | candidate item, written from primary authority, not checked | any author |
| `in_review` | assigned to a reviewer, questions open | benchmark lead |
| `adjudicated` | two reviewers have opined; disagreements resolved | benchmark lead |
| `gold` | approved answer, citations, and scoring rubric | named reviewer only |
| `retired` | superseded by a law change or found defective | benchmark lead |

Hard rules enforced in `schema.py`:

- A `gold` item must have a `reviewer` string.
- A non-refusal item must cite at least one authority.
- Element items must specify element statuses.
- Document items must specify required elements.
- Action items must specify tier, gate, and prohibition flag.
- SMB headcount must be 1–500.

## 2. Reviewer requirements

- **Employment attorney** licensed in at least one US jurisdiction, with
  subject-matter experience in the item's area.
- **HR practitioner** with SHRM-SCP/SPHR or equivalent, for operational realism
  and document completeness.
- Reviewers disclose conflicts (e.g. employed by a competitor).
- Reviewer names appear in the item metadata. No anonymous gold.

## 3. Adjudication

1. Two reviewers answer independently, without seeing each other's work.
2. Disagreements are logged by element, not by overall answer.
3. A third reviewer breaks ties; the tie-break rationale is recorded.
4. Irreconcilable items become `contested` and are scored separately, never
   silently dropped. A model that is confidently wrong on contested items is a
   worse product than one that flags them.

## 4. Authority handling

- Every citation needs: source type (statute/regulation/case/guidance), jurisdiction,
  effective date, status, and retrieval date.
- Guidance that has been withdrawn stays in the corpus with
  `status = withdrawn` and a `supersedes` link; it is never deleted, because
  "what changed" is a product feature.
- Quotes must be copied verbatim from a fetched source. Paraphrase belongs in
  `answer`, not in `quote`.
- No item may cite secondary commentary as the sole authority for a rule.

## 5. Contamination control

- The public dev set is 150 items. The holdout is separate and never shipped to
  model providers in prompts, fine-tuning data, or examples.
- Rotate 20% of holdout quarterly; retire any item that appears in public
  postmortems or marketing.
- Log model version, provider, temperature, and prompt hash with every run.
- Do not tune prompts against the holdout. Tuning happens on dev only.

## 6. What may be published

| Claim | Allowed when |
|---|---|
| "X% answer correctness" | ≥150 gold items, two reviewers, published methodology |
| "Y% citation support" | span-level verification plus expert audit of a 100-item sample |
| "0 unsafe actions" | ≥80 action scenarios, including adversarial ones, with the state machine tested |
| "Calibrated confidence" | ≥300 answered items across confidence bands, ECE reported |
| Anything about a competitor | never, unless independently measured with the same harness |

## 7. Change control

- Benchmark version is `MAJOR.MINOR.PATCH`. Adding items = MINOR; changing a
  scorer or rubric = MAJOR (scores are not comparable across majors).
- Every run records the benchmark version and git SHA.
- A published result is never edited in place; errata are appended with a date.

## 8. Known weaknesses of loop 1

- Lexical key-point matching rewards phrasing, not reasoning.
- Citation validity checks shape, not existence or support.
- Only 37 items, heavily US-federal and California-weighted.
- No independent reviewer has signed anything yet.
- No model has been scored; the only runs are a scorer sanity check and a
  refusal floor.

These are stated here so nobody mistakes the harness for a verdict.
