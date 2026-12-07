"""Authority store with versioning, status, and hard jurisdiction/date filters.

This is the piece a generic RAG stack gets wrong: an authority is not a chunk.
It has a citation, a status (in force / withdrawn / superseded), an effective
window, and a jurisdiction. Retrieval filters on those before ranking.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Iterable


@dataclass(frozen=True)
class Authority:
    id: str
    citation: str
    text: str
    jurisdiction: str            # "US", "US-CA", "US-NY-NYC"
    authority_type: str = "statute"   # statute | regulation | case | guidance
    status: str = "in_force"     # in_force | withdrawn | superseded | proposed | stayed
    effective_from: str | None = None
    effective_to: str | None = None
    source_url: str | None = None
    supersedes_id: str | None = None
    retrieved_at: str | None = None   # when this copy was fetched (audit, not law date)


def _in_window(a: Authority, as_of: str) -> bool:
    if a.effective_from and a.effective_from > as_of:
        return False
    if a.effective_to and a.effective_to < as_of:
        return False
    return True


class AuthorityStore:
    def __init__(self, authorities: Iterable[Authority] = ()) -> None:
        self._by_id: dict[str, Authority] = {}
        for a in authorities:
            self.add(a)

    def add(self, a: Authority) -> None:
        self._by_id[a.id] = a

    def get(self, authority_id: str) -> Authority | None:
        return self._by_id.get(authority_id)

    def all(self) -> list[Authority]:
        return list(self._by_id.values())

    def eligible(self, footprint: list[str], as_of: str = "") -> list[Authority]:
        """Authorities applicable to a footprint on a date.

        Jurisdiction matching is prefix-based: footprint "US-CA" sees "US" and
        "US-CA"; it never sees "US-NY". A federal-only footprint ("US") sees
        federal authority only. This is the hard filter that stops a Nevada
        answer being generated from California text.
        """
        as_of = as_of or date.today().isoformat()
        out = []
        for a in self._by_id.values():
            if a.status != "in_force":
                continue
            if not _in_window(a, as_of):
                continue
            if any(a.jurisdiction == f or f.startswith(a.jurisdiction + "-")
                   for f in footprint):
                out.append(a)
        return out
