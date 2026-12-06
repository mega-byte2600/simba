# Loop 6 — Ship it: remote, API, state law, model adapter

**Hypothesis:** the last loop's "blocked" list was mostly untested, not
blocked. GitHub auth existed, state law was reachable through a normal browser
fetch, FastAPI installs, and a model can be wired behind an interface without a
key. Ship all four and measure what actually works.

## What shipped

| Item | State | Evidence |
|---|---|---|
| GitHub remote | **done** | private `mega-byte2600/simba`, branch `master` pushed |
| HTTP API | **done, local** | `POST /v1/answers`, `GET /health`, `GET /v1/corpus`; live curl returns a verified Title VII threshold answer |
| State law | **done, 2 sections** | Cal. Lab. Code § 201, N.Y. Lab. Law § 191, jurisdiction-scoped; CA final-pay question quotes § 201(a) |
| Model adapter | **wired, not live** | OpenAI-compatible `Composer`; tested against a local stub server; no credentials in this environment |

## Build details

- **Push.** `gh auth setup-git` was not enough: the system `git` is 2.23.0 and
  its `git-receive-pack` over HTTP/2 returns 400 against GitHub. `/opt/homebrew/bin/git`
  (2.51.0) pushes cleanly. The failure looked like an auth problem and was not
  one; the credential was fine, the client was old.
- **API.** `simba/api.py` loads the corpus directory at startup, validates
  requests with Pydantic, and returns the same answer contract as the CLI.
  Coverage findings are a first-class field. No auth, no tenancy, no persistence
  — none are faked.
- **State corpus.** `data/authorities/state.jsonl`, two records with
  `source_url`, `retrieved_at`, and verbatim text. The CLI now loads every
  `*.jsonl` under `data/authorities/`, refuses duplicate ids across files, and
  jurisdiction filters keep CA law out of a Texas footprint.
- **Composer fixes found by the state work.** A named state now outranks a
  federal provision that shares vocabulary; a section's lead sentence is
  preferred when the state is named; subordinate clauses ("provided, however",
  "shall be deemed") are down-weighted. Without these, a CA final-pay question
  answered with the seasonal-layoff carve-out and then with the ADA.
- **Classification fix.** "When must we pay a terminated employee?" was routed
  as an action because the word "terminated" matched. Action words now require
  an object ("terminate the", "send the").
- **Model adapter.** `simba/model.py` speaks the OpenAI chat-completions shape,
  accepts only citations it was given, and leaves quote verification to the
  deterministic verifier. Enabled with `SIMBA_MODEL_BASE_URL`,
  `SIMBA_MODEL_API_KEY`, `SIMBA_MODEL`, and `--composer model`.

## Measure

| Metric | Before | After |
|---|---|---|
| Remote | none | private repo, master pushed |
| Authorities | 18 | 20 (18 federal + 2 state) |
| Surfaces | CLI | CLI + HTTP API |
| Tests | 60 | 65 (FastAPI installed; 60 without) |
| Live API check | — | `/health` 200, `POST /v1/answers` 200, citation `verified: true` |
| Model | none | adapter + stub-server tests; **no live call** |

## Learn

1. **"Blocked" needs a probe.** Three of the four items were blocked by
   assumption, not by a missing credential. The only real missing credential is
   a model API key.
2. **A 6-year-old git can fail a push in a way that looks like auth.** Diagnose
   the client before rotating tokens.
3. **State law is fetchable but not by the project's own HTTP client.** leginfo
   and nysenate return 403 to plain clients; the records were fetched through a
   browser rendering and committed with provenance. That is acceptable for a
   curated corpus and wrong for a nightly sync; a sync needs a licensed API.
4. **More authority exposes more composer failure.** The CA § 201 run picked the
   seasonal carve-out until subordinate clauses were penalised. Lexical
   selection keeps needing patches per statute, which is exactly the argument
   for the model composer.

## Not done, plainly

- API is not deployed. `render.yaml` is written; no Render deploy was triggered.
- Model is not live: no `SIMBA_MODEL_*` credentials exist here, so no real model
  call has been made. The adapter and its parsing are tested; quality is not.
- State law is two sections in two states, not 50.
- No auth, tenancy, rate limits, persistence, or UI.
- Bench items remain `draft_unreviewed`.
