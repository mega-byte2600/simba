#!/usr/bin/env python3
"""Fetch eCFR sections into an authority corpus.

    python3 scripts/fetch_ecfr.py --section 825.110 --section 825.104
    python3 scripts/fetch_ecfr.py --section 541.100 --out data/authorities/federal.jsonl

Sections are merged by id into --out, so re-running is idempotent. Failures are
reported per section and the exit code is 1 if any section failed.
"""
from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from simba.corpus import save_authorities  # noqa: E402
from simba.ingest import IngestError, build_authority  # noqa: E402

# Federal regulations that carry the thresholds and duties SMBs hit first.
DEFAULTS = [
    ("29", "825.100"),   # FMLA overview
    ("29", "825.104"),   # covered employer (50 employees / 75 miles)
    ("29", "825.110"),   # eligible employee
    ("29", "825.200"),   # 12 workweeks
    ("29", "825.300"),   # employer notice
    ("29", "825.305"),   # medical certification
    ("29", "541.100"),   # FLSA white-collar exemption
    ("29", "541.600"),   # salary level
    ("29", "1625.2"),    # ADEA: age cannot be a basis
    ("29", "1604.11"),   # Title VII: sexual harassment
]


def main() -> int:
    ap = argparse.ArgumentParser(description="Fetch eCFR sections into a corpus.")
    ap.add_argument("--section", action="append", default=[], metavar="SEC",
                    help="section number, e.g. 825.110 (repeatable)")
    ap.add_argument("--title", default="29", help="CFR title (default 29, Labor)")
    ap.add_argument("--as-of", default=date.today().isoformat(),
                    help="eCFR point-in-time date (default today)")
    ap.add_argument("--out", default="data/authorities/federal.jsonl")
    ap.add_argument("--defaults", action="store_true",
                    help="fetch the built-in SMB seed list (ignores --section)")
    args = ap.parse_args()

    wanted: list[tuple[str, str]] = []
    if args.defaults or not args.section:
        wanted = DEFAULTS
    else:
        wanted = [(args.title, s) for s in args.section]

    fetched, failed = [], []
    for title, section in wanted:
        try:
            a = build_authority(int(title), section, args.as_of)
        except IngestError as exc:
            failed.append(str(exc))
            print(f"FAIL  {title} CFR {section}: {exc}", file=sys.stderr)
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
