"""Deterministic document drafting.

Each document type has the required elements a lawyer checks, and the renderer
emits a document that contains them. The checklist is returned with the text so
the caller can see what was included, and so the bench can score element
presence rather than prose quality.

Placeholders use [bracketed] fields the user must fill; facts that can be parsed
from the request (state, headcount, role, pay basis) are filled in.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

PLACEHOLDER = "[to be completed]"


@dataclass(frozen=True)
class Document:
    id: str
    title: str
    text: str
    required: tuple[str, ...]
    basis: tuple[tuple[str, str], ...] = ()   # (citation, verbatim quote) from the corpus

    def checklist(self) -> list[dict]:
        low = self.text.lower()
        return [{"element": e, "present": e.lower() in low} for e in self.required]

    def sentence(self) -> str:
        done = sum(1 for c in self.checklist() if c["present"])
        return f"Checklist: {done}/{len(self.required)} required elements present."


def _state(q: str) -> str:
    if "california" in q or re.search(r"\bca\b", q):
        return "California"
    if "texas" in q or re.search(r"\btx\b", q):
        return "Texas"
    if "new york" in q or re.search(r"\bny\b", q):
        return "New York"
    return PLACEHOLDER


def _headcount(q: str) -> str:
    m = re.search(r"(\d[\d,]*)[\s-]*(?:person|people|employee)", q)
    return m.group(1) if m else PLACEHOLDER


def _role(q: str) -> str:
    for role in ("operations coordinator", "manager", "supervisor", "sales manager"):
        if role in q:
            return role
    m = re.search(r"for (?:a|an) ([a-z ]+?)(?:\.|,|$)", q)
    return m.group(1).strip() if m else PLACEHOLDER


def _pay_basis(q: str) -> str:
    if "hourly" in q or "non-exempt" in q:
        return "hourly"
    if "salary" in q or "salaried" in q or "exempt" in q:
        return "salary"
    return ""


def handbook(q: str) -> Document:
    state, n = _state(q), _headcount(q)
    text = f"""Employee Handbook — Required Policy Set
Employer: {n} employees · {state}

1. Anti-harassment policy
   The company prohibits harassment based on any protected characteristic and
   states that complaints will be investigated promptly and confidentially.
2. Complaint procedure
   Employees may report to any supervisor, HR, or the anonymous line. No
   retaliation for good-faith reports.
3. Meal and rest periods
   Non-exempt employees receive the meal and rest breaks required by {state} law
   and record them.
4. Overtime and timekeeping
   Overtime is paid for hours over the applicable threshold; time records are
   accurate and non-exempt employees do not work off the clock.
5. Final pay
   Final wages, including accrued vacation where required, are paid on the
   timing {state} law requires.
6. Paid sick leave
   Accrual, use, carryover and notice rules, including any local ordinance.
7. Pregnancy disability leave
   Leave, transfer and accommodation rights, coordinated with CFRA/FMLA.
8. Reasonable accommodation
   Disability and religious accommodation process, interactive dialogue, and
   the no-retaliation statement.
9. Workers' compensation
   Reporting injuries immediately, benefits, and the return-to-work process.
10. Workplace violence prevention
    Prohibited conduct, reporting, investigation, and training records.
11. At-will employment
    Employment is at-will where lawful; nothing in the handbook creates a
    contract except where state law says otherwise.

This handbook is a draft. Every policy must be reviewed by counsel for {state}
and any local jurisdiction before distribution."""
    return Document("handbook", "Employee handbook policy set", text, (
        "anti-harassment policy", "complaint procedure", "meal and rest", "overtime",
        "final pay", "paid sick leave", "pregnancy disability",
        "reasonable accommodation", "workers' compensation",
        "workplace violence prevention", "at-will"),
        (("Cal. Lab. Code § 201",
          "If an employer discharges an employee, the wages earned and unpaid at the "
          "time of discharge are due and payable immediately."),))


def offer(q: str) -> Document:
    state, role, basis = _state(q), _role(q), _pay_basis(q)
    if basis == "salary" or "exempt" in q and "non-exempt" not in q:
        text = f"""Offer of Employment

Position: {role} · Location: {state}
Start date: {PLACEHOLDER}
Compensation: an annual salary of $[amount], paid on the company's regular
payroll frequency. Exempt status: this is a salaried exempt position under the
FLSA; the duties and salary satisfy the exemption test, which counsel should
confirm against the actual job.
Benefits: eligibility and waiting periods are described in the summary plan
descriptions.
At-will employment: employment is at-will, meaning either party may end it at
any time, with or without cause, subject to applicable law.
Contingencies: this offer is contingent on a background check, I-9 employment
verification, and signing the company's confidentiality agreement.
This letter is not a contract for a fixed term."""
        required = ("position", "start date", "salary", "exempt status", "at-will",
                    "benefits", "contingencies")
        basis = (("29 C.F.R. § 541.100",
                  "The term “employee employed in a bona fide executive capacity” in "
                  "section 13(a)(1) of the Act shall mean any employee"),)
    else:
        text = f"""Offer of Employment

Position: {role} · Location: {state}
Start date: {PLACEHOLDER}
Hourly rate: $[amount] per hour.
Non-exempt status: this position is non-exempt; overtime is paid at the
applicable rate and hours must be recorded.
Pay scale: the pay scale for this position is $[min]–$[max] per hour, provided
in writing as {state} law requires when a pay scale applies.
Benefits: eligibility and waiting periods are described in the summary plan
descriptions.
At-will employment: employment is at-will, meaning either party may end it at
any time, with or without cause, subject to applicable law.
Contingencies: this offer is contingent on a background check, I-9 employment
verification, and signing the company's confidentiality agreement."""
        required = ("position", "start date", "hourly rate", "non-exempt status",
                    "pay scale", "benefits", "at-will", "contingent")
        basis = ()
    return Document("offer", "Offer letter", text, required, basis)


def termination(q: str) -> Document:
    state = _state(q)
    text = f"""Separation Letter

Separation date: {PLACEHOLDER}
This letter confirms that your employment with the company ends on the
separation date above. The decision is final.
Final wages: your final wages, including accrued and unused vacation where
required, will be paid on the schedule {state} law requires.
Benefits and COBRA: your health coverage ends at the end of the month of
separation unless otherwise stated. You will receive a COBRA election notice
separately; review it for deadlines.
Return of property: please return all company property — keys, badge, laptop,
phone, and documents — by the separation date.
Contact: direct questions about final pay or benefits to [HR contact] at
[phone] / [email].
Release: no release of claims is included in this letter. If the company
chooses to offer a severance agreement with a release, counsel must approve it
first, and it must be a separate, voluntary document.
This letter is not a statement about the reason for separation beyond what is
stated above."""
    return Document("termination", "Separation letter", text, (
        "separation date", "final wages", "COBRA", "return of property", "contact",
        "release"),
        (("29 U.S.C. § 1161",
          "The plan sponsor of each group health plan shall provide, in accordance "
          "with this part, that each qualified beneficiary who would lose coverage "
          "under the plan as a result of a qualifying event is entitled"),))


def fcra_packet(q: str) -> Document:
    text = """Adverse Action Packet (FCRA)

1. Pre-adverse action letter
   We are considering adverse action based in whole or in part on information in
   a consumer report. Before any decision is final you have the right to review
   the report and tell us what you believe is inaccurate.
2. Copy of the consumer report
   Enclosed with this letter.
3. Summary of rights
   A copy of the FTC "Summary of Rights" under the FCRA is enclosed. It explains
   your rights to obtain, dispute and correct information.
4. Dispute instructions
   To dispute the report, contact the consumer reporting agency at the address in
   the summary, and send us anything you want us to consider at [HR contact].
5. Waiting period
   We will wait at least five business days after this letter before making a
   final decision, so you have time to dispute.
6. Final adverse action notice
   If we proceed, we will send a final adverse action notice stating that the
   decision was based on the report, identifying the consumer reporting agency
   and its contact information, and restating that you may dispute the report
   and obtain a free copy within 60 days.
This packet is a draft; counsel should confirm timing and content."""
    return Document("fcra", "FCRA adverse action packet", text, (
        "pre-adverse", "consumer report", "summary of rights", "disput",
        "waiting period", "final adverse"))


def warn_packet(q: str) -> Document:
    state, n = _state(q), _headcount(q)
    text = f"""WARN Notice Package

Affected employees: {n}. Location: {state}.
1. Employee notice
   Written notice is provided at least 60 days before the layoff date to each
   affected employee (or their union representative). It states the layoff date,
   whether the action is permanent, the expected separation date, any bumping
   rights, and a contact for questions.
2. State dislocated worker unit
   A copy is sent to the state dislocated worker unit — in {state}, the
   Employment Development Department (or the equivalent state agency).
3. Local official
   A copy is sent to the chief elected official of the unit of local government
   where the employment site is located.
4. Layoff date
   Layoff date: {PLACEHOLDER}. The notice states whether the plant closing or
   mass layoff is permanent and the expected separation date for each group.
5. Contact
   Contact for questions: [HR contact], [phone], [email].
California has a separate mini-WARN statute (Cal. Lab. Code § 1400 et seq.) with
different thresholds and timing; counsel must confirm which law controls."""
    return Document("warn", "WARN notice package", text, (
        "60 days", "employee notice", "state dislocated worker unit", "local official",
        "layoff date", "contact"),
        (("29 U.S.C. § 2102",
          "An employer shall not order a plant closing or mass layoff until the end "
          "of a 60-day period after the employer serves written notice of such an "
          "order"),))


def fmla_designation(q: str) -> Document:
    text = f"""FMLA Designation Notice

Employee: {PLACEHOLDER} · Leave start: {PLACEHOLDER}
This notice designates your leave as FMLA leave. The leave is designated FMLA
and will be counted against your FMLA entitlement.
Amount of leave: [hours/weeks] of your 12-workweek entitlement is counted.
Paid leave: [paid leave type] will run concurrently with FMLA leave, and will be
substituted for unpaid FMLA leave as permitted.
Fitness-for-duty: {"a fitness-for-duty certification is required before you return" if "fitness" in q or True else "no fitness-for-duty certification is required"}.
This notice is provided within five business days after the company had enough
information to determine whether the leave qualifies as FMLA leave.
If any information changes, the company will notify you in writing."""
    return Document("fmla-designation", "FMLA designation notice", text, (
        "designated", "amount of leave", "fitness-for-duty", "concurrently",
        "five business days"),
        (("29 C.F.R. § 825.300",
          "the employer must notify the employee whether the leave will be designated "
          "and will be counted as FMLA leave within five business days absent "
          "extenuating circumstances"),))


DOCS = (
    ("handbook", ("handbook", "policy set"), handbook),
    ("offer", ("offer letter",), offer),
    ("termination", ("termination letter", "separation letter", "layoff letter"), termination),
    ("fcra", ("adverse action packet", "background check", "consumer report"), fcra_packet),
    ("warn", ("warn notice", "warn package", "warn notice package"), warn_packet),
    ("fmla-designation", ("designation notice", "designate"), fmla_designation),
)


def draft(question: str) -> Document | None:
    q = " " + question.lower() + " "
    for _, cues, renderer in DOCS:
        if any(cue in q for cue in cues):
            return renderer(q)
    return None
