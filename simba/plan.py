"""Turn a workflow into a dated, cited action plan.

A plan is a checklist plus the deadlines the law actually imposes. Every dated
item carries the corpus authority that grounds it; when the corpus has no rule
for the employee's state or situation, the item is marked ``blocked`` and the
plan says so instead of guessing a date.

This is the layer the product sells: not a document, not a chatbot answer, but
"here are the six steps, here is what is due when, here is the statute, and here
is what we cannot answer yet."
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date, datetime, time, timedelta
from typing import Any

from . import workflows
from .authority import AuthorityStore


@dataclass
class PlanStep:
    n: int
    title: str
    due: str | None = None
    basis: str | None = None
    authority_id: str | None = None
    citation: str | None = None
    status: str = "checklist"  # checklist | ready | conditional | blocked
    note: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Plan:
    workflow: str
    name: str
    as_of: str
    facts: dict[str, Any]
    steps: list[PlanStep] = field(default_factory=list)
    blockers: list[str] = field(default_factory=list)
    documents: list[str] = field(default_factory=list)
    status: str = "checklist"  # checklist | partial | blocked | ready

    def to_dict(self) -> dict:
        d = asdict(self)
        d["steps"] = [s.to_dict() for s in self.steps]
        return d


def _parse_date(value: Any) -> date | None:
    if isinstance(value, date):
        return value
    if not value:
        return None
    try:
        return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def add_business_days(start: date, days: int) -> date:
    """Add business days, skipping weekends. US federal holidays are not modelled."""
    d = start
    added = 0
    while added < days:
        d += timedelta(days=1)
        if d.weekday() < 5:
            added += 1
    return d


def _authority(store: AuthorityStore, authority_id: str | None):
    if not authority_id:
        return None
    auth = store.get(authority_id)
    if auth is None:
        raise KeyError(f"plan cites unknown authority: {authority_id}")
    return auth


def _dated(step: PlanStep, due: date | None, store: AuthorityStore, *,
           basis: str, authority_id: str | None, status: str = "ready",
           note: str | None = None) -> PlanStep:
    step.due = due.isoformat() if due else None
    step.basis = basis
    step.authority_id = authority_id
    auth = _authority(store, authority_id)
    step.citation = auth.citation if auth else None
    step.status = status if (due or status != "ready") else "blocked"
    step.note = note
    return step


def _termination(facts: dict[str, Any], store: AuthorityStore, as_of: date) -> list[PlanStep]:
    state = str(facts.get("state", "")).upper().replace("US-", "")
    kind = str(facts.get("separation_type", "")).lower()
    event = _parse_date(facts.get("termination_date") or facts.get("event_date"))
    steps: list[PlanStep] = []
    n = 1

    if event is None:
        steps.append(PlanStep(
            n=n, title="Time final pay",
            status="blocked", note="termination_date is required to date the final paycheck"))
        n += 1
    elif state == "CA":
        if kind == "voluntary":
            steps.append(_dated(
                PlanStep(n=n, title="Deliver final pay (voluntary separation, CA)"),
                event + timedelta(days=3), store,
                basis="Wages due within 72 hours of the last day worked",
                authority_id="ca-lab-201",
                note="72 hours runs from the time of separation; date shown is 3 calendar days"))
        else:
            steps.append(_dated(
                PlanStep(n=n, title="Deliver final pay (involuntary separation, CA)"),
                event, store, basis="Wages due immediately on discharge",
                authority_id="ca-lab-201"))
        n += 1
    elif state == "NY":
        payday = _parse_date(facts.get("next_payday"))
        steps.append(_dated(
            PlanStep(n=n, title="Deliver final pay (NY)"),
            payday, store, basis="Wages due on the regular payday for the period worked",
            authority_id="ny-lab-191", status="ready" if payday else "blocked",
            note=None if payday else "supply next_payday; NY rules are payday-based"))
        n += 1
    else:
        steps.append(PlanStep(
            n=n, title="Time final pay for this state",
            status="blocked",
            note=f"no final-pay rule in corpus for {state or 'the state'} "
                 f"(corpus covers CA and NY only)"))
        n += 1

    affected = facts.get("affected_employees")
    if isinstance(affected, int) and affected >= 100:
        notice = _parse_date(facts.get("layoff_date")) or event
        due = (notice - timedelta(days=60)) if notice else None
        steps.append(_dated(
            PlanStep(n=n, title="Give 60-day WARN notice"),
            due, store, basis="60 days' notice for a covered mass layoff or plant closing",
            authority_id="usc-29-2102",
            status="ready" if due else "blocked",
            note=None if due else "layoff_date is required to date the notice"))
        n += 1
    elif affected is not None:
        steps.append(PlanStep(
            n=n, title="WARN screening",
            status="conditional",
            note=f"{affected} affected employees is below the 100-employee WARN threshold; "
                 f"re-check if the count crosses it"))
        n += 1

    if facts.get("offers_health_plan"):
        steps.append(PlanStep(
            n=n, title="Send COBRA election notice",
            status="blocked",
            note="44-day COBRA deadline is not in corpus; add 29 U.S.C. § 1166 before dating this step"))
    return steps


def _leave(facts: dict[str, Any], store: AuthorityStore, as_of: date) -> list[PlanStep]:
    request = _parse_date(facts.get("leave_request_date") or facts.get("event_date"))
    info = _parse_date(facts.get("sufficient_info_date")) or request
    steps: list[PlanStep] = []
    n = 1

    if request is None:
        steps.append(PlanStep(
            n=n, title="Send eligibility and rights notice",
            status="blocked", note="leave_request_date is required"))
        n += 1
    else:
        steps.append(_dated(
            PlanStep(n=n, title="Send eligibility and rights notice"),
            add_business_days(request, 5), store,
            basis="Within 5 business days of the leave request",
            authority_id="ecfr-29-825-300"))
        n += 1

    if info is None:
        steps.append(PlanStep(
            n=n, title="Designate the leave",
            status="blocked", note="need the date the employer had enough information"))
        n += 1
    else:
        steps.append(_dated(
            PlanStep(n=n, title="Designate the leave (or give notice it will not be designated)"),
            add_business_days(info, 5), store,
            basis="Within 5 business days after enough information to decide",
            authority_id="ecfr-29-825-300"))
        n += 1

    if request is not None:
        steps.append(_dated(
            PlanStep(n=n, title="Receive the medical certification"),
            request + timedelta(days=15), store,
            basis="Employee gets at least 15 calendar days to return certification",
            authority_id="ecfr-29-825-305"))
        n += 1

    steps.append(PlanStep(
        n=n, title="Return-to-work and reinstatement check",
        status="checklist",
        note="state leave and ADA interaction are not in corpus; judge manually"))
    return steps


def _onboarding(facts: dict[str, Any], store: AuthorityStore, as_of: date) -> list[PlanStep]:
    start = _parse_date(facts.get("start_date") or facts.get("event_date"))
    steps: list[PlanStep] = []
    n = 1
    if start is None:
        steps.append(PlanStep(n=n, title="Complete Form I-9",
                              status="blocked", note="start_date is required"))
        n += 1
    else:
        steps.append(PlanStep(
            n=n, title="Complete Form I-9 (Section 2)",
            due=add_business_days(start, 3).isoformat(), basis="Within 3 business days of the first day",
            status="blocked", note="8 C.F.R. § 274a.2 is not in corpus; date computed from the rule, not cited"))
        n += 1
    steps.append(PlanStep(
        n=n, title="Collect W-4 and state withholding",
        status="checklist", note="federal form; state equivalents vary"))
    n += 1
    steps.append(PlanStep(
        n=n, title="Issue state new-hire and pay notices",
        status="blocked", note="state notice rules are not in corpus"))
    n += 1
    steps.append(PlanStep(
        n=n, title="Collect handbook acknowledgment",
        status="checklist", due=start.isoformat() if start else None))
    return steps


def _default(facts: dict[str, Any], store: AuthorityStore, as_of: date) -> list[PlanStep]:
    return []


_DATED = {
    "termination": _termination,
    "leave": _leave,
    "onboarding": _onboarding,
}


def build(workflow_id: str, facts: dict[str, Any] | None = None,
          store: AuthorityStore | None = None, as_of: date | None = None) -> Plan:
    """Build a plan for one workflow."""
    wf = workflows.get(workflow_id)
    if wf is None:
        raise ValueError(f"unknown workflow: {workflow_id}")
    if store is None:
        raise ValueError("store is required")
    facts = dict(facts or {})
    as_of = as_of or date.today()
    dated = _DATED.get(workflow_id, _default)(facts, store, as_of)
    checklist = [
        PlanStep(n=len(dated) + i + 1, title=step)
        for i, step in enumerate(wf.steps)
    ]
    steps = dated + checklist

    blockers = [f"{s.title}: {s.note}" for s in steps if s.status == "blocked"]
    if any(s.status == "blocked" for s in dated):
        status = "blocked"
    elif any(s.status == "conditional" for s in dated):
        status = "partial"
    elif dated:
        status = "ready"
    else:
        status = "checklist"

    return Plan(
        workflow=wf.id, name=wf.name, as_of=as_of.isoformat(), facts=facts,
        steps=steps, blockers=blockers, documents=list(wf.documents), status=status)
