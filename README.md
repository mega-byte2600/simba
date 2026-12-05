# Simba

**An employment-law assistant for US employers with 1–500 employees.**
Cited answers, finished documents, and auditable actions — built so a
non-lawyer can act, and a lawyer can check the work.

The product question is not "what does the law say." It is **"does it apply to
me, what does it require, and what do I do next."** Simba answers in that order:
a deterministic coverage check first, then the rule, then the quoted source.

## What works today

- **Cited answers from primary law.** 10 federal regulations from eCFR and 8
  U.S. Code sections from GPO; every quote is checked verbatim against the
  source before it is shown.
- **Coverage check before doctrine.** Six threshold rules — FMLA, Title VII,
  ADA, ADEA, WARN, FLSA enterprise — answer "does this law apply to me" from the
  headcount or revenue, with the controlling sentence quoted. Missing facts
  produce "unclear", never a guess.
- **Refusal is a designed outcome.** Out-of-scope questions, missing authority,
  and unverified citations end in "I can't verify that," with the reason.
- **Action policy.** Typed actions carry risk tiers 0–4; tier 4 is refused by
  the product, and tier 3 requires HR director plus counsel.

Not built yet: the API/UI, documents, HRIS connectors, and the model-backed
composer (blocked on API credentials by design). The deterministic composer is
the current baseline.

## Quick start

```bash
make corpus    # fetch federal authorities from eCFR into data/authorities/
make test      # 66 tests: engine, corpus, ingest, coverage, CLI, bench invariants
make coverage-check  # 9/9 coverage cases vs bench gold, exits nonzero on drift
make bench     # gold-oracle 1.000 + refusal floor
make verify    # citation checks against eCFR / Cornell LII
make audit     # fail on credential-like strings
```

Ask a question:

```bash
python3 -m simba ask "We have 40 employees in Ohio. Does the FMLA apply to us?" \
    --state OH --employees 40
```

```
ANSWER    [high confidence, authorities as of 2026-12-05]
  FMLA coverage: no — you report 40 employees in total, and coverage requires
  50 or more employees within 75 miles of the worksite. Next step: this federal
  law does not cover you, but state law or your own handbook may still give a
  right. Check both before deciding.

EVIDENCE
  [verified] 29 C.F.R. § 825.104
           source: https://www.ecfr.gov/api/versioner/v1/full/2026-12-03/title-29.xml?part=825&section=825.104
           "An employer covered by FMLA is any person engaged in commerce or in
           any industry or activity affecting commerce, who employs 50 or more
           employees ..."
```

`--json` returns the answer contract (answer, rule, citations, jurisdiction,
confidence, assumptions, escalate, authorities_as_of, action, coverage).

## Layout

```
simba/                 engine: contracts, authority store, BM25, verifier,
                       action policy, coverage rules, corpus I/O, eCFR ingest, CLI
bench/                 ELAB-MVP benchmark: 64 items, scorers, citation checks
data/authorities/      fetched corpus (JSONL)
research/              market, academic, legal, OSS, infrastructure dossier
docs/                  architecture, BML plan and loop logs, ecosystem scan
```

## Principles

1. Answer, don't search.
2. Provenance over fluency.
3. Say "I can't verify that."
4. The machine proposes, the human disposes.
5. Scope to the customer's footprint.
6. Teach the analysis.
7. Every action is reversible or approved.

## Limits, stated plainly

- The corpus is 18 federal authorities. State law is not ingested yet, so a
  state-specific question will correctly refuse rather than guess.
- No model is wired in. The extractive composer quotes real text and cannot
  invent a citation, but it does not reason across authorities: it answers
  coverage and single-span duty questions, not multi-step analysis.
- All 64 benchmark items are `draft_unreviewed`. Nothing here is a legal opinion
  or a release gate until an employment attorney and an SHRM-SCP sign them off.
