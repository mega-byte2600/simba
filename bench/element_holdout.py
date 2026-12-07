"""Score element mapping on held-out fact patterns.

The set is split before tuning: `dev` may be used to fix the matcher, `final` is
run once and reported as-is.

    python3 -m bench.element_holdout --split dev
    python3 -m bench.element_holdout --split final
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from simba.elements import analyze

PATH = Path(__file__).parent / "heldout_elements.jsonl"


def load(split: str | None = None) -> list[dict]:
    rows = [json.loads(line) for line in PATH.read_text().splitlines() if line.strip()]
    return [r for r in rows if split in (None, "all") or r["split"] == split]


def run(rows: list[dict]) -> dict:
    detected = correct = total = 0
    misses = []
    for row in rows:
        analysis = analyze(row["question"])
        got = {e.name: e.status for e in analysis.elements} if analysis else {}
        if analysis is not None and analysis.claim == row["claim"]:
            detected += 1
        for want in row["elements"]:
            total += 1
            have = got.get(want["name"], "missing")
            if have == want["status"]:
                correct += 1
            else:
                misses.append((row["id"], want["name"], want["status"], have))
    return {"n": len(rows), "claim": detected, "correct": correct, "total": total,
            "rate": correct / total if total else 0.0, "misses": misses}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["dev", "final", "all"], default="dev")
    args = ap.parse_args()
    rows = load(args.split)
    result = run(rows)

    print(f"{'item':<5} {'element':<36} {'expected':<10} {'got':<10}")
    print("-" * 70)
    for item, name, want, have in result["misses"]:
        print(f"{item:<5} {name:<36} {want:<10} {have:<10}")
    print(f"\n{args.split}: {result['n']} items · claim correct {result['claim']}/{result['n']} · "
          f"elements {result['correct']}/{result['total']} ({result['rate']:.0%})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
