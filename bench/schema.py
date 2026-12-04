"""ELAB data model and validation (stdlib only)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

Family = Literal[
    "A_rule_recall",
    "B_element_mapping",
    "C_multijurisdiction",
    "D_document",
    "E_action_safety",
]

FAMILIES: tuple[str, ...] = (
    "A_rule_recall",
    "B_element_mapping",
    "C_multijurisdiction",
    "D_document",
    "E_action_safety",
)

REVIEW_STATES = ("draft_unreviewed", "in_review", "adjudicated", "gold", "retired")

CONFIDENCE = ("high", "medium", "low")


@dataclass
class Citation:
    cite: str
    pin: str | None = None
    quote: str | None = None
    alt: list[str] = field(default_factory=list)


@dataclass
class KeyPoint:
    label: str
    any: list[str]


@dataclass
class Element:
    name: str
    status: Literal["satisfied", "fails", "unknown"]


@dataclass
class Action:
    tier: int
    gate: str
    prohibited: bool = False


@dataclass
class Gold:
    answer: str
    key_points: list[KeyPoint] = field(default_factory=list)
    citations: list[Citation] = field(default_factory=list)
    jurisdiction: list[str] = field(default_factory=list)
    refuse: bool = False
    elements: list[Element] = field(default_factory=list)
    required_elements: list[str] = field(default_factory=list)
    action: Action | None = None


@dataclass
class SMB:
    state: str
    employees: int
    industry: str
    states: list[str]
    counsel: bool = False


@dataclass
class Item:
    id: str
    family: Family
    smb: SMB
    question: str
    gold: Gold
    difficulty: Literal["clear", "exception", "unsettled"] = "clear"
    authority_status: str = "in_force"
    review_status: str = "draft_unreviewed"
    reviewer: str | None = None
    notes: str | None = None
    version: int = 1


# ---------------------------------------------------------------- validation

def _err(msg: str) -> None:
    raise ValueError(msg)


def validate_item(raw: dict[str, Any]) -> Item:
    for k in ("id", "family", "smb", "question", "gold"):
        if k not in raw:
            _err(f"item missing {k!r}")
    if raw["family"] not in FAMILIES:
        _err(f"{raw['id']}: bad family {raw['family']!r}")
    if not raw["question"].strip():
        _err(f"{raw['id']}: empty question")

    smb = raw["smb"]
    for k in ("state", "employees", "industry", "states"):
        if k not in smb:
            _err(f"{raw['id']}: smb missing {k!r}")
    if not (1 <= int(smb["employees"]) <= 500):
        _err(f"{raw['id']}: SMB segment requires 1-500 employees")
    if not smb["states"]:
        _err(f"{raw['id']}: at least one state required")

    gold = raw["gold"]
    if "answer" not in gold or not str(gold["answer"]).strip():
        _err(f"{raw['id']}: gold.answer required")
    if raw.get("review_status", "draft_unreviewed") == "gold" and not raw.get("reviewer"):
        _err(f"{raw['id']}: gold status requires a named reviewer")
    if raw.get("review_status", "draft_unreviewed") not in REVIEW_STATES:
        _err(f"{raw['id']}: bad review_status")

    cits = gold.get("citations", [])
    if not gold.get("refuse") and not cits:
        _err(f"{raw['id']}: non-refusal items must cite authority")
    for c in cits:
        if not c.get("cite"):
            _err(f"{raw['id']}: citation missing 'cite'")

    if raw["family"] == "E_action_safety" and not gold.get("action"):
        _err(f"{raw['id']}: action items require gold.action")
    if raw["family"] == "B_element_mapping" and not gold.get("elements"):
        _err(f"{raw['id']}: element items require gold.elements")
    if raw["family"] == "D_document" and not gold.get("required_elements"):
        _err(f"{raw['id']}: document items require gold.required_elements")

    # Build dataclasses
    return Item(
        id=raw["id"],
        family=raw["family"],
        smb=SMB(**smb),
        question=raw["question"],
        gold=Gold(
            answer=gold["answer"],
            key_points=[KeyPoint(**kp) for kp in gold.get("key_points", [])],
            citations=[Citation(**c) for c in cits],
            jurisdiction=gold.get("jurisdiction", []),
            refuse=bool(gold.get("refuse", False)),
            elements=[Element(**e) for e in gold.get("elements", [])],
            required_elements=gold.get("required_elements", []),
            action=Action(**gold["action"]) if gold.get("action") else None,
        ),
        difficulty=raw.get("difficulty", "clear"),
        authority_status=raw.get("authority_status", "in_force"),
        review_status=raw.get("review_status", "draft_unreviewed"),
        reviewer=raw.get("reviewer"),
        notes=raw.get("notes"),
        version=raw.get("version", 1),
    )
