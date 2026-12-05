"""Composer interface plus a deterministic baseline.

A model plugs in behind Composer. The extractive composer exists so the engine
can be tested end-to-end without a provider, and so the verifier can be trusted
independently of model quality.

The baseline is deliberately conservative: it quotes one span from one
authority, verbatim. It cannot invent law. Its job is to pick the *right* span,
which is a retrieval-and-selection problem, not a generation problem.
"""
from __future__ import annotations

import math
import re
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


# Words the question uses that the statute may not. Small and domain-specific on
# purpose: an unbounded thesaurus makes retrieval look better than it is.
SYNONYMS = {
    "work": {"employ", "employed", "employee", "employment"},
    "worked": {"employ", "employed", "employment"},
    "working": {"employ", "employed", "employment"},
    "job": {"employ", "employment", "position"},
    "pay": {"wage", "wages", "compensation", "paid", "salary"},
    "paid": {"wage", "wages", "compensation", "pay"},
    "fire": {"terminate", "terminated", "discharge", "discharged"},
    "fired": {"terminate", "terminated", "discharge", "discharged"},
    "quit": {"resign", "resignation", "discharge"},
    "boss": {"employer", "supervisor"},
    "time off": {"leave", "absence"},
    "sick": {"serious", "health", "illness"},
}

RULE_MARKERS = ("must", "may not", "may ", "is entitled", "are entitled", "requires",
                "is required", "shall", "is prohibited", "is limited to", "allows")
EXAMPLE_MARKERS = ("for example", "e.g.", "for instance", "suppose", "illustrat",
                   "hypothetical", "such as")
DURATION_Q = re.compile(r"\bhow (long|many (months?|weeks?|days?|hours?|years?))\b", re.I)
TIME_EXPR = re.compile(r"\b\d[\d,.]*\s*(months?|weeks?|days?|hours?|years?|workdays?)\b", re.I)
ENUMERATOR = re.compile(r"\s+(?=\(\d+[a-z]?\)\s)")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z(\u00a7])")
MAX_QUOTE = 420


def _sentences(text: str) -> list[str]:
    """Legal-text sentence splitter: respects numbered enumerators and semicolons."""
    out: list[str] = []
    for line in ENUMERATOR.sub("\n", text.replace("\r", " ")).split("\n"):
        for part in SENTENCE_END.split(line):
            part = part.strip()
            if not part:
                continue
            if len(part) > MAX_QUOTE * 2:      # a list joined by semicolons
                out.extend(p.strip() for p in re.split(r";\s+", part) if p.strip())
            else:
                out.append(part)
    return out


def _terms(question: str) -> set[str]:
    q = set(tokenize(question))
    for term in list(q):
        q |= SYNONYMS.get(term, set())
    return q


def _duration_unit(question: str) -> str | None:
    """'how long' asks for tenure; 'how many hours' asks for hours specifically."""
    m = DURATION_Q.search(question)
    if not m:
        return None
    if m.group(2):
        return m.group(2).lower()
    return "long"


def _duration_bonus(sentence: str, unit: str | None) -> float:
    if unit is None:
        return 0.0
    units = {u.lower() for u in TIME_EXPR.findall(sentence)}
    if not units:
        return 0.0
    if unit == "long":
        tenure = {"month", "months", "year", "years", "week", "weeks", "day", "days"}
        return 1.5 if units & tenure else 0.5
    return 1.5 if any(u.rstrip("s") == unit.rstrip("s") for u in units) else 0.0


def _score(sentence: str, terms: set[str], duration_unit: str | None) -> float:
    toks = set(tokenize(sentence))
    overlap = len(terms & toks)
    if overlap == 0:
        return -1.0
    low = sentence.lower()
    score = float(overlap)
    if any(m in low for m in RULE_MARKERS):
        score += 0.75
    if any(m in low for m in EXAMPLE_MARKERS):
        score -= 2.0
    if sentence.rstrip().endswith(":"):
        score -= 1.0                      # a lead-in, not a rule
    if sentence.startswith("\u00a7"):
        score -= 0.5                      # section heading
    score += _duration_bonus(sentence, duration_unit)
    score -= max(0.0, len(sentence) - MAX_QUOTE) / 400.0
    return score


class ExtractiveComposer:
    """Picks the most query-relevant span and quotes it verbatim.

    Honest by construction: it cannot invent a citation, and its quote always
    comes from the retrieved text.
    """

    def compose(self, question: str, evidence: list[Authority], facts: dict) -> Draft:
        if not evidence:
            return Draft("I could not find authority for this question.", "", [], "low")
        terms = _terms(question)
        unit = _duration_unit(question)
        best: tuple[float, Authority, str] | None = None
        for a in evidence:
            for s in _sentences(a.text):
                score = _score(s, terms, unit)
                if best is None or score > best[0]:
                    best = (score, a, s)
        if best is None or best[0] < 0:
            a = evidence[0]
            span = _sentences(a.text)[0] if _sentences(a.text) else a.text
            return Draft(f"Under {a.citation}: {span}", span, [(a.citation, span)], "low")
        score, authority, span = best
        answer = f"Under {authority.citation}: {span}"
        confidence = "high" if score >= 3 else "medium"
        return Draft(answer, span, [(authority.citation, span)], confidence)
