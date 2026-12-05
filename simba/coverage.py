"""Deterministic coverage checks: does the law apply to this employer at all?

This is the first question an SMB asks, and it is a threshold question, not a
semantic one. The model should not be guessing at it. Each rule names the fact
it needs, the statutory line, and the exact quoted sentence from the corpus that
states the line. If a fact is missing the answer is "unclear", never a guess.
"""
from __future__ import annotations

from dataclasses import dataclass

from .authority import AuthorityStore
from .contracts import Citation


@dataclass(frozen=True)
class CoverageRule:
    id: str
    law: str
    citation: str
    authority_id: str           # must exist in the corpus for the rule to run
    quote: str                  # verbatim from that authority
    threshold: int
    fact: str                   # fact key holding the count that decides it
    fallback_fact: str | None   # used as an upper bound when fact is missing
    unit: str
    keywords: tuple[str, ...]


FMLA_QUOTE = (
    "An employer covered by FMLA is any person engaged in commerce or in any "
    "industry or activity affecting commerce, who employs 50 or more employees "
    "for each working day during each of 20 or more calendar workweeks in the "
    "current or preceding calendar year."
)

RULES: tuple[CoverageRule, ...] = (
    CoverageRule(
        id="fmla-employer-coverage",
        law="FMLA",
        citation="29 C.F.R. § 825.104",
        authority_id="ecfr-29-825-104",
        quote=FMLA_QUOTE,
        threshold=50,
        fact="employees_within_75_miles",
        fallback_fact="employees",
        unit="employees within 75 miles of the worksite",
        keywords=("fmla", "family and medical leave", "family medical leave"),
    ),
)


@dataclass(frozen=True)
class Finding:
    law: str
    status: str                 # covered | not_covered | unknown
    sentence: str
    citation: str | None = None
    quote: str | None = None
    authority_id: str | None = None

    def as_citation(self) -> Citation | None:
        if not (self.citation and self.quote):
            return None
        return Citation(self.citation, self.authority_id, None, self.quote)

    def to_dict(self) -> dict:
        return {"law": self.law, "status": self.status, "sentence": self.sentence,
                "citation": self.citation}


def _int(value) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    return None


def evaluate_rule(rule: CoverageRule, facts: dict, store: AuthorityStore,
                  footprint: list[str], as_of: str) -> Finding | None:
    """Return a finding, or None when the rule cannot be grounded in the corpus."""
    if store.get(rule.authority_id) is None:
        return None
    if not any(a.id == rule.authority_id for a in store.eligible(footprint, as_of)):
        return None

    exact = _int(facts.get(rule.fact))
    upper = _int(facts.get(rule.fallback_fact)) if rule.fallback_fact else None

    if exact is not None:
        if exact >= rule.threshold:
            sentence = (f"{rule.law} coverage: yes — you report {exact} {rule.unit}, "
                        f"at or above the {rule.threshold}-employee threshold.")
            status = "covered"
        else:
            sentence = (f"{rule.law} coverage: no — you report {exact} {rule.unit}, "
                        f"below the {rule.threshold}-employee threshold.")
            status = "not_covered"
    elif upper is not None and upper < rule.threshold:
        sentence = (f"{rule.law} coverage: no — you report {upper} employees in total, "
                    f"and coverage requires {rule.threshold} or more {rule.unit}.")
        status = "not_covered"
    elif upper is not None:
        sentence = (f"{rule.law} coverage: unclear — you report {upper} employees in total, "
                    f"but coverage depends on how many work {rule.unit}. "
                    f"Check that number before relying on this.")
        status = "unknown"
    else:
        return None

    return Finding(rule.law, status, sentence, rule.citation, rule.quote, rule.authority_id)


def evaluate(question: str, facts: dict, store: AuthorityStore,
             footprint: list[str], as_of: str) -> list[Finding]:
    q = question.lower()
    out: list[Finding] = []
    for rule in RULES:
        if not any(k in q for k in rule.keywords):
            continue
        finding = evaluate_rule(rule, facts, store, footprint, as_of)
        if finding is not None:
            out.append(finding)
    return out
