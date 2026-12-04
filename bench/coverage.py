"""Coverage report for the ELAB seed set: where the benchmark is thin."""
from __future__ import annotations

from collections import Counter
from pathlib import Path

from .run import load_items

OUT = Path(__file__).parent / "results"


def main() -> int:
    items = load_items()
    families = Counter(i.family for i in items)
    difficulty = Counter(i.difficulty for i in items)
    review = Counter(i.review_status for i in items)
    states: Counter[str] = Counter()
    for i in items:
        for s in i.smb.states:
            states[s] += 1
    tiers = Counter(i.gold.action.tier for i in items if i.gold.action)
    thresholds = sum(1 for i in items if i.id.startswith("A-THRESH"))
    refusals = sum(1 for i in items if i.gold.refuse)
    cites = sum(len(i.gold.citations) for i in items)

    lines = [
        "# ELAB coverage",
        "",
        f"- items: {len(items)}",
        f"- citations: {cites}",
        f"- threshold items: {thresholds}",
        f"- refusal items: {refusals}",
        f"- reviewed/gold: {review.get('gold', 0)}",
        "",
        "## By family",
        "",
    ]
    lines += [f"- {k}: {v}" for k, v in sorted(families.items())]
    lines += ["", "## By difficulty", ""]
    lines += [f"- {k}: {v}" for k, v in sorted(difficulty.items())]
    lines += ["", "## By state (an item can cover several)", ""]
    lines += [f"- {k}: {v}" for k, v in states.most_common()]
    lines += ["", "## Action tiers", ""]
    lines += [f"- tier {k}: {v}" for k, v in sorted(tiers.items())]
    lines += ["", "## Review status", ""]
    lines += [f"- {k}: {v}" for k, v in sorted(review.items())]

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "coverage.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
