"""Measure the deterministic coverage rules against the bench threshold items.

This is the scorer Loop 4 said was missing: five results were previously run by
hand, which is how a measurement becomes a story.

Only items whose controlling provision is in the corpus are scored. The rest are
reported as not evaluated, never as passes.

    python3 -m bench.coverage_eval
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

from simba import AuthorityStore
from simba.corpus import load_authorities
from simba.engine import Engine

CORPUS = Path("data/authorities/federal.jsonl")
ITEMS = Path("bench/items.jsonl")


@dataclass(frozen=True)
class Case:
    item: str
    law: str
    expected: str                 # covered | not_covered
    facts: dict                   # overrides/additions to employees from the item


# Pre-registered expectations, written from the item's gold answer. Adding a case
# after seeing a failure is the same as moving the goalposts.
CASES: tuple[Case, ...] = (
    Case("A-FMLA-001", "FMLA", "not_covered", {}),
    Case("A-THRESH-005", "FMLA", "not_covered", {"employees_within_75_miles": 30}),
    Case("A-THRESH-011", "FMLA", "covered", {"employees_within_75_miles": 50}),
    Case("A-THRESH-001", "Title VII", "not_covered", {}),
    Case("A-THRESH-002", "ADA", "not_covered", {}),
    Case("A-THRESH-012", "ADA", "covered", {}),
    Case("A-THRESH-003", "ADEA", "not_covered", {}),
    Case("A-THRESH-006", "WARN", "not_covered", {}),
    Case("A-THRESH-007", "FLSA", "not_covered", {"gross_volume": 300_000}),
)

# Threshold items whose controlling provision is not ingested. Reporting them
# separately keeps "not measured" from looking like "passed".
NOT_EVALUATED = {
    "A-THRESH-004": "COBRA (29 U.S.C. § 1161) not ingested",
    "A-THRESH-008": "CA pay transparency (state statute) not ingested",
    "A-THRESH-009": "NYC Local Law 144 (local law) not ingested",
    "A-THRESH-010": "PUMP Act (29 U.S.C. § 218d) not ingested",
}


def run(corpus: Path = CORPUS, items: Path = ITEMS) -> int:
    if not corpus.exists():
        print(f"corpus not found: {corpus}\nGenerate it with: make corpus", file=sys.stderr)
        return 2
    store = AuthorityStore(load_authorities(corpus))
    rows = {r["id"]: r for r in (json.loads(line) for line in items.read_text().splitlines())}
    engine = Engine(store)

    failures = 0
    print(f"{'item':<15} {'law':<10} {'headcount':>9}  {'expected':<12} {'actual':<12} cite")
    print("-" * 78)
    for case in CASES:
        row = rows[case.item]
        footprint = ["US"] + [f"US-{s}" for s in row["smb"]["states"]]
        facts = {"employees": row["smb"]["employees"], **case.facts}
        st = engine.run(row["question"], footprint, facts)
        finding = next((f for f in st.coverage if f.law == case.law), None)
        actual = finding.status if finding else "no_rule"
        cites = [c for c in (st.answer.citations if st.answer else []) if c.cite and c.verified]
        ok = actual == case.expected
        failures += 0 if ok else 1
        cite = cites[0].cite if cites else "-"
        print(f"{case.item:<15} {case.law:<10} {facts['employees']:>9}  "
              f"{case.expected:<12} {actual:<12} {cite}  {'ok' if ok else 'FAIL'}")

    print(f"\n{len(CASES) - failures}/{len(CASES)} coverage cases match gold")
    if NOT_EVALUATED:
        print("not evaluated (provision not in corpus):")
        for item, why in NOT_EVALUATED.items():
            print(f"  {item:<15} {why}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(run())
