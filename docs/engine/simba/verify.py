"""Deterministic citation verification.

Rules:
  1. A citation must resolve to an authority that is eligible for the footprint
     and in force on the as-of date.
  2. A quoted span must appear verbatim (whitespace/case/punctuation-insensitive)
     in that authority's text.
  3. Unverified citations are dropped, never emitted.
"""
from __future__ import annotations

import re
import unicodedata

from .authority import Authority, AuthorityStore
from .contracts import Answer, Citation

_DASH = dict.fromkeys(map(ord, "–—−"), "-")
_QUOTE = {ord("“"): '"', ord("”"): '"', ord("‘"): "'", ord("’"): "'"}


def norm(text: str) -> str:
    t = unicodedata.normalize("NFKD", (text or "").translate(_DASH).translate(_QUOTE))
    t = t.lower().replace("§", " sec ")
    t = re.sub(r"u\.s\.c\.?", " usc ", t)
    t = re.sub(r"c\.f\.r\.?", " cfr ", t)
    t = re.sub(r"[^a-z0-9]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def compact(cite: str) -> str:
    t = norm(cite)
    t = re.sub(r"\b(sec|section|sections)\b", " ", t)
    return re.sub(r"\s+", "", t)


_ALIASES = [(r"\bcal\b", "california"), (r"\blab\b", "labor"), (r"\bbus\b", "business"),
            (r"\bprof\b", "professions"), (r"\bgov\b", "government"), (r"\btex\b", "texas"),
            (r"\bn\s*y\b", "new york"), (r"\bn\s*j\b", "new jersey")]


def _norm_cite(cite: str) -> str:
    t = norm(cite)
    for pat, rep in _ALIASES:
        t = re.sub(pat, rep, t)
    return compact(t)


def resolve(cite: str, store: AuthorityStore, footprint: list[str], as_of: str) -> Authority | None:
    target = _norm_cite(cite)
    if not target:
        return None
    for a in store.eligible(footprint, as_of):
        cand = _norm_cite(a.citation)
        if target == cand or target.startswith(cand) or cand.startswith(target):
            return a
        tn, cn = re.findall(r"\d+", target), re.findall(r"\d+", cand)
        if cn and tn[: len(cn)] == cn:
            return a
    return None


def quote_present(quote: str, authority: Authority) -> bool:
    q = norm(quote)
    return bool(q) and q in norm(authority.text)


_MARKER = re.compile(r"\(([a-z])\)|\((\d+)\)|\(([ivxlc]+)\)")


def precise_citation(cite: str, quote: str | None, authority: Authority) -> str:
    """Append the enclosing subsection markers to a section-level citation.

    A quote taken from 825.110(a)(3) should be cited as 825.110(a)(3), not
    825.110. Markers are read from the text before the quote, so the label
    always matches the sentence actually quoted. Returns the input unchanged
    when the quote cannot be located or the citation already has a subsection.
    """
    if not quote or "(" in cite:
        return cite
    idx = authority.text.find(quote.strip())
    if idx < 0:
        return cite
    letter = number = roman = None
    for m in _MARKER.finditer(authority.text[:idx]):
        if m.group(1):
            letter, number, roman = m.group(1), None, None
        elif m.group(2):
            number, roman = m.group(2), None
        elif m.group(3):
            roman = m.group(3)
    if not letter:
        return cite
    suffix = f"({letter})"
    if number:
        suffix += f"({number})"
    if roman:
        suffix += f"({roman})"
    return cite + suffix


def verify_answer(answer: Answer, store: AuthorityStore, footprint: list[str], as_of: str) -> Answer:
    kept: list[Citation] = []
    for c in answer.citations:
        auth = resolve(c.cite, store, footprint, as_of)
        if auth is None:
            kept.append(Citation(c.cite, c.authority_id, c.pin, c.quote, False, "unresolved"))
            continue
        if c.quote and not quote_present(c.quote, auth):
            kept.append(Citation(c.cite, auth.id, c.pin, c.quote, False, "quote_not_in_source"))
            continue
        kept.append(Citation(precise_citation(c.cite, c.quote, auth), auth.id,
                             c.pin, c.quote, True, None))
    verified = [c for c in kept if c.verified]
    dropped = [c for c in kept if not c.verified]
    conf = answer.confidence
    if not verified:
        conf = "low"
    elif dropped:
        conf = "medium" if conf == "high" else conf
    return Answer(
        answer=answer.answer, rule=answer.rule, citations=verified,
        jurisdiction=answer.jurisdiction, confidence=conf,
        assumptions=answer.assumptions, elements=answer.elements,
        escalate=answer.escalate,
        authorities_as_of=answer.authorities_as_of, action=answer.action,
    )
