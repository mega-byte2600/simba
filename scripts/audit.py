#!/usr/bin/env python3
"""Fail if the worktree contains credential-like strings. No secrets printed."""
import pathlib
import re
import sys

PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"Bearer\s+[A-Za-z0-9._\-]{30,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"(?i)(api[_-]?key|secret|password)\s*[:=]\s*['\"][^'\"]{16,}['\"]"),
]
SKIP_SUFFIXES = {".pyc", ".png", ".jpg", ".jpeg", ".gif", ".gz", ".zip", ".pdf", ".woff", ".woff2"}
SKIP_DIRS = {".git", "__pycache__", ".venv", "node_modules", ".cache"}


def main() -> int:
    hits: list[str] = []
    for p in pathlib.Path(".").rglob("*"):
        if any(part in SKIP_DIRS for part in p.parts) or not p.is_file():
            continue
        if p.suffix.lower() in SKIP_SUFFIXES:
            continue
        try:
            text = p.read_text(errors="ignore")
        except OSError:
            continue
        for i, line in enumerate(text.splitlines(), 1):
            if any(pat.search(line) for pat in PATTERNS):
                hits.append(f"{p}:{i}")
    print(f"credential-like strings: {len(hits)}")
    for h in hits[:20]:
        print(" ", h)
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
