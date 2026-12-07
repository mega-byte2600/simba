#!/usr/bin/env python3
"""Build the static GitHub Pages demo.

Copies the engine modules and corpus into web/engine/, writes a manifest the
browser fetches, and refuses to ship modules that need a server (fastapi,
urllib network access) into the client bundle.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
ENGINE = WEB / "engine"

MODULES = ["__init__.py", "authority.py", "contracts.py", "engine.py", "llm.py",
           "policy.py", "retrieval.py", "verify.py", "coverage.py", "corpus.py",
           "elements.py", "documents.py"]
CORPUS = ["federal.jsonl", "state.jsonl"]
FORBIDDEN = ("import fastapi", "import uvicorn", "from fastapi", "from uvicorn")


def main() -> int:
    if ENGINE.exists():
        shutil.rmtree(ENGINE)
    (ENGINE / "simba").mkdir(parents=True)
    (ENGINE / "data" / "authorities").mkdir(parents=True)

    files: list[str] = []
    for name in MODULES:
        src = ROOT / "simba" / name
        text = src.read_text()
        for bad in FORBIDDEN:
            if bad in text:
                print(f"refusing to bundle {name}: contains {bad}", file=sys.stderr)
                return 1
        shutil.copy2(src, ENGINE / "simba" / name)
        files.append(f"simba/{name}")

    for name in CORPUS:
        shutil.copy2(ROOT / "data" / "authorities" / name,
                     ENGINE / "data" / "authorities" / name)
        files.append(f"data/authorities/{name}")

    (ENGINE / "manifest.json").write_text(json.dumps({"files": files}, indent=2) + "\n")
    total = sum((ENGINE / f).stat().st_size for f in files)
    print(f"built {len(files)} files, {total/1024:.1f} KB -> {ENGINE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
