# Loop 11 — Workflow research, ranked catalog, dated plans

**Why:** loops 7–10 optimized a 64-item bench. Nobody had checked what work
actually arrives at a 1–500 employer, so the build order was a guess.

## Built

- `docs/RESEARCH-HR-WORKFLOWS.md` — Workday's published taxonomy (850+ business
  processes; the three it calls "most commonly used"), BLS turnover, HR Acuity
  ER volume, ScottMadden self-service rates; 15 workflows ranked by expected
  events per 100 employees per year, with inferred rates labelled as such.
- `simba/workflows.py` — machine-readable catalog: steps, documents, authority
  ids, build status, deterministic question router.
- `simba/plan.py` — turns a workflow + facts into a dated, cited plan. Every
  dated step carries a corpus authority; missing law is a blocker, not a guess.
- `GET /v1/workflows`, `GET /v1/workflows/{id}`, `POST /v1/workflows/{id}/plan`;
  `python3 -m simba workflows [id]`, `python3 -m simba plan <id>`.

## Measured

111 tests (14 new for plans). Plans verified against the corpus for:

| Case | Result |
|---|---|
| CA involuntary termination, 2026-12-20 | final pay due 2026-12-20, Cal. Lab. Code § 201 |
| CA voluntary termination | due +72 hours (3 calendar days, noted) |
| NY termination without payday | blocked: NY rules are payday-based |
| TX termination | blocked: no final-pay rule in corpus |
| WARN, 120 affected, layoff 2027-01-15 | notice due 2026-11-16, 29 U.S.C. § 2102 |
| WARN, 40 affected | conditional, not dated |
| FMLA request Fri 2026-12-04 | eligibility and designation due 2026-12-11 |
| FMLA certification | due 2026-12-19 |
| I-9 for start 2026-12-04 | due 2026-12-09, flagged uncited (8 CFR 274a.2 absent) |

## Learned

The plan layer exposes the corpus gap more sharply than Q&A did: two states of
final-pay rules means the flagship termination workflow blocks for 48 states.
That is the honest state of the product and the next loop's work.

## Next

1. Final-pay corpus: the ten largest states by employment (TX, FL, IL, PA, OH,
   GA, NC, MI, NJ, WA), official sources only.
2. COBRA: 29 U.S.C. § 1166, to date the 44-day notice.
3. I-9: 8 CFR 274a.2, to unblock onboarding.
