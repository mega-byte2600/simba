#!/usr/bin/env python3
"""Fetch U.S. Code sections into an authority corpus.

    python3 scripts/fetch_usc.py --section 42/2000e --section 29/630
    python3 scripts/fetch_usc.py --defaults

Sections are merged by id into --out, so re-running is idempotent.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from simba.corpus import save_authorities  # noqa: E402
from simba.ingest import IngestError, build_usc_authority  # noqa: E402

# Threshold statutes that decide whether federal EEO and WARN duties attach.
DEFAULTS = [
    ("42", "2000e"),   # Title VII: 15 or more employees
    ("42", "12111"),   # ADA: 15 or more employees
    ("29", "630"),     # ADEA: 20 or more employees
    ("29", "2101"),    # WARN: 100 or more employees
]


def main() -> int:
    ap = argparse.ArgumentParser(description="Fetch U.S. Code sections into a corpus.")
    ap.add_argument("--section", action="append", default=[], metavar="TITLE/SEC",
                    help="e.g. 42/2000e (repeatable)")
    ap.add_argument("--out", default="data/authorities/federal.jsonl")
    ap.add_argument("--defaults", action="store_true", help="fetch the built-in threshold list")
    args = ap.parse_args()

    wanted = DEFAULTS if (args.defaults or not args.section) else [
        tuple(s.split("/", 1)) for s in args.section if "/" in s
    ]

    fetched, failed = [], []
    for title, section in wanted:
        try:
            a = build_usc_authority(int(title), section)
        except IngestError as exc:
            failed.append(str(exc))
            print(f"FAIL  {title} U.S.C. {section}: {exc}", file=sys.stderr)
            continue
        fetched.append(a)
        print(f"ok    {a.citation}  ({len(a.text)} chars)")

    if fetched:
        total = save_authorities(args.out, fetched)
        print(f"\nwrote {len(fetched)} fetched, {total} total -> {args.out}")
    if failed:
        print(f"{len(failed)} section(s) failed", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
