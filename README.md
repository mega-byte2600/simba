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
- **A plan for all 15 ranked workflows.** Each plan dates the legal gates the
  corpus can ground (final pay, WARN, FMLA notices, I-9, COBRA screening, salary
  basis, ADA/Title VII coverage), marks scope gaps conditional, and blocks with
  the named missing fact or authority instead of inventing a date. No `ready`
  step exists without a resolved citation — enforced by `make workflow-check`.

Not built yet: the API/UI, documents, HRIS connectors, and the model-backed
composer (blocked on API credentials by design). The deterministic composer is
the current baseline.

## Quick start

```bash
make corpus    # fetch federal authorities from eCFR into data/authorities/
make test      # 133 tests: engine, corpus, ingest, coverage, CLI, API, bench, workflows
make coverage-check  # 9/9 coverage cases vs bench gold, exits nonzero on drift
make workflow-check  # 56 workflow cases + invariants across all 15 workflows
make serve     # HTTP API on :8000 (needs .venv; see API below)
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

## Live demo (GitHub Pages)

**https://mega-byte2600.github.io/simba/**

One repository. Pages serves the built static site from `docs/` — the engine and
corpus compiled in, running client-side with Pyodide. Nothing is sent to a
server. `make pages` rebuilds `docs/`; CI fails if the site is stale, so the
deployed demo cannot drift from the source.

It is installable: `manifest.webmanifest` + `sw.js` cache the shell, engine and
corpus, so it opens standalone from the home screen and works offline after the
first load (iOS: Share → Add to Home Screen).

## HTTP API

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
make serve                      # http://127.0.0.1:8000
curl -s localhost:8000/health
curl -s -X POST localhost:8000/v1/answers -H 'content-type: application/json' -d \
  '{"question":"We have 12 employees in Ohio. Can we be sued for race discrimination?",
    "states":["OH"],"employees":12}'
```

`/v1/answers` returns the answer contract plus a `coverage` array. Without a key
it is stateless. With a tenant key it persists answers, meters usage, and
appends to a hash-chained audit log. Tenant creation, keys, and the audit
endpoints are documented in `docs/API-TENANCY.md`.

## Model composer

The engine ships with an offline extractive composer. A model can be placed
behind the same interface, but it may only quote the evidence it is given; every
citation is still resolved and every quote checked verbatim.

```bash
export SIMBA_MODEL_BASE_URL=https://api.openai.com/v1
export SIMBA_MODEL_API_KEY=...
export SIMBA_MODEL=gpt-4o-mini
python3 -m simba ask "..." --composer model
```

No model call has been made in this repository yet: no credentials are present.
The adapter is tested against a local stub server.

## Limits, stated plainly

- The corpus is 20 authorities: 18 federal plus Cal. Lab. Code § 201 and
  N.Y. Lab. Law § 191. Other states are not ingested, so those questions
  refuse rather than guess.
- Element analysis is **beta**. On a pre-registered held-out set of rephrased
  fact patterns it detects the claim 2/6 times and gets 32% of element statuses
  (`make holdout`). It stays silent rather than guessing, but do not rely on it
  yet.
- Nine of fifteen workflow plans return `blocked` on an empty matter because a
  required source is not ingested (state final pay, COBRA notice, I-9, FCRA,
  EEO-1, OSHA). The blocker names the citation to add; it does not guess. The
  workflow gate is a fitted regression suite, not accuracy evidence.
- No model is wired in. The extractive composer quotes real text and cannot
  invent a citation, but it does not reason across authorities: it answers
  coverage and single-span duty questions, not multi-step analysis.
- All 64 benchmark items are `draft_unreviewed`. Nothing here is a legal opinion
  or a release gate until an employment attorney and an SHRM-SCP sign them off.
