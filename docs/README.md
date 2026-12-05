# Simba documentation

Read in this order.

| Document | What it answers |
|---|---|
| `../README.md` | What Simba is, quick start, status |
| `PROJECT.md` | Name, repo plan, hygiene checklist |
| `ARCHITECTURE.md` | Engine decision, component map, agentic design, infra, build slices |
| `ECOSYSTEM-SCAN.md` | GitHub + literature scan, build-vs-borrow map, licensing |
| `lean/BML-PLAN.md` | Hypotheses, experiments, thresholds, kill criteria |
| `lean/LOOP-2.md` | What loop 2 built, measured, learned |
| `lean/INTERVIEW-SCRIPT.md` | SMB interview script and scoring sheet |
| `../research/` | Market, academic, MBA, OSS, regulatory, requirements dossier |
| `../bench/README.md` | ELAB benchmark: items, metrics, citation verification |
| `../bench/GOVERNANCE.md` | Item lifecycle, reviewer rules, publication rules |
| `../SECURITY.md` | Secrets/PII rules and incident response |

## Design invariants

1. The answer contract is the product; the chat is a rendering of it.
2. No citation is emitted unless it resolves and, when quoted, the quote is in
   the source.
3. Hard filters (jurisdiction, status, date) run before ranking.
4. Only typed actions execute; tier 4 never does.
5. Every answer and action is reconstructible from the audit ledger.
6. Customer data never trains a model and never crosses tenants.

## Where the code lives

```
simba/            engine (contracts, authority store, retrieval, verify, policy)
bench/            ELAB benchmark and citation checks
scripts/audit.py  credential scan
```

Run `make test`, `make bench`, `make verify`, `make audit`.
