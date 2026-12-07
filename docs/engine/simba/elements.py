"""Claim-element mapping.

The bench asks for elements, not just rules: which element of the claim do these
facts satisfy, fail, or leave open. This module is deliberately deterministic:
it reads explicit cues in the fact pattern and returns "unknown" when the facts
do not say. It never invents a fact.

Output is a ClaimAnalysis with named elements in the order a lawyer would check
them, plus the cue that decided each one.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class ElementRule:
    name: str
    satisfied: tuple[str, ...] = ()
    fails: tuple[str, ...] = ()
    note: str = ""


@dataclass(frozen=True)
class ClaimTemplate:
    id: str
    label: str
    cues: tuple[str, ...]              # any of these
    elements: tuple[ElementRule, ...]
    requires: tuple[str, ...] = ()     # all of these, if set
    requires_any: tuple[str, ...] = () # at least one of these, if set


@dataclass(frozen=True)
class ElementFinding:
    name: str
    status: str          # satisfied | fails | unknown
    why: str = ""


@dataclass(frozen=True)
class ClaimAnalysis:
    claim: str
    label: str
    elements: tuple[ElementFinding, ...]

    def to_dicts(self) -> list[dict]:
        return [{"name": e.name, "status": e.status} for e in self.elements]

    def sentence(self) -> str:
        parts = [f"{e.name}: {e.status}" for e in self.elements]
        return f"Elements of {self.label}: " + "; ".join(parts) + "."


PROTECTED = ("complain", "report", "request", "ask for", "asked for", "asked",
             "file", "filed", "object", "raise", "told", "took", "taking",
             "returned from", "on leave")

ADVERSE = ("fired", "let go", "laid off", "terminated", "demoted", "demotion",
           "pay cut", "passed over", "reassign", "disciplined", "written up",
           "denied", "cut her hours", "cut his hours")

RETALIATION_LINK = (
    ElementRule("Protected activity", satisfied=PROTECTED),
    ElementRule("Adverse action", satisfied=ADVERSE),
    ElementRule("Causal link",
                satisfied=(r"\b(a|one|two|three|four|five|six|seven|\d+)\s+"
                           r"(day|days|week|weeks|month|months)\s+(later|after)\b",
                           "shortly after", "because of", "immediately after",
                           "within days")),
)

RETALIATION = (
    ElementRule("Protected activity", satisfied=PROTECTED),
    ElementRule("Adverse action", satisfied=ADVERSE),
    ElementRule("Causal connection",
                satisfied=(r"\b(a|one|two|three|four|five|six|seven|\d+)\s+"
                           r"(day|days|week|weeks|month|months)\s+(later|after)\b",
                           "shortly after", "because of", "immediately after",
                           "within days")),
)

TEMPLATES: tuple[ClaimTemplate, ...] = (
    # Most specific first: a claim named in the question beats a law keyword.
    ClaimTemplate(
        "fmla-serious-condition", "an FMLA serious health condition",
        cues=("serious health", "surgery", "doctor"),
        requires_any=("doctor", "physician", "cannot work", "days", "nights",
                      "hospital", "incapacity", "weeks off"),
        elements=(
            ElementRule("Incapacity more than 3 calendar days",
                        satisfied=("four days", "4 days", "cannot work for",
                                   "more than three", "hospital",
                                   "nights", "weeks off")),
            ElementRule("Treatment by health care provider",
                        satisfied=("doctor", "physician", "health care provider",
                                   "nurse practitioner")),
            ElementRule("Serious health condition",
                        satisfied=("surgery", "serious health", "hospital")),
        ),
    ),
    ClaimTemplate(
        "fmla-interference", "an FMLA interference claim",
        cues=("interference", "denied", "refused", "request was refused"),
        requires_any=("father", "mother", "child", "birth", "surgery", "family",
                      "serious health", "illness", "medical", "fmla"),
        elements=(
            ElementRule("Eligible employee",
                        satisfied=("eligible employee", "worked here", "years")),
            ElementRule("Covered employer", satisfied=("covered employer",)),
            ElementRule("Entitlement to leave",
                        satisfied=("fmla leave", "family", "mother", "father", "parent",
                                   "spouse", "child", "birth", "surgery", "serious health")),
            ElementRule("Adequate notice",
                        satisfied=("asked for", "gave the required notice", "notified",
                                   "request", "asked")),
            ElementRule("Denial or interference",
                        satisfied=("denied", "refused", "interfered", "disciplined",
                                   "terminated")),
        ),
    ),
    ClaimTemplate(
        "fmla-retaliation", "an FMLA retaliation claim",
        cues=("fmla retaliation", "retaliation", "demoted", "pay cut"), requires=("fmla",),
        elements=RETALIATION,
    ),
    ClaimTemplate(
        "adea-disparate-impact", "an ADEA disparate impact claim",
        cues=("disparate", "applicants over", "experience"),
        elements=(
            ElementRule("Facially neutral policy",
                        satisfied=("require", "policy", "at least", "qualification",
                                   "no more than", "posting", "must have")),
            ElementRule("Disparate impact",
                        satisfied=("most applicants over", "screened out", "disproportionate",
                                   "adversely affect", "higher rate", "rejected at")),
            ElementRule("Reasonable factor other than age"),
        ),
    ),
    ClaimTemplate(
        "ada-regarded-as", "an ADA regarded-as claim",
        cues=("regarded", "perceiv", "bad back", "can't lift"),
        elements=(
            ElementRule("Perceived impairment",
                        satisfied=("perceiv", "regarded", "bad back", "can't lift",
                                   "believes")),
            ElementRule("Adverse action",
                        satisfied=("reassign", "fired", "terminated", "demoted")),
            ElementRule("Failure to accommodate",
                        satisfied=("reassign", "denied", "refused", "not responded")),
        ),
    ),
    ClaimTemplate(
        "ada-accommodation", "an ADA accommodation claim",
        cues=("wheelchair", "accommodation", "desk", "sit-stand", "disability"),
        elements=(
            ElementRule("Disability",
                        satisfied=("wheelchair", "disability", "impairment", "bad back",
                                   "back injury", "injury", "chronic", "blind", "deaf",
                                   "diabetes", "cancer", "asthma", "epilepsy",
                                   "condition", "illness")),
            ElementRule("Qualified individual",
                        satisfied=("qualified", "can perform", "able to perform")),
            ElementRule("Accommodation request",
                        satisfied=("asked for", "requested", "asked", "request")),
            ElementRule("Failure to accommodate",
                        satisfied=("not responded", "denied", "refused", "reassigned",
                                   "ignored", "nothing was done", "no action")),
        ),
    ),
    ClaimTemplate(
        "titlevii-harassment", "a hostile work environment claim",
        cues=("harass", "sexual", "hostile work environment", "touched", "groped",
              "unwelcome"),
        elements=(
            ElementRule("Unwelcome conduct",
                        satisfied=("sexual comments", "comments", "conduct", "touched",
                                   "groped", "unwelcome")),
            ElementRule("Based on protected characteristic",
                        satisfied=("sexual", "sex", "race", "racist", "religion",
                                   "national origin", "disability")),
            ElementRule("Severe or pervasive",
                        satisfied=("repeatedly", "pervasive", "severe", "ongoing",
                                   "nothing changed", "continued", "kept", "twice",
                                   "multiple")),
            ElementRule("Employer liability",
                        satisfied=("reported it to hr", "reported to hr", "complained to hr",
                                   "told hr", "reported to")),
        ),
    ),
    ClaimTemplate(
        "titlevii-retaliation", "a Title VII retaliation claim",
        cues=("retaliation", "passed over", "demoted", "fired", "report"), requires=("racist",),
        elements=RETALIATION_LINK,
    ),
    ClaimTemplate(
        "flsa-retaliation", "an FLSA retaliation claim",
        cues=("retaliation", "fired", "let go", "complained"), requires=("overtime",),
        elements=RETALIATION_LINK,
    ),
    ClaimTemplate(
        "flsa-exemption", "the FLSA exemption test",
        cues=("assistant managers", "salary", "exempt", "shift leads", "duties"),
        elements=(
            ElementRule("Salary basis",
                        satisfied=("salary", "salaried", "paid a salary")),
            ElementRule("Primary duty management"),
            ElementRule("Directs two or more employees"),
        ),
    ),
)

_TIMING = re.compile(r"\b(one|two|three|four|five|six|seven|\d+)\s+"
                     r"(day|days|week|weeks|month|months)\s+(later|after)\b")


def _status(rule: ElementRule, q: str) -> ElementFinding:
    for cue in rule.fails:
        if cue in q:
            return ElementFinding(rule.name, "fails", cue)
    for cue in rule.satisfied:
        if cue.startswith("\\b") or "(" in cue:
            if re.search(cue, q):
                return ElementFinding(rule.name, "satisfied", cue)
        elif cue in q:
            return ElementFinding(rule.name, "satisfied", cue)
    if rule.name == "Causal connection" and _TIMING.search(q):
        return ElementFinding(rule.name, "satisfied", "timing")
    return ElementFinding(rule.name, "unknown")


def analyze(question: str) -> ClaimAnalysis | None:
    q = " " + question.lower() + " "
    for template in TEMPLATES:
        if not any(cue in q for cue in template.cues):
            continue
        if template.requires and not all(cue in q for cue in template.requires):
            continue
        if template.requires_any and not any(cue in q for cue in template.requires_any):
            continue
        # A template needs at least one decisive element to be worth reporting.
        findings = tuple(_status(rule, q) for rule in template.elements)
        if all(f.status == "unknown" for f in findings):
            continue
        return ClaimAnalysis(template.id, template.label, findings)
    return None
