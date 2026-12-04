# Simba

**An employment-law assistant for US employers with 1–500 employees.**
Cited answers, finished documents, and auditable actions — built so a
non-lawyer can act, and a lawyer can check the work.

## Name

Simba. The project is named; the repository will be `simba` when it is pushed
to GitHub (suggested: `mega-byte2600/simba`). The local working directory is
still `~/projects/hr-legal-assistant`; renaming the folder is deferred until
the repo exists so paths in this dossier and the benchmark stay valid.

## What is here

```
research/          state-of-the-art dossier (competitors, academic, MBA, OSS, regulatory)
research/10-smb-segment.md   1–500 employee segment definition
bench/             ELAB-MVP: runnable benchmark, 37 items, scorers, citation checks
docs/lean/         BML plan, interview script
SECURITY.md        secrets/PII rules
scripts/audit.py   credential scan (make audit)
```

## Quick start

```bash
make test      # 10 scorer/schema invariants
make bench     # gold-oracle + refusal floor
make verify    # citation verification against eCFR / Cornell LII
make audit     # fail on credential-like strings
```

## Status

- Phase 0 research: complete (`research/`).
- Benchmark harness: working; gold-oracle 1.000, refusal floor 0.054.
- Citation verification: 45/45 checkable citations resolve, 3/3 quotes verbatim,
  28 state-code citations marked manual.
- Model bake-off: blocked on API credentials by design (no credential-store reads).
- SMB scope: fixed at 1–500 employees.

## Principles

1. Answer, don't search.
2. Provenance over fluency.
3. Say "I can't verify that."
4. The machine proposes, the human disposes.
5. Scope to the customer's footprint.
6. Teach the analysis.
7. Every action is reversible or approved.

## Repo hygiene before first push

- [x] README, SECURITY, .gitignore, Makefile
- [x] No secrets in worktree or history (`make audit`)
- [x] Tests + CI workflow
- [ ] Choose a license (private until first design partner; then Apache-2.0 or BUSL)
- [ ] `git remote add origin git@github.com:mega-byte2600/simba.git`
