"""Composer interface plus a deterministic baseline.

A model plugs in behind Composer. The extractive composer exists so the engine
can be tested end-to-end without a provider, and so the verifier can be trusted
independently of model quality.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from .authority import Authority
from .retrieval import tokenize


@dataclass(frozen=True)
class Draft:
    answer: str
    rule: str
    cited: list[tuple[str, str | None]]   # (citation string, verbatim quote)
    confidence: str = "medium"


class Composer(Protocol):
    def compose(self, question: str, evidence: list[Authority], facts: dict) -> Draft: ...


def _sentences(text: str) -> list[str]:
    out, buf = [], ""
    for ch in text.replace("\n", " "):
        buf += ch
        if ch in ".!?" and len(buf.strip()) > 30:
            out.append(buf.strip())
            buf = ""
    if buf.strip():
        out.append(buf.strip())
    return out


class ExtractiveComposer:
    """Picks the most query-relevant sentence and quotes it verbatim.

    Honest by construction: it cannot invent a citation, and its quote always
    comes from the retrieved text.
    """

    def compose(self, question: str, evidence: list[Authority], facts: dict) -> Draft:
        if not evidence:
            return Draft("I could not find authority for this question.", "", [], "low")
        q = set(tokenize(question))
        first = _sentences(evidence[0].text) or [evidence[0].text]
        best_auth, best_sent, best_score = evidence[0], first[0], -1
        for a in evidence:
            for s in (_sentences(a.text) or [a.text]):
                score = len(q & set(tokenize(s)))
                if score > best_score:
                    best_auth, best_sent, best_score = a, s, score
        answer = f"Under {best_auth.citation}: {best_sent}"
        return Draft(answer, best_sent, [(best_auth.citation, best_sent)], "medium")
