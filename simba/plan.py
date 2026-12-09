"""Turn a workflow into a dated, cited action plan.

A plan is a checklist plus the legal gates and deadlines the law actually
imposes. Every dated item carries the corpus authority that grounds it; when the
corpus has no rule for the employee's state or situation, the item is marked
``blocked`` (required fact or authority missing) or ``conditional`` (a scope gap
the plan cannot resolve), and the plan says so instead of guessing a date.

This is the layer the product sells: not a document, not a chatbot answer, but
"here are the six steps, here is what is due when, here is the statute, and here
is what we cannot answer yet."

Status vocabulary on a step:

  checklist    process step, no legal date attached
  ready        decided and grounded: a due date resolves to a corpus authority
  conditional  the answer depends on a fact or a scope the corpus does not cover
  blocked      a required fact or authority is missing; the note names it

A ``ready`` step always carries a resolved citation. A ``blocked`` step may show
a computed date (e.g. the I-9 three-business-day clock) only when the note names
the missing authority, so the arithmetic is useful without pretending to be
verified.

Every builder is called for all fifteen ranked workflows. Builders return only
the legal gates; the workflow's process checklist is appended by ``build``.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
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
    conditional: list[str] = field(default_factory=list)
    documents: list[str] = field(default_factory=list)
    gaps: list[dict[str, str]] = field(default_factory=list)
    status: str = "checklist"  # checklist | partial | blocked | ready

    def to_dict(self) -> dict:
        d = asdict(self)
        d["steps"] = [s.to_dict() for s in self.steps]
        return d


SALARY_BASIS = 684  # 29 C.F.R. § 541.600, weekly


def _parse_date(value: Any) -> date | None:
    if isinstance(value, date):
        return value
    if not value:
        return None
    try:
        return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def _int(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        cleaned = value.strip().replace(",", "").replace("$", "")
        if cleaned.isdigit():
            return int(cleaned)
    return None


def _truthy(value: Any) -> bool:
    if value is True:
        return True
    if isinstance(value, str):
        return value.strip().lower() in {"true", "yes", "1", "y"}
    return False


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


def _step(n: int, title: str, *, due: date | None = None, basis: str | None = None,
          authority_id: str | None = None, citation: str | None = None,
          status: str = "checklist", note: str | None = None) -> PlanStep:
    return PlanStep(n=n, title=title, due=due.isoformat() if due else None,
                    basis=basis, authority_id=authority_id, citation=citation,
                    status=status, note=note)


def _cited(store: AuthorityStore, title: str, basis: str, authority_id: str,
           *, status: str = "ready", due: date | None = None,
           note: str | None = None) -> PlanStep:
    """A grounded step. Without a due date it is still decided, not pending."""
    auth = _authority(store, authority_id)
    assert auth is not None
    return _step(0, title, due=due, basis=basis, authority_id=authority_id,
                 citation=auth.citation, status=status,
                 note=note if note is not None or status == "ready" else basis)


def _dated(store: AuthorityStore, title: str, due: date | None, basis: str,
           authority_id: str | None, *, status: str = "ready",
           note: str | None = None) -> PlanStep:
    auth = _authority(store, authority_id)
    assert auth is not None
    if due is None and status == "ready":
        status = "blocked"
    return _step(0, title, due=due, basis=basis, authority_id=authority_id,
                 citation=auth.citation, status=status, note=note)


def _need(title: str, note: str, *, due: date | None = None) -> PlanStep:
    """A required fact or authority is missing; the note names it."""
    return _step(0, title, due=due, status="blocked", note=note)


def _maybe(title: str, note: str, *, due: date | None = None) -> PlanStep:
    """A scope gap: the plan can proceed but this part is not decided."""
    return _step(0, title, due=due, status="conditional", note=note)


def _salary_basis(facts: dict[str, Any], store: AuthorityStore) -> PlanStep | None:
    """Exemption salary-basis test, shared by pay, hire and job-change plans."""
    if not _truthy(facts.get("exempt")):
        return None
    weekly = _int(facts.get("weekly_salary"))
    if weekly is None:
        return _maybe("Confirm exempt salary basis",
                      "weekly_salary is required to test the $684/week salary basis")
    if weekly < SALARY_BASIS:
        return _cited(store, "Confirm exempt salary basis",
                      f"${weekly} per week is below the $684 weekly salary basis; "
                      f"the exemption is not supported on this pay",
                      "ecfr-29-541-600", status="conditional")
    return _cited(store, "Confirm exempt salary basis",
                  f"${weekly} per week meets the $684 weekly salary basis",
                  "ecfr-29-541-600")


def _cobra(facts: dict[str, Any], store: AuthorityStore) -> list[PlanStep]:
    """COBRA applicability by headcount, and the deadline gap when it applies."""
    if not _truthy(facts.get("offers_health_plan")):
        return []
    employees = _int(facts.get("employees"))
    if employees is None:
        return [_need("COBRA screening",
                      "employees is required to test the 20-employee COBRA threshold")]
    if employees < 20:
        return [_cited(store, "COBRA screening",
                       f"{employees} employees is below the 20-employee threshold; "
                       f"COBRA continuation generally does not apply",
                       "usc-29-1161", status="conditional")]
    return [_need("Send COBRA election notice",
                  "COBRA applies at this headcount; the election-notice deadline is "
                  "not in the corpus — add 29 U.S.C. § 1166 before dating this step")]


# --------------------------------------------------------------------------
# Builders, one per workflow. They return legal gates only.
# --------------------------------------------------------------------------

def _time_off(facts: dict[str, Any], store: AuthorityStore, as_of: date) -> list[PlanStep]:
    request = _parse_date(facts.get("leave_request_date") or facts.get("event_date"))
    qualifying = _truthy(facts.get("fmla_qualifying"))
    steps: list[PlanStep] = []
    if not qualifying:
        steps.append(_maybe(
            "FMLA screening",
            "fmla_qualifying is not in the matter facts; a qualifying absence starts "
            "the FMLA notice clock and the 12-week entitlement"))
        return steps
    if request is None:
        steps.append(_need("Send the FMLA eligibility and rights notice",
                           "leave_request_date is required to date the 5-business-day notice"))
    else:
        steps.append(_dated(store, "Send the FMLA eligibility and rights notice",
                            add_business_days(request, 5),
                            "Within 5 business days of the leave request",
                            "ecfr-29-825-300"))
        steps.append(_dated(store, "Designate the leave",
                            add_business_days(request, 5),
                            "Within 5 business days after enough information to decide",
                            "ecfr-29-825-300"))
        steps.append(_dated(store, "Receive the medical certification",
                            request + timedelta(days=15),
                            "Employee gets at least 15 calendar days to return certification",
                            "ecfr-29-825-305"))
    steps.append(_cited(store, "FMLA entitlement",
                        "12 workweeks of leave in a 12-month period", "usc-29-2612"))
    return steps


def _pay_change(facts: dict[str, Any], store: AuthorityStore, as_of: date) -> list[PlanStep]:
    event = str(facts.get("pay_event") or facts.get("event_type") or "").strip().lower()
    steps: list[PlanStep] = []
    if not event:
        steps.append(_need("Identify the pay event",
                           "pay_event is required (payslip, pay_error, bank_change, "
                           "merit, bonus, final_pay)"))
        return steps
    if event in {"pay_error", "deduction", "dock"}:
        steps.append(_need("Check deduction legality",
                           "state deduction and pay-statement rules are not in the "
                           "corpus; confirm against the state wage statute"))
    if event in {"merit", "bonus", "raise", "promotion", "salary_change"}:
        salary = _salary_basis(facts, store)
        if salary is not None:
            steps.append(salary)
    if event == "final_pay":
        steps.append(_maybe("Time final pay",
                            "final pay is state-specific; use the termination plan with "
                            "the work state to date it"))
    return steps


_POLICY_TOPICS = {
    "harassment": ("ecfr-29-1604-11",
                   "Harassment on the basis of sex is a violation of Title VII"),
    "age": ("ecfr-29-1625-2",
            "It is unlawful to discriminate because an individual is 40 or older"),
    "leave": ("usc-29-2612",
              "12 workweeks of leave in a 12-month period"),
    "discrimination": ("usc-42-2000e",
                       "Title VII applies at 15 or more employees"),
    "disability": ("usc-42-12112",
                   "A covered entity may not discriminate on the basis of disability"),
    "overtime": ("ecfr-29-541-100",
                 "Exempt status requires the salary basis and duties tests"),
}


def _policy_question(facts: dict[str, Any], store: AuthorityStore,
                     as_of: date) -> list[PlanStep]:
    topic = str(facts.get("policy_topic") or facts.get("topic") or "").strip().lower()
    if topic in _POLICY_TOPICS:
        authority_id, basis = _POLICY_TOPICS[topic]
        return [_cited(store, f"Policy basis: {topic}", basis, authority_id)]
    if topic:
        return [_maybe("Policy basis",
                       f"no controlling authority in the corpus for {topic!r}; answer "
                       f"only from the handbook and mark the gap")]
    return []


def _records_letters(facts: dict[str, Any], store: AuthorityStore,
                     as_of: date) -> list[PlanStep]:
    rtype = str(facts.get("request_type") or facts.get("request") or "").strip().lower()
    if not rtype:
        return [_need("Verify the requester",
                      "request_type is required (verification, name_change, address_change)")]
    if rtype in {"verification", "employment_verification", "proof_of_employment"}:
        return [_need("Confirm the permitted content",
                      "verification content and I-9 retention need 8 C.F.R. § 274a.2, "
                      "which is not in the corpus")]
    return []


def _onboarding(facts: dict[str, Any], store: AuthorityStore, as_of: date) -> list[PlanStep]:
    start = _parse_date(facts.get("start_date") or facts.get("event_date"))
    steps: list[PlanStep] = []
    if start is None:
        steps.append(_need("Complete Form I-9 (Section 2)",
                           "start_date is required to date the 3-business-day I-9 deadline"))
    else:
        steps.append(_step(
            0, "Complete Form I-9 (Section 2)", due=add_business_days(start, 3),
            basis="Within 3 business days of the first day", status="blocked",
            note="8 C.F.R. § 274a.2 is not in corpus; date computed from the rule, "
                 "not cited"))
    salary = _salary_basis(facts, store)
    if salary is not None:
        steps.append(salary)
    return steps


def _termination(facts: dict[str, Any], store: AuthorityStore, as_of: date) -> list[PlanStep]:
    state = str(facts.get("state", "")).upper().replace("US-", "")
    kind = str(facts.get("separation_type", "")).lower()
    event = _parse_date(facts.get("termination_date") or facts.get("event_date"))
    steps: list[PlanStep] = []

    if event is None or not state:
        missing = []
        if event is None:
            missing.append("termination_date")
        if not state:
            missing.append("state")
        steps.append(_need("Time final pay",
                           " and ".join(missing) + " required to time the final paycheck"))
    elif state == "CA":
        if kind == "voluntary":
            steps.append(_dated(
                store, "Deliver final pay (voluntary separation, CA)",
                event + timedelta(days=3),
                "Wages due within 72 hours of the last day worked",
                "ca-lab-201",
                note="72 hours runs from the time of separation; date shown is 3 calendar days"))
        else:
            steps.append(_dated(
                store, "Deliver final pay (involuntary separation, CA)", event,
                "Wages due immediately on discharge", "ca-lab-201"))
    elif state == "NY":
        payday = _parse_date(facts.get("next_payday"))
        steps.append(_dated(
            store, "Deliver final pay (NY)", payday,
            "Wages due on the regular payday for the period worked", "ny-lab-191",
            status="ready" if payday else "blocked",
            note=None if payday else "supply next_payday; NY rules are payday-based"))
    else:
        steps.append(_need("Time final pay for this state",
                           f"no final-pay rule in corpus for {state or 'the state'} "
                           f"(corpus covers CA and NY only)"))

    affected = _int(facts.get("affected_employees"))
    if affected is not None and affected >= 100:
        notice = _parse_date(facts.get("layoff_date")) or event
        due = (notice - timedelta(days=60)) if notice else None
        steps.append(_dated(
            store, "Give 60-day WARN notice", due,
            "60 days' notice for a covered mass layoff or plant closing",
            "usc-29-2102", status="ready" if due else "blocked",
            note=None if due else "layoff_date is required to date the notice"))
    elif affected is not None:
        steps.append(_maybe(
            "WARN screening",
            f"{affected} affected employees is below the 100-employee WARN threshold; "
            f"re-check if the count crosses it"))

    steps.extend(_cobra(facts, store))

    age = _int(facts.get("employee_age"))
    if _truthy(facts.get("severing")) and age is not None and age >= 40:
        steps.append(_need(
            "Age-release review (OWBPA)",
            "a separation agreement for an employee 40 or older needs 29 U.S.C. § 626(f), "
            "which is not in the corpus"))
    return steps


def _benefits(facts: dict[str, Any], store: AuthorityStore, as_of: date) -> list[PlanStep]:
    event = _parse_date(facts.get("event_date") or facts.get("qle_date"))
    steps: list[PlanStep] = []
    if event is None:
        steps.append(_need("Identify the event and its window",
                           "event_date is required to date the qualifying-life-event window"))
    else:
        steps.append(_need(
            "Confirm the election window",
            "qualifying-life-event windows are plan terms and 26 C.F.R. § 54.9801-6 is "
            "not in the corpus; confirm the window with the carrier"))
    steps.extend(_cobra(facts, store))
    return steps


def _job_change(facts: dict[str, Any], store: AuthorityStore, as_of: date) -> list[PlanStep]:
    steps: list[PlanStep] = []
    salary = _salary_basis(facts, store)
    if salary is not None:
        steps.append(salary)
    state = str(facts.get("state", "")).upper().replace("US-", "")
    steps.append(_maybe(
        "Check pay-transparency rules",
        f"state pay-range rules are not in the corpus"
        + (f"; check the {state} statute for the new location" if state else
           "; supply the work state")))
    return steps


def _recruiting(facts: dict[str, Any], store: AuthorityStore, as_of: date) -> list[PlanStep]:
    steps: list[PlanStep] = []
    employees = _int(facts.get("employees"))
    if employees is None:
        steps.append(_maybe("Confirm Title VII coverage",
                            "employees is required to test the 15-employee threshold"))
    elif employees >= 15:
        steps.append(_cited(store, "Confirm Title VII coverage",
                            f"{employees} employees meets the 15-employee threshold",
                            "usc-42-2000e"))
    else:
        steps.append(_cited(store, "Confirm Title VII coverage",
                            f"{employees} employees is below the 15-employee threshold; "
                            f"state or local law may still apply",
                            "usc-42-2000e", status="conditional"))
    if _truthy(facts.get("background_check")):
        steps.append(_need("Run background checks with FCRA notices",
                           "FCRA notice content and timing need 15 U.S.C. § 1681, "
                           "which is not in the corpus"))
    else:
        steps.append(_maybe("Background-check screening",
                            "if a background check is used, FCRA notices (15 U.S.C. § 1681) "
                            "are required and not in the corpus"))
    return steps


def _leave(facts: dict[str, Any], store: AuthorityStore, as_of: date) -> list[PlanStep]:
    request = _parse_date(facts.get("leave_request_date") or facts.get("event_date"))
    info = _parse_date(facts.get("sufficient_info_date")) or request
    steps: list[PlanStep] = []

    tenure = _int(facts.get("tenure_months"))
    hours = _int(facts.get("hours_12mo"))
    if tenure is None or hours is None:
        steps.append(_maybe(
            "FMLA eligible-employee test",
            "tenure_months and hours_12mo are required for the 12-month / "
            "1,250-hour test"))
    elif tenure < 12 or hours < 1250:
        steps.append(_cited(
            store, "FMLA eligible-employee test",
            f"{tenure} months and {hours} hours does not meet the 12-month / "
            f"1,250-hour test; do not treat the leave as FMLA-entitled",
            "ecfr-29-825-110", status="conditional"))
    else:
        steps.append(_cited(
            store, "FMLA eligible-employee test",
            f"{tenure} months and {hours} hours meets the 12-month / 1,250-hour test",
            "ecfr-29-825-110"))

    if request is None:
        steps.append(_need("Send eligibility and rights notice",
                           "leave_request_date is required"))
    else:
        steps.append(_dated(store, "Send eligibility and rights notice",
                            add_business_days(request, 5),
                            "Within 5 business days of the leave request",
                            "ecfr-29-825-300"))
    if info is None:
        steps.append(_need("Designate the leave",
                           "need the date the employer had enough information"))
    else:
        steps.append(_dated(
            store, "Designate the leave (or give notice it will not be designated)",
            add_business_days(info, 5),
            "Within 5 business days after enough information to decide",
            "ecfr-29-825-300"))
    if request is not None:
        steps.append(_dated(store, "Receive the medical certification",
                            request + timedelta(days=15),
                            "Employee gets at least 15 calendar days to return certification",
                            "ecfr-29-825-305"))
    steps.append(_cited(store, "FMLA entitlement",
                        "12 workweeks of leave in a 12-month period", "usc-29-2612"))
    return steps


def _compliance_calendar(facts: dict[str, Any], store: AuthorityStore,
                         as_of: date) -> list[PlanStep]:
    return [
        _need("Post federal and state notices",
              "posting requirements need 29 C.F.R. § 1601.30, which is not in the corpus"),
        _need("File EEO-1",
              "the EEO-1 threshold and deadline need 29 C.F.R. § 1602.7, "
              "which is not in the corpus"),
        _need("File OSHA 300A",
              "OSHA recordkeeping needs 29 C.F.R. § 1904, which is not in the corpus"),
    ]


def _performance_docs(facts: dict[str, Any], store: AuthorityStore,
                      as_of: date) -> list[PlanStep]:
    steps: list[PlanStep] = []
    age = _int(facts.get("employee_age"))
    if age is not None and age >= 40:
        steps.append(_cited(
            store, "Age-bias check",
            "adverse action taken because an employee is 40 or older is unlawful",
            "ecfr-29-1625-2"))
    if _truthy(facts.get("on_leave")) or _truthy(facts.get("protected_activity")):
        steps.append(_need(
            "Retaliation check",
            "the FMLA retaliation standard needs 29 U.S.C. § 2615, which is not in "
            "the corpus; counsel review before any adverse action"))
    return steps


def _employee_relations(facts: dict[str, Any], store: AuthorityStore,
                        as_of: date) -> list[PlanStep]:
    steps: list[PlanStep] = []
    kind = str(facts.get("complaint_type", "")).lower()
    if "harass" in kind:
        steps.append(_cited(store, "Harassment standard",
                            "harassment on the basis of sex violates Title VII",
                            "ecfr-29-1604-11"))
    employees = _int(facts.get("employees"))
    if employees is not None and employees >= 15:
        steps.append(_cited(store, "Confirm Title VII coverage",
                            f"{employees} employees meets the 15-employee threshold",
                            "usc-42-2000e"))
    elif employees is not None:
        steps.append(_cited(store, "Confirm Title VII coverage",
                            f"{employees} employees is below the 15-employee threshold; "
                            f"state or local law may still apply",
                            "usc-42-2000e", status="conditional"))
    if _truthy(facts.get("charge_filed")):
        steps.append(_need("Respond to the EEOC charge",
                           "the response deadline needs 29 C.F.R. § 1601.13, which is "
                           "not in the corpus"))
    return steps


def _accommodation(facts: dict[str, Any], store: AuthorityStore,
                   as_of: date) -> list[PlanStep]:
    steps: list[PlanStep] = []
    employees = _int(facts.get("employees"))
    if employees is None:
        steps.append(_need("ADA coverage test",
                           "employees is required to test the 15-employee ADA threshold"))
    elif employees >= 15:
        steps.append(_cited(store, "ADA coverage test",
                            f"{employees} employees meets the 15-employee threshold",
                            "usc-42-12111"))
    else:
        steps.append(_cited(store, "ADA coverage test",
                            f"{employees} employees is below the 15-employee threshold; "
                            f"state disability law may still apply",
                            "usc-42-12111", status="conditional"))
    steps.append(_cited(store, "Accommodation duty",
                        "a covered entity may not discriminate and must provide a "
                        "reasonable accommodation absent undue hardship",
                        "usc-42-12112"))
    return steps


def _immigration(facts: dict[str, Any], store: AuthorityStore, as_of: date) -> list[PlanStep]:
    expiry = _parse_date(facts.get("work_authorization_expiry"))
    if expiry is None:
        return [_need("Reverify before expiry",
                      "work_authorization_expiry is required to date re-verification")]
    return [_need(
        "Reverify before expiry",
        f"re-verification must occur no later than {expiry.isoformat()}; "
        f"8 C.F.R. § 274a.2 is not in the corpus, so the lead time shown is "
        f"operational, not cited",
        due=expiry - timedelta(days=90))]


_DATED = {
    "time-off": _time_off,
    "pay-change": _pay_change,
    "policy-question": _policy_question,
    "records-letters": _records_letters,
    "onboarding": _onboarding,
    "termination": _termination,
    "benefits": _benefits,
    "job-change": _job_change,
    "recruiting": _recruiting,
    "leave": _leave,
    "compliance-calendar": _compliance_calendar,
    "performance-docs": _performance_docs,
    "employee-relations": _employee_relations,
    "accommodation": _accommodation,
    "immigration": _immigration,
}


def build(workflow_id: str, facts: dict[str, Any] | None = None,
          store: AuthorityStore | None = None, as_of: date | None = None) -> Plan:
    """Build a plan for one workflow. Every ranked workflow has a builder."""
    wf = workflows.get(workflow_id)
    if wf is None:
        raise ValueError(f"unknown workflow: {workflow_id}")
    if store is None:
        raise ValueError("store is required")
    builder = _DATED.get(workflow_id)
    if builder is None:
        raise ValueError(f"no plan builder for workflow: {workflow_id}")
    facts = dict(facts or {})
    as_of = as_of or date.today()
    dated = builder(facts, store, as_of)
    checklist = [PlanStep(n=0, title=step) for step in wf.steps]
    steps = dated + checklist
    for n, step in enumerate(steps, 1):
        step.n = n

    blockers = [f"{s.title}: {s.note}" for s in steps if s.status == "blocked"]
    conditional = [f"{s.title}: {s.note}" for s in steps if s.status == "conditional"]
    if any(s.status == "blocked" for s in steps):
        status = "blocked"
    elif any(s.status == "conditional" for s in dated):
        status = "partial"
    elif dated:
        status = "ready"
    else:
        status = "checklist"

    return Plan(
        workflow=wf.id, name=wf.name, as_of=as_of.isoformat(), facts=facts,
        steps=steps, blockers=blockers, conditional=conditional,
        documents=list(wf.documents),
        gaps=[{"item": item, "needs": needs} for item, needs in wf.gaps],
        status=status)
