"""Authority corpus I/O.

The authority store is the product's source of truth; this module is its on-disk
form. One JSON object per line, validated on load so a bad jurisdiction or an
inverted effective window never reaches retrieval.

Format (one record per line):

    {"id": "ecfr-29-825-110", "citation": "29 C.F.R. § 825.110",
     "text": "...", "jurisdiction": "US", "authority_type": "regulation",
     "status": "in_force", "effective_from": null, "effective_to": null,
     "source_url": "https://www.ecfr.gov/...", "retrieved_at": "2026-12-05"}
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, fields
from pathlib import Path

from .authority import Authority, AuthorityStore

STATUSES = {"in_force", "withdrawn", "superseded", "proposed", "stayed"}
TYPES = {"statute", "regulation", "case", "guidance"}
JURISDICTION = re.compile(r"^US(-[A-Z]{2}){0,2}$")
FIELDS = tuple(f.name for f in fields(Authority))


def validate(a: Authority) -> list[str]:
    """Return a list of problems; an empty list means the record is usable."""
    problems: list[str] = []
    if not a.id.strip():
        problems.append("id is empty")
    if not a.citation.strip():
        problems.append("citation is empty")
    if not a.text.strip():
        problems.append("text is empty")
    if not JURISDICTION.match(a.jurisdiction):
        problems.append(f"bad jurisdiction {a.jurisdiction!r} (expected US, US-XX, or US-XX-YYY)")
    if a.status not in STATUSES:
        problems.append(f"bad status {a.status!r}")
    if a.authority_type not in TYPES:
        problems.append(f"bad authority_type {a.authority_type!r}")
    if a.effective_from and a.effective_to and a.effective_from > a.effective_to:
        problems.append("effective_from is after effective_to")
    return problems


def _record(obj: dict, where: str) -> Authority:
    unknown = set(obj) - set(FIELDS)
    if unknown:
        raise ValueError(f"{where}: unknown field(s) {sorted(unknown)}")
    missing = {"id", "citation", "text", "jurisdiction"} - set(obj)
    if missing:
        raise ValueError(f"{where}: missing field(s) {sorted(missing)}")
    # Coerce types rather than trusting the file.
    return Authority(
        id=str(obj["id"]),
        citation=str(obj["citation"]),
        text=str(obj["text"]),
        jurisdiction=str(obj["jurisdiction"]),
        authority_type=str(obj.get("authority_type", "statute")),
        status=str(obj.get("status", "in_force")),
        effective_from=obj.get("effective_from"),
        effective_to=obj.get("effective_to"),
        source_url=obj.get("source_url"),
        supersedes_id=obj.get("supersedes_id"),
        retrieved_at=obj.get("retrieved_at"),
    )


def load_authorities(path: str | Path, strict: bool = True) -> list[Authority]:
    """Load a JSONL (or JSON array) corpus. Raises ValueError on invalid records."""
    p = Path(path)
    raw = p.read_text(encoding="utf-8")
    stripped = raw.lstrip()
    items: list[tuple[dict, str]] = []
    if stripped.startswith("["):
        try:
            for i, obj in enumerate(json.loads(raw)):
                items.append((obj, f"{p}[{i}]"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{p}: invalid JSON: {exc}") from exc
    else:
        for lineno, line in enumerate(raw.splitlines(), 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            try:
                items.append((json.loads(line), f"{p}:{lineno}"))
            except json.JSONDecodeError as exc:
                raise ValueError(f"{p}:{lineno}: invalid JSON: {exc}") from exc

    out: list[Authority] = []
    seen: dict[str, str] = {}
    for obj, where in items:
        a = _record(obj, where)
        problems = validate(a)
        if problems:
            msg = f"{where}: " + "; ".join(problems)
            if strict:
                raise ValueError(msg)
            continue
        if a.id in seen:
            raise ValueError(f"{where}: duplicate id {a.id!r} (first at {seen[a.id]})")
        seen[a.id] = where
        out.append(a)
    return out


def save_authorities(path: str | Path, authorities: list[Authority]) -> int:
    """Merge by id and write JSONL. Returns the number of records written."""
    p = Path(path)
    merged: dict[str, Authority] = {}
    if p.exists():
        for a in load_authorities(p, strict=False):
            merged[a.id] = a
    for a in authorities:
        problems = validate(a)
        if problems:
            raise ValueError(f"{a.id}: " + "; ".join(problems))
        merged[a.id] = a
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as fh:
        for key in sorted(merged):
            fh.write(json.dumps(asdict(merged[key]), ensure_ascii=False, sort_keys=True) + "\n")
    tmp.replace(p)
    return len(merged)


def store_from_file(path: str | Path, strict: bool = True) -> AuthorityStore:
    return AuthorityStore(load_authorities(path, strict=strict))


def load_dir(directory: str | Path, pattern: str = "*.jsonl",
             strict: bool = True) -> list[Authority]:
    """Load every corpus file in a directory, refusing duplicate ids across files."""
    paths = sorted(Path(directory).glob(pattern))
    out: list[Authority] = []
    seen: dict[str, Path] = {}
    for p in paths:
        for a in load_authorities(p, strict=strict):
            if a.id in seen:
                raise ValueError(f"duplicate id {a.id!r}: {seen[a.id]} and {p}")
            seen[a.id] = p
            out.append(a)
    return out


def store_from_dir(directory: str | Path, strict: bool = True) -> AuthorityStore:
    return AuthorityStore(load_dir(directory, strict=strict))
