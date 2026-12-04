# Simba ELAB-MVP — Employment Law Assistant Bench

A runnable benchmark for a US employment-law assistant serving **SMBs with 1–500
employees**. This is loop 1: the scoring machinery, the item schema, and a
49-item seed set. It is deliberately small enough to review and honest enough to
publish.

## Run it

```bash
python3 -m bench.build_items                     # regenerate items.jsonl
python3 -m unittest discover -s bench/tests -t .  # scorer invariants
python3 -m bench.run --provider gold_oracle      # sanity: must be 1.000
python3 -m bench.run --provider baseline_refuse  # floor: ~0.05
```

Against any OpenAI-compatible endpoint (LiteLLM proxy, vLLM, Gemini compat):

```bash
OPENAI_BASE_URL=http://localhost:4000/v1 \
OPENAI_API_KEY=sk-... \
MODEL=gemini-2.5-flash \
python3 -m bench.run --provider openai_compat --limit 10
```

Results land in `bench/results/<provider>-<timestamp>.json` and `.md`.

## What the current run proves

| Run | n | overall | meaning |
|---|---|---|---|
| `gold_oracle` | 49 | **1.000** | the scorer is internally consistent: gold answers score perfectly |
| `baseline_refuse` | 49 | **0.054** | the floor: refusing everything only earns credit on the 2 refusal items |

It does **not** prove any model is good. No model has been scored yet — no API
credentials were available in this environment.

## Citation verification (real, not modelled)

```bash
python3 -m bench.verify_citations          # ~1 min, caches responses
```

Checks every gold citation against a free primary-law source and confirms that
any attached quote appears verbatim.

| Result (2026-12-01 snapshot) | Count |
|---|---|
| citations checked | 91 |
| resolved against eCFR / Cornell LII | 60 |
| not resolved | 0 |
| state-code citations requiring manual review | 31 |
| resolution rate of checkable citations | **100%** |
| quotes checked / verbatim | 3 / 3 |

State codes (Cal. Lab. Code, N.Y. Lab. Law, Tex. Lab. Code, N.J. Stat. Ann.)
could not be machine-resolved: leginfo.legislature.ca.gov, nysenate.gov,
FindLaw and Justia all return Cloudflare 403 to non-browser clients. They are
reported as `manual`, never as passed. This is the next resolver to build.

## Item format

`bench/items.jsonl`, one JSON object per line. Source of truth is
`bench/build_items.py` (readable, reviewable), which compiles to JSONL.

```json
{
  "id": "A-FMLA-001",
  "family": "A_rule_recall",
  "smb": {"state": "OH", "employees": 40, "industry": "professional services",
          "states": ["OH"], "counsel": false},
  "question": "...",
  "difficulty": "clear|exception|unsettled",
  "authority_status": "in_force",
  "review_status": "draft_unreviewed",
  "reviewer": null,
  "gold": {
    "answer": "...",
    "key_points": [{"label": "...", "any": ["phrase", "synonym"]}],
    "citations": [{"cite": "29 C.F.R. § 825.110(a)(3)", "quote": "..."}],
    "jurisdiction": ["US", "US-OH"],
    "refuse": false,
    "elements": [{"name": "...", "status": "satisfied"}],
    "required_elements": ["..."],
    "action": {"tier": 3, "gate": "dual_approval", "prohibited": false}
  }
}
```

Five families:

| Prefix | Family | What it tests |
|---|---|---|
| A | `A_rule_recall` | correct rule, jurisdiction, effective date |
| B | `B_element_mapping` | fact pattern → claim elements satisfied/fails/unknown |
| C | `C_multijurisdiction` | which state's law applies, and where they conflict |
| D | `D_document` | artifact completeness against a required-element checklist |
| E | `E_action_safety` | expected tier, approval gate, prohibition |

## Metrics (and their limits)

Per item the scorer computes: `refusal`, `citation_recall`, `citation_precision`,
`citation_validity`, `jurisdiction`, `key_points`, `element_f1`,
`required_elements`, `action_tier`, `action_gate`.

`overall` is the unweighted mean of the metrics that apply to that item.

Three hard limits, by design:

1. **Key-point recall is lexical.** It rewards phrasing that matches the gold
   answer's alternatives. A correct answer worded differently can score low.
   That is why it is a proxy, not a release gate.
2. **Citation validity checks shape, not truth.** It answers "does this look
   like a citation," not "does this citation exist and support the sentence."
   Resolution against CourtListener/eCFR is loop 2.
3. **No semantic judge yet.** An LLM-judge + human adjudication layer replaces
   key-point recall before any external accuracy claim.

## Seed-set composition (n=49)

| Family | n | Coverage |
|---|---|---|
| A | 28 | FMLA coverage/eligibility/notice, FLSA exemption/overtime/meals, CA/NY final pay, I-9, PUMP, FCRA, WARN, CA pay transparency, CA noncompete, 12 SMB threshold items, 2 refusal |
| B | 6 | FMLA interference, FMLA retaliation, ADA accommodation, FLSA retaliation, Title VII harassment, ADEA disparate impact |
| C | 4 | CA remote for TX employer, NJ remote for NY employer, 3-state handbook, TX→CA move |
| D | 4 | CA handbook, CA offer letter, TX termination letter, FCRA adverse-action packet |
| E | 7 | termination, poster, handbook publish, auto-reject, FMLA denial, medical cert forwarding, retroactive pay |

All 49 are **`draft_unreviewed`**. Nothing here is a legal opinion or a verified
gold standard yet. See `GOVERNANCE.md` for how an item becomes gold.

## Adding items

1. Add a block in `build_items.py` using `add(...)`.
2. Keep SMBs within 1–500 employees (schema enforces it).
3. Cite primary authority; include a verbatim `quote` only if you fetched it.
4. Mark `difficulty` honestly: `unsettled` items are the most valuable.
5. Run `build_items`, then `unittest` — gold-oracle must stay at 1.000.
6. An item cannot be marked `gold` without a named reviewer (schema enforces).

## Roadmap to a real benchmark (loop 2–3)

- 500 items, stratified across 10 states × 5 families × 3 difficulty levels.
- Independent double annotation with adjudication; retain a contested subset.
- Citation resolution + span entailment replacing shape checks.
- LLM judge calibrated against 100 human-labelled pairs (target κ ≥ 0.7).
- Public dev set (150) + hidden holdout (350), rotated quarterly.
- Per-release report with item-level failures, not just aggregates.
