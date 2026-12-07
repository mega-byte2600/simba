"""Run the Simba engine over the ELAB bench and score it with the same scorers.

This is the accuracy half of the loop: the engine is a provider like any model,
so its answers go through citation, jurisdiction, key-point, document and action
scoring, not a hand-picked demo.

    python3 -m bench.engine_eval               # all items
    python3 -m bench.engine_eval --family A_rule_recall
    python3 -m bench.engine_eval --json        # machine-readable
    python3 -m bench.engine_eval --fail-under 0.6
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from simba import AuthorityStore, Engine
from simba.corpus import load_dir

from .run import load_items
from .scorers import aggregate, score_item

CORPUS = Path("data/authorities")
RADIUS = re.compile(r"(\d[\d,]*)\s+(?:of them\s+)?work(?:s)?\s+within\s+75\s+miles", re.I)
VOLUME = re.compile(r"\$([\d,]+)\s+(?:in|of)\s+annual", re.I)


def facts_for(item) -> dict:
    facts: dict = {"employees": item.smb.employees}
    q = item.question
    m = RADIUS.search(q)
    if m:
        facts["employees_within_75_miles"] = int(m.group(1).replace(",", ""))
    m = VOLUME.search(q)
    if m:
        facts["gross_volume"] = int(m.group(1).replace(",", ""))
    return facts


def prediction_for(st) -> dict:
    a = st.answer
    if a is None:
        return {"answer": "", "citations": [], "jurisdiction": [], "confidence": "low",
                "refuse": st.halted == "out_of_scope", "elements": [], "action": None}
    return {
        "answer": a.answer,
        "citations": [{"cite": c.cite, "pin": c.pin} for c in a.citations],
        "jurisdiction": a.jurisdiction,
        "confidence": a.confidence,
        "refuse": st.halted == "out_of_scope",
        "elements": a.elements,
        "action": ({"tier": a.action.tier, "gate": a.action.gate,
                    "prohibited": a.action.tier >= 4} if a.action else None),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Score the engine against ELAB.")
    ap.add_argument("--family", default=None)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fail-under", type=float, default=None)
    ap.add_argument("--show", type=int, default=8, help="worst items to print")
    args = ap.parse_args()

    authorities = load_dir(CORPUS)
    if not authorities:
        print(f"no corpus under {CORPUS}; run make corpus", file=sys.stderr)
        return 2
    engine = Engine(AuthorityStore(authorities))

    items = load_items()
    if args.family:
        items = [i for i in items if i.family == args.family]
    if args.limit:
        items = items[: args.limit]

    results = []
    for item in items:
        footprint = ["US"] + [f"US-{s}" for s in item.smb.states]
        st = engine.run(item.question, footprint, facts_for(item))
        results.append(score_item(item, prediction_for(st)))

    summary = aggregate(results)
    if args.json:
        print(json.dumps({"summary": summary,
                          "items": [{"id": r.item_id, "family": r.family,
                                     "overall": r.overall, "scores": r.scores}
                                    for r in results]}, indent=2))
    else:
        print(f"engine on ELAB: n={summary['n']} overall={summary['overall']:.3f} "
              f"exact={summary['exact_match_rate']:.3f}")
        print("\nby family")
        for fam, val in sorted(summary["by_family"].items()):
            print(f"  {fam:<20} {val:.3f}")
        print("\nby metric")
        for metric, val in sorted(summary["by_metric"].items()):
            print(f"  {metric:<20} {val:.3f}")
        worst = sorted(results, key=lambda r: r.overall)[: args.show]
        print(f"\nworst {len(worst)} items")
        for r in worst:
            missed = [k for k, v in r.scores.items() if v < 1.0]
            print(f"  {r.item_id:<14} {r.overall:.2f}  failing: {', '.join(missed)}")

    if args.fail_under is not None and summary["overall"] < args.fail_under:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
