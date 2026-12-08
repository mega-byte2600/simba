# What HR work actually arrives — ranked workflows for a 1–500 employer

Status: research note, 2026-12-08. Sources are linked inline. Where a number is
an inference it is labelled `[inferred]`; nothing here is presented as a measured
SMB frequency table because no public one exists.

## Bottom line

Workday publishes the *taxonomy* of HR work, not a frequency table. Its own
documentation names three business processes as "the most commonly used" —
**Hire**, **Propose Compensation for Hire**, **Change Organization Assignments** —
and ships **more than 850 preconfigured business processes** across staffing,
compensation, absence, talent, personal data and contact information. That is a
map of the work, not a count of it.

The only public counts are adjacent: BLS turnover (how often hires and exits
happen), HR Acuity employee-relations volume (how often conduct/performance cases
happen), ScottMadden direct-access rates (which transactions employers let
employees self-serve), and HR service-delivery surveys (how often employees ask
for help at all). Combining those gives a defensible ordering for a 1–500
employer, with the middle of the table inferred.

The ordering matters less than the conclusion: **the highest-volume work is
transactional and is already owned by payroll/time systems. Simba's value is in
the decision inside those workflows, not in replacing the system of record.**

## What Workday actually says

- The Business Process Framework datasheet claims **850+ preconfigured business
  processes**, and says the framework is "most commonly used for approvals".
  [source](https://www.workday.com/content/dam/web/en-us/documents/datasheets/workday-business-process-framework.pdf)
- The HCM Core administrator manual states that **Hire, Propose Compensation for
  Hire, and Change Organization Assignments** are "the most commonly used
  business process types in Workday HCM."
  [source](https://doc.workday.com/workday-education/en-us/course-manuals/hcm-core-for-administrators/business-process-framework.html)
- The documented HCM process families are: staffing (Create Position, Job
  Requisition, Hire, Change Job, Termination), compensation (merit, bonus, stock,
  benefits, retirement), time off/leave (Request Time Off, Correct Time Off,
  Request Leave of Absence, Request Return from Leave), talent (Start Disciplinary
  Action), personal data, and contact information.
  [source](https://doc.workday.com/workday-education/en-us/course-manuals/hcm-core-for-administrators/prepare-for-hire.html)
- Change Job explicitly covers demotions, lateral moves, location changes,
  promotions, transfers and job-data changes — i.e. the whole middle of the
  employee lifecycle.
  [source](https://doc.workday.com/admin-guide/en-us/human-capital-management/staffing/change-job/new-change-job/efm1544471846616.html)
- Absence has exactly four delivered processes: Request Time Off, Correct Time
  Off, Request Leave of Absence, Request Return from Leave.
  [source](https://doc.workday.com/workday-education/en-us/course-manuals/absence-for-administrators/absence-management-business-processes.html)

What Workday does **not** publish: transaction counts per process type, or a
ranked list by volume. That data sits inside customer tenants and Workday's own
benchmarks, not in public docs. Anyone claiming a public Workday frequency
ranking is inventing it.

## Frequency evidence that does exist

| Source | What it measures | Number used here |
|---|---|---|
| BLS JOLTS, May 2026 | hires and separations, all US employers | hires **3.3%/month**, separations **3.2%/month** → ~40 hires and ~38 exits per 100 employees per year. [source](https://www.bls.gov/opub/ted/2026/job-openings-unchanged-at-7-6-million-in-may-2026.htm) |
| HR Acuity, 10th ER benchmark (274 US orgs, ≥1,000 employees, 2025) | employee-relations cases per 1,000 employees | **145.5 total**: performance 50.1, policy 35.2, behavioral 29.2, discrimination/harassment/retaliation 15.5, agency charges 1.7. [source](https://www.hracuity.com/resources/research/employee-relations-benchmark-study/) |
| ScottMadden HR shared services benchmark | which transactions employers expose to employee self-service | personal data changes **60%**, payroll requests **54%**, benefits **53%**, training **50%**. [source](https://www.scottmadden.com/content/uploads/2022/01/ScottMadden-2023-HRSS-Benchmark-Highlights-1.pdf) |
| SHRM CHRO benchmarking, 2025 | HR staffing | **1.98 HR employees per 100 employees**, up from 1.58 in 2017. [source](https://www.shrm.org/executive-network/insights/more-support-for-hr--talent--chro-benchmarking-survey-insights-) |
| Applaud, State of HR Service 2026 (UK, 2,000+ staff) | demand frequency | **79% seek HR help monthly**, **3.6 needs/month**. [source](https://www.applaudhr.com/blog/trends/the-2026-state-of-hr-service-report-five-shifts-and-the-statistics-behind-them) |
| Customertimes Employee Service Report 2026 | tiering and request suitability | tier 0/1 lookups, balances and how-to are the bulk of volume; leave balance, payslip copy, employment letter score as fully self-serviceable. [source](https://www.customertimes.com/employee-service-report-2026) |

Notes on scope: HR Acuity's sample is ≥1,000 employees (vendor-run study);
ScottMadden's is enterprise shared-services; Applaud's is UK. The BLS rates are
the only all-employer numbers. Treat the SMB figures below as extrapolations from
those rates plus headcount arithmetic, not as survey results.

## Ranked workflows, 1–500 employees

`events/100 employees/yr` = expected annual occurrences. `[inferred]` marks a
rate that comes from an assumption (typically 1–5 events per employee per year)
rather than a published count.

| # | Workflow | Events/100/yr | Basis | Legal consequence if wrong |
|---|---|---|---|---|
| 1 | Time off request / balance / correction | ~400 `[inferred]` | 4 requests per employee per year; Workday self-service BPs | Low–medium (accrual, leave interplay) |
| 2 | Pay questions and pay changes: payslip, pay error, bank details, merit/bonus change | ~300 `[inferred]` | 3 per employee per year; 54% payroll self-service | High (final pay, deductions, equal pay) |
| 3 | Policy and handbook questions | ~120 `[inferred]` | 1.2 per employee per year; policy is #2 ER category | Medium–high (handbook is evidence in claims) |
| 4 | Records and letters: employment verification, address/name change, status letters | ~60 `[inferred]` | 0.6 per employee per year; 60% personal-data self-service | Medium (verification fraud, I-9) |
| 5 | Onboarding / hire | ~40 | BLS hires 3.3%/month × 12 | High (I-9, W-4, state notices, handbook ack) |
| 6 | Termination / offboarding | ~38 | BLS separations 3.2%/month × 12 | Very high (final pay, COBRA, WARN, UI) |
| 7 | Benefits enrollment and life events | ~25 `[inferred]` | annual open enrollment + QLEs; 53% benefits self-service | High (QLE windows, COBRA, 401k) |
| 8 | Job change: promotion, transfer, manager/location change | ~15 `[inferred]` | 15% of headcount per year; Workday Change Job | High (pay transparency, exemption status) |
| 9 | Recruiting / requisition | ~15 `[inferred]` | roughly one requisition per hire | Medium (FCRA, ban-the-box, pay ranges) |
| 10 | Leave of absence administration | ~12 `[inferred]` | ~12% of employees per year; four Workday BPs | Very high (FMLA, ADA, state leave, designation deadlines) |
| 11 | Compliance events: postings, training, EEO-1, OSHA 300, wage notices | ~12 `[inferred]` | annual/quarterly cycles | High (penalties, audits) |
| 12 | Performance documentation and corrective action | ~5.0 | HR Acuity performance 50.1/1,000 | High (discipline consistency, retaliation) |
| 13 | Employee-relations cases and investigations | ~4.5 | HR Acuity behavioral 29.2 + D/H/R 15.5 per 1,000 | Very high (EEOC charges: 88,201 in FY2025) |
| 14 | Accommodation requests | ~1 `[inferred]` | ~1% of employees per year | Very high (ADA interactive process) |
| 15 | Immigration / visa matters | <1 `[inferred]` | role-dependent | High but narrow |

Two sanity checks on the ordering. Workday's "most commonly used" callout is
about which processes customers **configure**, not which fire most often — Hire
is configured by every customer once and then runs at turnover rate, while time
off fires constantly. And the top four rows are exactly the categories ScottMadden
shows employers already push to self-service, which is independent evidence that
they are the high-volume ones.

## What this means for Simba

Do not build a time-tracking, payroll or benefits system of record. Those are
won by incumbents and the work is transactional. Build the **decision layer** for
the workflows where a wrong answer has a legal consequence and a citation can be
produced. Ranked by volume × consequence × our ability to cite today:

1. **Termination / final pay** (38/100/yr, very high risk). Only CA §201 is in
   corpus today. Needs the other large states' final-pay rules and a state-aware
   checklist. Highest-value gap.
2. **Leave of absence** (12/100/yr, very high risk). FMLA eligibility and the
   5-business-day designation notice are in corpus; state leave and ADA
   interaction are not. The four Workday BPs map directly onto a checklist.
3. **Onboarding** (40/100/yr, high risk). I-9 timing, W-4, state new-hire
   reporting, pay notices, handbook acknowledgment. Documents exist; the
   state-by-state notices do not.
4. **Job change / pay change** (15/100/yr, high risk). Pay-transparency and
   exemption-status questions are citation-shaped and unserved.
5. **ER documentation** (5/100/yr, very high risk). Performance and investigation
   records are Gate B/Gate A work: AI prepares, a person decides. This is where
   the EU AI Act boundary and US state AI laws bite — do not automate the decision.
6. **Benefits life events** (25/100/yr). QLE windows and COBRA notices; document
   templates only, no plan administration.

Explicit non-goals: time-off balances, payroll calculation, benefits enrollment
transactions, recruiting ATS. Answer questions about them; do not become the
system that holds the balance.

Validation: the ranking above is a hypothesis until design partners' actual
request logs are labelled with these 15 categories. The instrument is a one-page
taxonomy + counts from last quarter's inbox. Until that exists, treat rows 5–15
as informed guesses, not facts.

## Sources

- Workday BPF datasheet — 850+ processes: https://www.workday.com/content/dam/web/en-us/documents/datasheets/workday-business-process-framework.pdf
- Workday HCM Core manual, Business Process Framework: https://doc.workday.com/workday-education/en-us/course-manuals/hcm-core-for-administrators/business-process-framework.html
- Workday HCM Core manual, Prepare for Hire (process families): https://doc.workday.com/workday-education/en-us/course-manuals/hcm-core-for-administrators/prepare-for-hire.html
- Workday Absence Management business processes: https://doc.workday.com/workday-education/en-us/course-manuals/absence-for-administrators/absence-management-business-processes.html
- Workday Change Job setup considerations: https://doc.workday.com/admin-guide/en-us/human-capital-management/staffing/change-job/new-change-job/efm1544471846616.html
- BLS JOLTS, May 2026: https://www.bls.gov/opub/ted/2026/job-openings-unchanged-at-7-6-million-in-may-2026.htm
- HR Acuity 10th Annual ER Benchmark Study: https://www.hracuity.com/resources/research/employee-relations-benchmark-study/
- ScottMadden HR Shared Services Benchmark Highlights: https://www.scottmadden.com/content/uploads/2022/01/ScottMadden-2023-HRSS-Benchmark-Highlights-1.pdf
- SHRM CHRO benchmarking 2025: https://www.shrm.org/executive-network/insights/more-support-for-hr--talent--chro-benchmarking-survey-insights-
- Applaud State of HR Service 2026: https://www.applaudhr.com/blog/trends/the-2026-state-of-hr-service-report-five-shifts-and-the-statistics-behind-them
- Customertimes Employee Service Report 2026: https://www.customertimes.com/employee-service-report-2026
- EU AI Act Annex III (employment decisions as high-risk): https://ai-act-service-desk.ec.europa.eu/en/ai-act/annex-3
