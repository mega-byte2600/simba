"""Ranked HR workflow catalog for employers with 1-500 employees.

The ordering and the evidence behind it are documented in
docs/RESEARCH-HR-WORKFLOWS.md. This module is the machine-readable copy so the
API, the CLI and the demo can route a question to the workflow it belongs to
instead of treating every question as a one-off.

Fields that matter:

  annual_events_per_100  expected occurrences per 100 employees per year
  basis                  "bls" | "benchmark" | "inferred" (see the research note)
  build                  "decision"  we answer and draft for this workflow
                         "answer-only"  high volume, transactional; answer, never
                                        become the system of record
                         "none"      out of scope for now
  priority               1 = next build target, higher = later, 0 = not building
  authority_ids          corpus ids that currently ground this workflow
  required_facts         matter facts without which a plan must block and name
                         the fact instead of guessing
  gaps                   (item, authority needed) pairs: what the workflow
                         cannot yet date or decide because the source is not in
                         the corpus. Empty means nothing known is missing.

`route` matches keywords on word boundaries: "warn" must not fire on "warning",
"ada" must not fire on "Canada". Longest matched phrase breaks ties.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Workflow:
    id: str
    rank: int
    name: str
    annual_events_per_100: int
    basis: str
    consequence: str
    owner: str
    steps: tuple[str, ...]
    documents: tuple[str, ...]
    authority_ids: tuple[str, ...]
    build: str
    priority: int
    status: str
    keywords: tuple[str, ...]
    required_facts: tuple[str, ...] = ()
    gaps: tuple[tuple[str, str], ...] = ()

    def to_dict(self) -> dict:
        d = asdict(self)
        for key in ("steps", "documents", "authority_ids", "keywords", "required_facts"):
            d[key] = list(d[key])
        d["gaps"] = [{"item": item, "needs": needs} for item, needs in self.gaps]
        return d


CATALOG: tuple[Workflow, ...] = (
    Workflow(
        id="time-off",
        rank=1,
        name="Time off request, balance and correction",
        annual_events_per_100=400,
        basis="inferred",
        consequence="Low to medium: accrual errors and leave interplay",
        owner="manager / HR admin",
        steps=(
            "Confirm plan, accrual and eligibility",
            "Request or correct the absence",
            "Route approval; check threshold and occurrence rules",
            "Record the entry; reconcile against pay period",
        ),
        documents=(),
        authority_ids=("ecfr-29-825-104", "ecfr-29-825-300"),
        build="answer-only",
        priority=0,
        status="partial",
        keywords=("time off", "pto", "vacation", "sick day", "sick leave",
                  "accrual", "absence balance"),
        required_facts=(),
        gaps=(("state paid sick leave and accrual rules",
               "state paid-leave statute (not ingested)"),),
    ),
    Workflow(
        id="pay-change",
        rank=2,
        name="Pay questions and pay changes",
        annual_events_per_100=300,
        basis="inferred",
        consequence="High: final pay, deductions, equal pay",
        owner="payroll / HR admin",
        steps=(
            "Identify the pay event (payslip, error, bank change, merit, bonus)",
            "Check the legal constraint for the state and worker type",
            "Approve and record the change",
            "Issue the notice or corrected statement",
        ),
        documents=("separation-letter",),
        authority_ids=("ca-lab-201", "ny-lab-191", "ecfr-29-541-100",
                       "ecfr-29-541-600"),
        build="answer-only",
        priority=0,
        status="partial",
        keywords=("payslip", "paycheck", "final pay", "bank details", "direct deposit",
                  "raise", "merit", "bonus", "deduction", "pay error", "wage statement"),
        required_facts=("pay_event",),
        gaps=(("state deduction and pay-statement rules",
               "state wage statute (not ingested)"),),
    ),
    Workflow(
        id="policy-question",
        rank=3,
        name="Policy and handbook questions",
        annual_events_per_100=120,
        basis="inferred",
        consequence="Medium to high: the handbook is evidence in claims",
        owner="HR",
        steps=(
            "Find the controlling policy and the law behind it",
            "Answer with the citation and the as-of date",
            "Flag where the handbook is silent or contradicts the law",
            "Queue the handbook update",
        ),
        documents=("handbook-policy",),
        authority_ids=("usc-42-2000e", "ecfr-29-1604-11", "usc-29-2612"),
        build="decision",
        priority=3,
        status="shipped",
        keywords=("policy", "handbook", "dress code", "attendance policy",
                  "code of conduct"),
        required_facts=(),
        gaps=(("state and local policy overlays",
               "state/local statute (not ingested)"),),
    ),
    Workflow(
        id="records-letters",
        rank=4,
        name="Records and letters: verification, name/address change",
        annual_events_per_100=60,
        basis="inferred",
        consequence="Medium: verification fraud, I-9 consistency",
        owner="HR admin",
        steps=(
            "Verify the requester and the permitted content",
            "Pull the record of truth",
            "Generate the letter or apply the change",
            "File the request and the response",
        ),
        documents=(),
        authority_ids=(),
        build="decision",
        priority=6,
        status="missing",
        keywords=("employment verification", "verification letter", "address change",
                  "name change", "proof of employment"),
        required_facts=("request_type",),
        gaps=(("permitted content and I-9 retention",
               "8 C.F.R. § 274a.2 (not ingested)"),),
    ),
    Workflow(
        id="onboarding",
        rank=5,
        name="Onboarding and hire",
        annual_events_per_100=40,
        basis="bls",
        consequence="High: I-9, W-4, state notices, handbook acknowledgment",
        owner="HR admin",
        steps=(
            "Send offer and collect acceptance",
            "Complete I-9 within three business days of start",
            "Collect W-4 and state withholding",
            "Issue state new-hire and pay notices",
            "Collect handbook acknowledgment",
            "Enroll in benefits within the plan window",
        ),
        documents=("offer-letter", "handbook-policy"),
        authority_ids=("ecfr-29-541-100", "ecfr-29-541-600"),
        build="decision",
        priority=2,
        status="partial",
        keywords=("onboarding", "new hire", "i-9", "w-4", "offer letter", "first day",
                  "new employee paperwork"),
        required_facts=("start_date",),
        gaps=(("Form I-9 timing and retention",
               "8 C.F.R. § 274a.2 (not ingested)"),
              ("state new-hire reporting and pay notices",
               "state new-hire statute (not ingested)")),
    ),
    Workflow(
        id="termination",
        rank=6,
        name="Termination and offboarding",
        annual_events_per_100=38,
        basis="bls",
        consequence="Very high: final pay, COBRA, WARN, unemployment",
        owner="HR + payroll",
        steps=(
            "Confirm the separation type and the decision record",
            "Check WARN and mass-layoff exposure",
            "Compute and time final pay for the state",
            "Issue COBRA and benefits notices",
            "Recover property and revoke access",
            "Document the file",
        ),
        documents=("separation-letter", "fcra-adverse-action", "warn-package"),
        authority_ids=("ca-lab-201", "ny-lab-191", "usc-29-2102", "usc-29-2101",
                       "usc-29-1161"),
        build="decision",
        priority=1,
        status="partial",
        keywords=("termination", "terminate", "fire", "layoff", "lay off",
                  "reduction in force", "rif", "warn", "severance",
                  "final paycheck", "separation", "offboarding", "cobra"),
        required_facts=("termination_date", "state"),
        gaps=(("COBRA election notice deadline",
               "29 U.S.C. § 1166 (not ingested)"),
              ("state final-pay rules outside CA and NY",
               "state wage statute (not ingested)"),
              ("separation-agreement release rules (OWBPA)",
               "29 U.S.C. § 626(f) (not ingested)")),
    ),
    Workflow(
        id="benefits",
        rank=7,
        name="Benefits enrollment and life events",
        annual_events_per_100=25,
        basis="inferred",
        consequence="High: QLE windows, COBRA, 401(k)",
        owner="benefits broker / HR",
        steps=(
            "Identify the event and its window",
            "Confirm eligible dependents and plan rules",
            "Submit the election",
            "Confirm payroll deduction and carrier file",
        ),
        documents=(),
        authority_ids=("usc-29-1161",),
        build="answer-only",
        priority=0,
        status="partial",
        keywords=("benefits", "open enrollment", "qualifying life event", "qle",
                  "health insurance", "401k", "cobra election"),
        required_facts=("event_date",),
        gaps=(("COBRA notice deadlines",
               "29 U.S.C. § 1166 (not ingested)"),
              ("qualifying-life-event window",
               "26 C.F.R. § 54.9801-6 (not ingested)")),
    ),
    Workflow(
        id="job-change",
        rank=8,
        name="Job change: promotion, transfer, manager or location change",
        annual_events_per_100=15,
        basis="inferred",
        consequence="High: pay transparency, exemption status, immigration",
        owner="HR + manager",
        steps=(
            "Document the business reason and the change",
            "Check exemption and pay-transparency rules",
            "Issue the change letter with new terms",
            "Update payroll, benefits and systems access",
        ),
        documents=("offer-letter",),
        authority_ids=("ecfr-29-541-100", "ecfr-29-541-600"),
        build="decision",
        priority=4,
        status="missing",
        keywords=("promotion", "transfer", "job change", "new manager", "relocation",
                  "title change", "exempt", "salary increase"),
        required_facts=(),
        gaps=(("state pay-transparency rules",
               "state pay-transparency statute (not ingested)"),),
    ),
    Workflow(
        id="recruiting",
        rank=9,
        name="Recruiting and requisition",
        annual_events_per_100=15,
        basis="inferred",
        consequence="Medium: FCRA, ban-the-box, pay-range posting",
        owner="manager / recruiter",
        steps=(
            "Open the requisition with an approved pay range",
            "Post where the state requires a range",
            "Screen with consistent criteria",
            "Run background checks with FCRA notices",
            "Make the offer",
        ),
        documents=("fcra-adverse-action", "offer-letter"),
        authority_ids=("usc-42-2000e",),
        build="decision",
        priority=7,
        status="partial",
        keywords=("job posting", "requisition", "background check", "hiring",
                  "recruit", "applicant", "pay range"),
        required_facts=(),
        gaps=(("FCRA background-check notices",
               "15 U.S.C. § 1681 (not ingested)"),
              ("state pay-range posting rules",
               "state pay-transparency statute (not ingested)")),
    ),
    Workflow(
        id="leave",
        rank=10,
        name="Leave of absence administration",
        annual_events_per_100=12,
        basis="inferred",
        consequence="Very high: FMLA, ADA, state leave, designation deadlines",
        owner="HR",
        steps=(
            "Determine eligibility (employer, tenure, hours)",
            "Send the eligibility and rights notice",
            "Collect medical certification within the deadline",
            "Designate leave within five business days",
            "Track intermittent and reduced-schedule use",
            "Manage return to work and reinstatement",
        ),
        documents=("fmla-designation",),
        authority_ids=("ecfr-29-825-110", "ecfr-29-825-300", "ecfr-29-825-305",
                       "usc-29-2612", "usc-42-12112"),
        build="decision",
        priority=2,
        status="partial",
        keywords=("fmla", "leave of absence", "medical leave", "parental leave",
                  "disability leave", "return to work", "intermittent leave"),
        required_facts=("leave_request_date",),
        gaps=(("ADA interactive-process detail",
               "29 C.F.R. § 1630.2(o) (not ingested)"),
              ("state leave and paid-family-leave rules",
               "state leave statute (not ingested)")),
    ),
    Workflow(
        id="compliance-calendar",
        rank=11,
        name="Compliance calendar: postings, training, filings",
        annual_events_per_100=12,
        basis="inferred",
        consequence="High: penalties and audit findings",
        owner="HR",
        steps=(
            "Maintain the federal and state posting set",
            "Run required training and keep completion records",
            "File EEO-1, OSHA 300A and state reports on time",
            "Track wage notices and pay statement requirements",
        ),
        documents=(),
        authority_ids=(),
        build="decision",
        priority=8,
        status="missing",
        keywords=("eeo-1", "osha 300", "posting", "compliance training", "filing",
                  "wage notice", "reporting deadline"),
        required_facts=(),
        gaps=(("EEO-1 filing threshold and deadline",
               "29 C.F.R. § 1602.7 (not ingested)"),
              ("OSHA 300 recordkeeping",
               "29 C.F.R. § 1904 (not ingested)"),
              ("workplace posting requirements",
               "29 C.F.R. § 1601.30 (not ingested)")),
    ),
    Workflow(
        id="performance-docs",
        rank=12,
        name="Performance documentation and corrective action",
        annual_events_per_100=5,
        basis="benchmark",
        consequence="High: discipline consistency, retaliation exposure",
        owner="manager + HR",
        steps=(
            "Separate performance from conduct",
            "Check for protected activity or leave history",
            "Write the record with facts, dates and expectations",
            "Deliver with the employee and file acknowledgment",
        ),
        documents=(),
        authority_ids=("ecfr-29-1625-2",),
        build="decision",
        priority=5,
        status="missing",
        keywords=("performance improvement", "pip", "write-up", "warning letter",
                  "corrective action", "discipline", "documentation"),
        required_facts=(),
        gaps=(("FMLA retaliation standard",
               "29 U.S.C. § 2615 (not ingested)"),),
    ),
    Workflow(
        id="employee-relations",
        rank=13,
        name="Employee-relations cases and investigations",
        annual_events_per_100=5,
        basis="benchmark",
        consequence="Very high: EEOC charges, retaliation, privilege",
        owner="HR lead / counsel",
        steps=(
            "Restrict access and open a case",
            "Plan the investigation and preserve evidence",
            "Interview and document",
            "Determine findings and remediation",
            "Close with a written record",
        ),
        documents=(),
        authority_ids=("usc-42-2000e", "ecfr-29-1604-11"),
        build="decision",
        priority=5,
        status="missing",
        keywords=("harassment", "discrimination", "investigation", "complaint",
                  "retaliation", "grievance", "hostile work environment"),
        required_facts=(),
        gaps=(("charge-response deadline",
               "29 C.F.R. § 1601.13 (not ingested)"),
              ("records-preservation rule",
               "29 C.F.R. § 1602.14 (not ingested)")),
    ),
    Workflow(
        id="accommodation",
        rank=14,
        name="Accommodation requests",
        annual_events_per_100=1,
        basis="inferred",
        consequence="Very high: ADA interactive process",
        owner="HR",
        steps=(
            "Acknowledge the request and start the interactive process",
            "Request only the medical information needed",
            "Evaluate accommodations and undue hardship",
            "Document the decision and any alternative",
        ),
        documents=(),
        authority_ids=("usc-42-12111", "usc-42-12112"),
        build="decision",
        priority=5,
        status="missing",
        keywords=("accommodation", "ada", "reasonable accommodation",
                  "interactive process", "disability"),
        required_facts=("employees",),
        gaps=(("state disability-accommodation rules",
               "state civil-rights statute (not ingested)"),),
    ),
    Workflow(
        id="immigration",
        rank=15,
        name="Immigration and visa matters",
        annual_events_per_100=1,
        basis="inferred",
        consequence="High but narrow: work authorization, I-9 reverification",
        owner="HR + counsel",
        steps=(
            "Confirm work authorization and expiry",
            "Track sponsorship and filing deadlines",
            "Reverify before expiry",
        ),
        documents=(),
        authority_ids=(),
        build="decision",
        priority=9,
        status="missing",
        keywords=("visa", "h-1b", "work authorization", "sponsorship",
                  "i-9 reverification", "e-verify"),
        required_facts=("work_authorization_expiry",),
        gaps=(("I-9 completion and re-verification",
               "8 C.F.R. § 274a.2 (not ingested)"),
              ("sponsorship filing deadlines",
               "8 U.S.C. § 1101 et seq. (not ingested)")),
    ),
)

_BY_ID = {w.id: w for w in CATALOG}


def catalog() -> list[Workflow]:
    """All workflows in frequency order."""
    return sorted(CATALOG, key=lambda w: w.rank)


def get(workflow_id: str) -> Workflow | None:
    return _BY_ID.get(workflow_id)


def build_targets() -> list[Workflow]:
    """Workflows we intend to answer and draft for, in priority order."""
    return sorted((w for w in CATALOG if w.build == "decision"), key=lambda w: w.priority)


def _pattern(keyword: str) -> re.Pattern[str]:
    return re.compile(rf"(?<![a-z0-9]){re.escape(keyword)}(?![a-z0-9])")


def route(text: str) -> Workflow | None:
    """Best-effort mapping from a question or task title to a workflow.

    Word-boundary keyword scoring, longest phrase wins. Returns None rather than
    guessing when nothing matches.
    """
    low = (text or "").lower()
    best: tuple[int, int, Workflow] | None = None
    for w in CATALOG:
        matched = [k for k in w.keywords if _pattern(k).search(low)]
        if not matched:
            continue
        hits = len(matched)
        longest = max(len(k) for k in matched)
        score = hits * 100 + longest
        if best is None or score > best[0]:
            best = (score, -w.rank, w)
    return best[2] if best else None
