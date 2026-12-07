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
from collections import Counter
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
    "sick": {"serious", "health", "illness"},
    "layoff": {"layoff", "layoffs", "termination", "employment loss"},
    "laying": {"layoff", "layoffs", "plant", "closing", "mass layoff"},
    "layoffs": {"layoff", "plant", "closing", "mass layoff"},
    "notice": {"notice", "notification", "notify"},
}

RULE_MARKERS = ("must", "may not", "may ", "is entitled", "are entitled", "requires",
                "is required", "shall", "is prohibited", "is limited to", "allows")
EXAMPLE_MARKERS = ("for example", "e.g.", "for instance", "suppose", "illustrat",
                   "hypothetical", "such as")
# Subordinate clauses carve out, defer, or condition the rule; they are rarely the answer.
SUBORDINATE_MARKERS = ("provided, however", "provided that", "notwithstanding",
                       "shall be deemed", "except as", "before the conclusion",
                       "does not apply", "shall not be required")
DURATION_Q = re.compile(r"\bhow (long|many (months?|weeks?|days?|hours?|years?))\b", re.I)
TIME_EXPR = re.compile(r"\b\d[\d,.]*\s*(months?|weeks?|days?|hours?|years?|workdays?)\b", re.I)
ENUMERATOR = re.compile(r"\s+(?=\(\d+[a-z]?\)\s)")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z(\u00a7])")
MAX_QUOTE = 420

# A named state is a scoping instruction, not a keyword. "In California" should
# outrank a federal provision that happens to share vocabulary.
STATE_NAMES = {
    "US-AL": {"alabama"}, "US-AK": {"alaska"}, "US-AZ": {"arizona"},
    "US-CA": {"california"}, "US-CO": {"colorado"}, "US-CT": {"connecticut"},
    "US-DE": {"delaware"}, "US-DC": {"district of columbia", "washington dc"},
    "US-FL": {"florida"}, "US-GA": {"georgia"}, "US-HI": {"hawaii"},
    "US-IL": {"illinois"}, "US-IN": {"indiana"}, "US-MA": {"massachusetts"},
    "US-MD": {"maryland"}, "US-MI": {"michigan"}, "US-MN": {"minnesota"},
    "US-MO": {"missouri"}, "US-NJ": {"new jersey"}, "US-NV": {"nevada"},
    "US-NY": {"new york"}, "US-NC": {"north carolina"}, "US-OH": {"ohio"},
    "US-OR": {"oregon"}, "US-PA": {"pennsylvania"}, "US-SC": {"south carolina"},
    "US-TN": {"tennessee"}, "US-TX": {"texas"}, "US-VA": {"virginia"},
    "US-WA": {"washington"}, "US-WI": {"wisconsin"},
}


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


# Nouns that appear in every provision. Matching them says nothing about which
# provision answers the question, and they were letting a long FMLA sentence
# outscore the harassment rule on a harassment question.
GENERIC = {
    "employ", "employer", "employers", "employee", "employees", "employed",
    "employment", "person", "persons", "act", "section", "sections", "means",
    "term", "terms", "subchapter", "chapter", "provide", "provides", "provided",
    "require", "requires", "required", "must", "may", "shall", "can", "also",
}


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


def _match(term: str, tokens: set[str]) -> float:
    """Exact match, or a crude stem match (>=6 chars share a prefix)."""
    if term in tokens:
        return 1.0
    if len(term) >= 6 and any(t.startswith(term[:6]) or term.startswith(t[:6])
                              for t in tokens if len(t) >= 6):
        return 0.6
    return 0.0


def _idf(segment_tokens: list[set[str]]) -> dict[str, float]:
    n = len(segment_tokens)
    df = Counter()
    for toks in segment_tokens:
        for term in toks:
            df[term] += 1
    # Common legal boilerplate ("require", "employer") must not outrank the topic.
    return {term: math.log(1 + n / (1 + count)) for term, count in df.items()}


def _score(sentence: str, terms: set[str], duration_unit: str | None,
           idf: dict[str, float]) -> float:
    toks = set(tokenize(sentence))
    matched = 0.0
    for term in terms:
        weight = _match(term, toks)
        if weight:
            # Generic legal nouns still count, but a fifth as much: they appear in
            # every provision and were outranking the topic.
            matched += weight * idf.get(term, 1.0) * (0.2 if term in GENERIC else 1.0)
    if matched == 0:
        return -1.0
    low = sentence.lower()
    score = matched
    if any(m in low for m in RULE_MARKERS):
        score += 0.75
    if any(m in low for m in EXAMPLE_MARKERS):
        score -= 2.0
    subordinate = sum(1 for m in SUBORDINATE_MARKERS if m in low)
    if subordinate:
        score -= min(4.5, 1.5 * subordinate)
    if sentence.rstrip().endswith(":"):
        score -= 1.0                      # a lead-in, not a rule
    if sentence.startswith("\u00a7"):
        score -= 0.5                      # section heading
    score += _duration_bonus(sentence, duration_unit)
    score -= max(0.0, len(sentence) - MAX_QUOTE) / 400.0
    return score


def _named_state_bonus(question: str, authority: Authority) -> float:
    names = STATE_NAMES.get(authority.jurisdiction)
    if not names:
        return 0.0
    q = " " + question.lower() + " "
    return 2.5 if any(n in q for n in names) else 0.0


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
        per_doc = [(a, _sentences(a.text)) for a in evidence]
        idf = _idf([set(tokenize(s)) for _, segs in per_doc for s in segs])

        best: tuple[float, Authority, str] | None = None
        for a, segments in per_doc:
            state_bonus = _named_state_bonus(question, a)
            for i, s in enumerate(segments):
                score = _score(s, terms, unit, idf) + state_bonus
                if i == 0 and state_bonus:
                    # A named state makes the section's lead sentence the operative rule;
                    # later sentences are carve-outs and exceptions.
                    score += 2.0
                if best is None or score > best[0]:
                    best = (score, a, s)
        if best is None or best[0] < 0:
            a = evidence[0]
            segments = _sentences(a.text) or [a.text]
            return Draft(f"Under {a.citation}: {segments[0]}", segments[0],
                         [(a.citation, segments[0])], "low")
        score, authority, span = best
        answer = f"Under {authority.citation}: {span}"
        confidence = "high" if score >= 3.0 else "medium"
        return Draft(answer, span, [(authority.citation, span)], confidence)
