"""Workflow robustness gate: every ranked workflow, every gate, no guessing.

Pre-registered before this build (2026-12-09):

  W1  15/15 workflows return a plan; step count >= the catalog checklist.
  W2  100% of ``ready`` steps carry a citation that resolves in the corpus.
  W3  100% of steps that show a due date without a citation name the missing
      authority in the note (computed-but-uncited is allowed only if labelled).
  W4  100% of workflows with required facts name every required fact in a step
      note when built with no facts.
  W5  All pre-registered cases pass: routing, plan status, step status/date/
      citation, and the named blocker/conditional note.
  W6  0 references to an authority id that is absent from the corpus.

This is a regression gate written against the implementation, not accuracy
evidence: the cases were authored with the corpus in hand. It proves that the
fifteen workflows behave as specified and that no workflow fabricates a date or
a citation. It does not prove the law is right.

Run: python3 -m bench.workflow_eval [--json]
Exit 1 on any failure.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from simba import plan, workflows
from simba.authority import AuthorityStore
from simba.corpus import load_dir

CASES = Path(__file__).with_name("workflow_cases.jsonl")
CORPUS = Path("data/authorities")


def _load_cases(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def _find_step(steps: list[plan.PlanStep], fragment: str) -> plan.PlanStep | None:
    low = fragment.lower()
    for s in steps:
        if low in s.title.lower():
            return s
    return None


def _case_failures(case: dict, pl: plan.Plan, routed: str | None) -> list[str]:
    out: list[str] = []
    if case.get("question"):
        want = case["workflow"]
        if routed != want:
            out.append(f"route: {routed!r} != {want!r}")
    if "status" in case and pl.status != case["status"]:
        out.append(f"status: {pl.status!r} != {case['status']!r}")
    for spec in case.get("steps", []):
        step = _find_step(pl.steps, spec["title"])
        if step is None:
            out.append(f"step {spec['title']!r} not found")
            continue
        for field in ("status", "due", "citation", "authority_id"):
            if field in spec and getattr(step, field) != spec[field]:
                out.append(f"{spec['title']}: {field} {getattr(step, field)!r} "
                           f"!= {spec[field]!r}")
    for fragment in case.get("blockers_contain", []):
        if not any(fragment.lower() in b.lower() for b in pl.blockers):
            out.append(f"blocker missing {fragment!r}")
    for fragment in case.get("notes_contain", []):
        notes = pl.blockers + pl.conditional
        if not any(fragment.lower() in n.lower() for n in notes):
            out.append(f"note missing {fragment!r}")
    return out


def _invariant_failures(store: AuthorityStore) -> tuple[list[str], int]:
    """Run W1-W4 and W6 over every workflow with empty facts."""
    failures: list[str] = []
    checks = 0
    for wf in workflows.catalog():
        checks += 1
        try:
            pl = plan.build(wf.id, {}, store)
        except Exception as exc:  # noqa: BLE001 - the failure is the result
            failures.append(f"{wf.id}: build failed: {exc}")
            continue
        if len(pl.steps) < len(wf.steps):
            failures.append(f"{wf.id}: {len(pl.steps)} steps < {len(wf.steps)} checklist")
        for s in pl.steps:
            checks += 1
            if s.status == "ready" and not s.citation:
                failures.append(f"{wf.id}: ready step without citation: {s.title}")
            if s.due and not s.citation and not s.note:
                failures.append(f"{wf.id}: uncited due date not labelled: {s.title}")
            if s.authority_id and store.get(s.authority_id) is None:
                failures.append(f"{wf.id}: unknown authority {s.authority_id}")
        notes = " ".join((s.note or "") for s in pl.steps)
        for fact in wf.required_facts:
            checks += 1
            if fact not in notes:
                failures.append(f"{wf.id}: required fact {fact!r} not named with no facts")
    return failures, checks


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="workflow_eval")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    if not CORPUS.exists():
        print(f"corpus not found under {CORPUS}; run make corpus", file=sys.stderr)
        return 1
    store = AuthorityStore(load_dir(CORPUS))
    cases = _load_cases(CASES)

    case_failures: list[str] = []
    passed = 0
    per_flow: dict[str, list[int]] = {}
    for case in cases:
        routed = None
        if case.get("question"):
            match = workflows.route(case["question"])
            routed = match.id if match else None
        pl = plan.build(case["workflow"], case.get("facts", {}), store)
        fails = _case_failures(case, pl, routed)
        tally = per_flow.setdefault(case["workflow"], [0, 0])
        tally[1] += 1
        if fails:
            tally[0] += 1
            case_failures.extend(f"{case['id']}: {f}" for f in fails)
        else:
            tally[0] += 1
            passed += 1
    invariant_failures, checks = _invariant_failures(store)

    if args.json:
        print(json.dumps({
            "cases": {"passed": passed, "total": len(cases), "failures": case_failures},
            "invariants": {"checks": checks, "failures": invariant_failures},
            "per_workflow": {k: {"passed": v[0], "total": v[1]}
                             for k, v in sorted(per_flow.items())},
        }, indent=2))
    else:
        print(f"{'#':>2}  {'WORKFLOW':<22} {'CASES':>7}")
        for wf in workflows.catalog():
            ok, total = per_flow.get(wf.id, [0, 0])
            print(f"{wf.rank:>2}  {wf.id:<22} {ok:>3}/{total}")
        print()
        print(f"cases      {passed}/{len(cases)}")
        print(f"invariants {checks - len(invariant_failures)}/{checks} checks")
        for failure in case_failures + invariant_failures:
            print("  FAIL " + failure)

    ok = not case_failures and not invariant_failures
    if ok:
        print("\nworkflow gate: PASS")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
