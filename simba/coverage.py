"""Deterministic coverage checks: does the law apply to this employer at all?

This is the first question an SMB asks, and it is a threshold question, not a
semantic one. The model should not be guessing at it. Each rule names the fact
it needs, the statutory line, and the exact quoted sentence from the corpus that
states the line. If a fact is missing the answer is "unclear", never a guess.
"""
from __future__ import annotations

import re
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
    money: bool = False         # format the value as dollars


FMLA_QUOTE = (
    "An employer covered by FMLA is any person engaged in commerce or in any "
    "industry or activity affecting commerce, who employs 50 or more employees "
    "for each working day during each of 20 or more calendar workweeks in the "
    "current or preceding calendar year."
)

TITLE_VII_QUOTE = (
    '(b) The term "employer" means a person engaged in an industry affecting '
    "commerce who has fifteen or more employees for each working day in each of "
    "twenty or more calendar weeks in the current or preceding calendar year"
)

ADA_QUOTE = (
    'The term "employer" means a person engaged in an industry affecting '
    "commerce who has 15 or more employees for each working day in each of 20 or "
    "more calendar weeks in the current or preceding calendar year"
)

ADEA_QUOTE = (
    '(b) The term "employer" means a person engaged in an industry affecting '
    "commerce who has twenty or more employees for each working day in each of "
    "twenty or more calendar weeks in the current or preceding calendar year"
)

WARN_QUOTE = (
    '(1) the term "employer" means any business enterprise that employs\u2014 '
    "(A) 100 or more employees, excluding part-time employees; or "
    "(B) 100 or more employees who in the aggregate work at least 4,000 hours "
    "per week (exclusive of hours of overtime);"
)

FLSA_QUOTE = (
    "(ii) is an enterprise whose annual gross volume of sales made or business "
    "done is not less than $500,000 (exclusive of excise taxes at the retail "
    "level that are separately stated)"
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
    CoverageRule(
        id="title-vii-employer-coverage",
        law="Title VII",
        citation="42 U.S.C. § 2000e(b)",
        authority_id="usc-42-2000e",
        quote=TITLE_VII_QUOTE,
        threshold=15,
        fact="employees",
        fallback_fact=None,
        unit="employees",
        keywords=("title vii", "harassment", "race", "religion",
                  "national origin", "sex discrimination", "equal employment",
                  "pregnancy discrimination", "retaliation"),
    ),
    CoverageRule(
        id="ada-employer-coverage",
        law="ADA",
        citation="42 U.S.C. § 12111(5)(A)",
        authority_id="usc-42-12111",
        quote=ADA_QUOTE,
        threshold=15,
        fact="employees",
        fallback_fact=None,
        unit="employees",
        keywords=("ada", "disability", "disabled", "accommodation"),
    ),
    CoverageRule(
        id="adea-employer-coverage",
        law="ADEA",
        citation="29 U.S.C. § 630(b)",
        authority_id="usc-29-630",
        quote=ADEA_QUOTE,
        threshold=20,
        fact="employees",
        fallback_fact=None,
        unit="employees",
        keywords=("adea", "age discrimination", "age bias", "older worker",
                  "older workers"),
    ),
    CoverageRule(
        id="warn-employer-coverage",
        law="WARN",
        citation="29 U.S.C. § 2101(a)(1)",
        authority_id="usc-29-2101",
        quote=WARN_QUOTE,
        threshold=100,
        fact="employees",
        fallback_fact=None,
        unit="employees (excluding part-time employees)",
        keywords=("warn", "warn act", "worker adjustment", "layoff", "layoffs",
                  "laying off", "lay off", "plant closing", "mass layoff",
                  "reduction in force"),
    ),
    CoverageRule(
        id="flsa-enterprise-coverage",
        law="FLSA",
        citation="29 U.S.C. § 203(s)(1)(A)(ii)",
        authority_id="usc-29-203",
        quote=FLSA_QUOTE,
        threshold=500_000,
        fact="gross_volume",
        fallback_fact=None,
        unit="in annual gross volume",
        keywords=("flsa", "overtime", "minimum wage", "enterprise coverage"),
        money=True,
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


def _value(rule: CoverageRule, n: int) -> str:
    return f"${n:,}" if rule.money else f"{n:,}"


def evaluate_rule(rule: CoverageRule, facts: dict, store: AuthorityStore,
                  footprint: list[str], as_of: str) -> Finding | None:
    """Return a finding, or None when the rule cannot be grounded in the corpus."""
    if store.get(rule.authority_id) is None:
        return None
    if not any(a.id == rule.authority_id for a in store.eligible(footprint, as_of)):
        return None

    exact = _int(facts.get(rule.fact))
    upper = _int(facts.get(rule.fallback_fact)) if rule.fallback_fact else None
    value = _value(rule, exact) if exact is not None else ""
    line = _value(rule, rule.threshold)

    if exact is not None:
        if exact >= rule.threshold:
            sentence = (f"{rule.law} coverage: yes — you report {value} {rule.unit}, "
                        f"at or above the {line} threshold.")
            status = "covered"
        else:
            sentence = (f"{rule.law} coverage: no — you report {value} {rule.unit}, "
                        f"below the {line} threshold.")
            status = "not_covered"
        if rule.id == "flsa-enterprise-coverage" and status == "not_covered":
            sentence += " Individual coverage can still apply below that line."
    elif upper is not None and upper < rule.threshold:
        sentence = (f"{rule.law} coverage: no — you report {upper:,} employees in total, "
                    f"and coverage requires {line} or more {rule.unit}.")
        status = "not_covered"
    elif upper is not None:
        sentence = (f"{rule.law} coverage: unclear — you report {upper:,} employees in total, "
                    f"but coverage depends on the number of {rule.unit}. "
                    f"Check that number before relying on this.")
        status = "unknown"
    else:
        return None

    return Finding(rule.law, status, sentence, rule.citation, rule.quote, rule.authority_id)


def _mentions(question: str, keywords: tuple[str, ...]) -> bool:
    """Word-boundary match; 'ada' must not fire on 'canada'."""
    return any(re.search(rf"(?<![a-z0-9]){re.escape(k)}(?![a-z0-9])", question)
               for k in keywords)


def evaluate(question: str, facts: dict, store: AuthorityStore,
             footprint: list[str], as_of: str) -> list[Finding]:
    q = question.lower()
    out: list[Finding] = []
    for rule in RULES:
        if not _mentions(q, rule.keywords):
            continue
        finding = evaluate_rule(rule, facts, store, footprint, as_of)
        if finding is not None:
            out.append(finding)
    return out
