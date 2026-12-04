# Loop 2 — Threshold coverage

**Hypothesis:** the benchmark is not measuring what an SMB assistant actually
needs, because the first question for a 1–500 employee employer is "does this
law apply to me at all?" A benchmark without threshold items rewards a model
that knows doctrine and fails on coverage.

**Build (this loop):** 12 threshold items, both sides of every statutory line
that matters to the segment.

| Law | Threshold | Items |
|---|---|---|
| Title VII | 15+ employees | A-THRESH-001 (12, not covered) |
| ADA | 15+ employees | A-THRESH-002 (12), A-THRESH-012 (16, covered) |
| ADEA | 20+ employees | A-THRESH-003 (18) |
| COBRA | 20+ employees | A-THRESH-004 (18) |
| FMLA | 50 within 75 miles | A-THRESH-005 (55 total, 30 in radius), A-THRESH-011 (52/50) |
| WARN | 100+ employees | A-THRESH-006 (90) |
| FLSA enterprise | $500k gross volume | A-THRESH-007 ($300k, individual coverage) |
| CA pay transparency | 15+ employees | A-THRESH-008 (12) |
| NYC LL144 | 4+ employees in NYC | A-THRESH-009 (6) |
| PUMP space exemption | <50 employees | A-THRESH-010 (30) |

**Measure:**

| Metric | Before | After |
|---|---|---|
| items | 37 | 49 |
| citations | 73 | 91 |
| citations resolving | 45/45 checkable | 60/60 checkable (100%) |
| quotes verbatim | 3/3 | 3/3 |
| state-code cites manual | 28 | 31 |
| gold-oracle score | 1.000 | 1.000 |
| tests | 10 | 10 (all pass) |

**Learn:**

1. Coverage is now **lopsided the other way**: A (rule recall) is 28 of 49;
   B (element mapping) is 6, C (multi-jurisdiction) 4, D (documents) 4,
   E (actions) 7. The set measures recall, not assistance. That is the next
   rebalancing job.
2. Only 18 states appear, and 4 states (TX, CA, OH, NY) carry half the items.
   The 10-state plan in `research/09` is not reflected in the data yet.
3. All 49 items are `draft_unreviewed`. The benchmark cannot be published or
   used as a release gate until an employment attorney and an SHRM-SCP sign
   items off. This is now the critical path, not engineering.
4. Every threshold item cites a statute or regulation that machine-resolves
   (100% of checkable cites), so the legal *hooks* are sound even where the
   gold answer still needs review.
5. State-code verification remains manual (31 cites). CA/NY/NJ official sites
   are Cloudflare-walled to non-browser clients; NY has a free Open
   Legislation API key as the escape hatch.

**Decide (loop 3):**

- Rebalance: add 20 B/C/D/E items before adding any more A items.
- Recruit one employment attorney and one SHRM-SCP; review the 49 draft items
  before authoring more. Review is the bottleneck.
- Build the state resolver for NY via the free Open Legislation API; keep CA/NJ
  manual until a browser path exists.
- Do **not** run a model bake-off on a 49-item unreviewed set and call it a
  quality score. The next model comparison happens on reviewed items only.
