"""Core contracts for the Simba engine. Stdlib only; no framework types leak in."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

Confidence = Literal["high", "medium", "low"]
Tier = int  # 0 read-only, 1 reversible, 2 external, 3 consequential, 4 prohibited


@dataclass(frozen=True)
class Citation:
    cite: str
    authority_id: str | None = None
    pin: str | None = None
    quote: str | None = None
    verified: bool = False
    reason: str | None = None  # why verification failed


@dataclass(frozen=True)
class ActionIntent:
    type: str
    payload: dict
    tier: Tier
    gate: str = "none"


@dataclass
class Answer:
    answer: str
    rule: str = ""
    citations: list[Citation] = field(default_factory=list)
    jurisdiction: list[str] = field(default_factory=list)
    confidence: Confidence = "low"
    assumptions: list[str] = field(default_factory=list)
    elements: list[dict] = field(default_factory=list)
    escalate: str | None = None
    authorities_as_of: str | None = None
    action: ActionIntent | None = None

    def to_dict(self) -> dict:
        return {
            "answer": self.answer,
            "rule": self.rule,
            "citations": [
                {"cite": c.cite, "authority_id": c.authority_id, "pin": c.pin,
                 "quote": c.quote, "verified": c.verified}
                for c in self.citations
            ],
            "jurisdiction": self.jurisdiction,
            "confidence": self.confidence,
            "assumptions": self.assumptions,
            "elements": self.elements,
            "escalate": self.escalate,
            "authorities_as_of": self.authorities_as_of,
            "action": (None if self.action is None else {
                "type": self.action.type, "tier": self.action.tier,
                "gate": self.action.gate}),
        }


@dataclass
class TurnState:
    question: str
    footprint: list[str]
    facts: dict = field(default_factory=dict)
    classification: str = "unknown"      # rule | element | document | action | refuse
    plan: list[str] = field(default_factory=list)
    evidence_ids: list[str] = field(default_factory=list)
    coverage: list = field(default_factory=list)   # deterministic coverage findings
    answer: Answer | None = None
    steps: int = 0
    halted: str | None = None            # budget | policy | no_authority
