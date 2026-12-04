# 03 — MBA Curriculum and Textbook Content Model

## 1. Scope correction: "all Ivy League business schools"

Six of the eight Ivies have business schools: Harvard, Wharton (Penn), Columbia,
Cornell (SC Johnson), Dartmouth (Tuck), and Yale (SOM). Brown and Princeton have
neither graduate nor undergraduate business programs.[34]

That matters for the research plan: there are six curricula to study, not eight,
and only two of the six teach employment law as a dedicated MBA course in the
public catalogue (Wharton and Cornell's eCornell certificate). Harvard, Tuck,
Yale, and Columbia teach the managerial content — hiring, performance,
compensation, teams, structure — with law appearing as constraints inside cases
rather than as a doctrinal course.

## 2. What each school actually teaches (public catalogues)

### Harvard Business School — "Managing Human Capital"

HBS's course is explicitly for the "future general manager (not just the human
resource practitioner)" and is organized into seven modules:[13]

1. Hiring — what kind of people do I need, and how do I hire them?
2. Socialization — onboarding for success
3. Performance management — engagement and productivity
4. Compensation and rewards — incentives aligned to organizational need
5. Coaching, talent development, and exits — developing people and "letting go
   of those who are not contributing"
6. Structure — designing the group/division to make management easier
7. Reimagining human capital management — future-of-work trends

The course explicitly flags "big data," AI, and workplace technologies as the
forces reshaping these questions.[13] That module list is the best public
skeleton for an HR assistant's **lifecycle information architecture**: it is the
order in which HR work actually arrives.

### Wharton — LGST 8080 Employment Law (MBA)

Wharton is the only Ivy with a dedicated MBA employment-law course description
in the public catalogue. Its scope is a ready-made table of contents for the
legal knowledge base:[11]

- anti-discrimination, harassment, and retaliation law
- affirmative action and diversity initiatives
- pay equity law
- workplace leave and accommodation law
- wage and hour law
- the multi-jurisdiction problem: "Companies with a presence in multiple US
  jurisdictions must navigate and ensure compliance with all relevant laws
  enacted at the federal, state, and local levels. These laws are not always
  consistent with each other, which can create compliance challenges."[11]

It explicitly excludes immigration law and unionized labor law (NLRA), and
frames the output as "practical, business-focused solutions that are legally
compliant and fair to employees."[11] That exclusion list is a useful initial
product boundary — and a useful roadmap for v2.

### Cornell — Employment Law certificate (eCornell, ILR-adjacent)

Five-course sequence, useful as a competency map:[33]

1. Employment Law and Policy Issues — "a structured framework for analysis of
   workplace legal issues"
2. Equal Employment Opportunity and Employee Treatment Issues
3. Benefits, Compensation, Safety, and Other Legal Issues
4. Employment Laws Around the Globe
5. HR Policies in International Contexts

The first course's framing — a *framework for analysis* rather than a list of
rules — is the pedagogical stance the assistant should imitate: teach the user
the analysis, then answer the question.

### Dartmouth Tuck — Managing People (core)

Organizational-behavior core: motivation, interpersonal relations, individual
and group decision-making, team design and dynamics, social networks.[12] No
employment-law course surfaced in the public catalogue. Tuck is the user's own
institution, so this is also a practical partnership angle: a Tuck/Bridge
practicum around the evaluation harness.

### Yale SOM — core management course

Yale's core includes a course on aligning employees' work with organizational
goals: "Explore practical choices about jobs, hiring, development, evaluation,
rewards, and organizational structure, and consider how culture, diversity,
values, and ethics shape the employment relationship."[32] That sentence is a
compact statement of the strategic-HRM frame the assistant should speak.

### Columbia Business School

Columbia's MBA management curriculum is organized around leadership and
organizational courses (e.g. the LEAD core, "Managerial Negotiations," "The
Leader's Voice") rather than a standalone employment-law course; employment-law
content is not visible as a dedicated MBA course in the public listing we
reviewed. Treat this as "no dedicated course found," not "not taught."

### Textbooks used across these programs

The canonical US texts, verifiable at publisher level:

- **Bennett-Alexander, Hartman, Berkley, Daniels, Zucker & Kaplan, *Employment
  Law for Business*** (McGraw Hill, 2024 release). Managerial perspective on
  employment law and employment decisions — the standard business-school
  employment-law text.[15]
- **Dessler, *Human Resource Management*** (Pearson, 17th ed.) — the general HRM
  survey text, with employment-law content updated per edition.
- **Noe, Hollenbeck, Gerhart & Wright, *Human Resource Management: Gaining a
  Competitive Advantage*** (McGraw Hill) — strategic HRM text, strong on
  staffing, compensation, and employee relations.[68]
- Harvard Business Publishing's **Strategic Human Resource Management**
  collection — case-based teaching materials on job design, performance
  management, and workforce composition, i.e. the case canon rather than a
  textbook.[14]

Caveat: publisher catalogues confirm the books exist and their orientation;
they do not confirm adoption at any specific Ivy. Course-by-course textbook
adoption is not publicly verifiable at scale, and any claim otherwise would be
invented. What *is* verifiable is the course structure and the doctrinal scope
above.

## 3. Converting curriculum into a knowledge schema

The MBA content model is not a list of topics; it is a set of **decision
situations**. The assistant's ontology should mirror the decisions, with law
attached to each.

```
Employee lifecycle stage
├── Plan & structure      (HBS M6; Yale core)         → FLSA exemption, contractor status
├── Hire                  (HBS M1; Wharton)           → Title VII, ADEA, ADA, FCRA, ban-the-box,
│                                                       pay transparency, I-9, AEDT rules
├── Onboard & socialize   (HBS M2)                    → handbook acknowledgements, arbitration
│                                                       agreements, leave-policy notices
├── Pay & reward          (HBS M4; Wharton)          → FLSA overtime, state wage payment,
│                                                       pay equity, final paycheck, deductions
├── Manage performance    (HBS M3; Yale)              → progressive discipline, documentation,
│                                                       ADA interactive process, FMLA
├── Leave & accommodate   (Wharton; Cornell)          → FMLA, ADA, PWFA, PUMP, state leave,
│                                                       workers' comp, USERRA
├── Investigate & resolve (Harvey use case)           → harassment/discrimination investigations,
│                                                       retaliation risk, privilege, recordkeeping
├── Separate              (HBS M5)                    → WARN, final pay, COBRA, severance,
│                                                       releases, noncompete enforceability
└── Govern & update       (HBS M7; Cornell)           → policy maintenance, law-change monitoring,
                                                        training, audits
```

Each node needs four content objects:

| Object | Example | Source of truth |
|---|---|---|
| **Rule** | "Final paycheck due at separation" | Statute/regulation, with citation and effective date |
| **Test / elements** | "Employee must show: protected activity → adverse action → causal link" | Case law + agency guidance |
| **Artifact** | Policy, notice, letter, checklist | Human-authored template, state-specific |
| **Action** | Post notice, send letter, calendar deadline | Workflow definition with approval tier |

This is the same four-object split SixFifty implements commercially (research,
documents, updates, tracking)[1][2][20] and the same split ComplianceHR encodes
as expert systems.[3] Encoding it explicitly lets us add the two things they
lack: **element-level reasoning** (LegalReasoningBench-style)[64] and
**executed actions with audit**.[24]

## 4. What the MBA canon gets right, and what it misses

**Right:** the lifecycle framing; the managerial (not doctrinal) voice; the
insistence that multi-jurisdiction inconsistency is the core operational
problem;[11] the treatment of exits and performance management as legally dense,
not administrative.

**Misses:** state-and-local granularity (textbooks teach federal doctrine with
state examples); the operational reality of 50-state handbooks; agency-guidance
volatility; and the documentation/audit trail that a lawyer will demand after an
adverse action. Those become differentiators, not curriculum.

## 5. Content acquisition plan

1. License two survey texts (Bennett-Alexander; Noe et al.) for structure and
   terminology mapping only — not as an answer corpus.
2. Build the answer corpus from **primary law**: eCFR, Federal Register, state
   statutes/regulations, court opinions (CourtListener), agency guidance and
   FAQs (DOL, EEOC, state agencies).[39][40][41]
3. Commission human-authored artifacts (policies, notices, letters) with named
   reviewer and jurisdiction tags — the SixFifty model.[20]
4. Map every artifact to the lifecycle node and the rule(s) it satisfies, so the
   assistant can answer "why does this clause exist?" — the question that
   distinguishes a tool from a colleague.

## Sources

[1] https://www.sixfifty.com — sixfifty-home
[2] https://www.sixfifty.com/products/research — sixfifty-research
[3] https://www.littler.com/products-services/compliancehr — compliancehr
[11] https://lgst.wharton.upenn.edu/programs/mba/course-descriptions — wharton-lgst-mba
[12] https://tuck.dartmouth.edu/courses/mgmt-mp — tuck-mp
[13] https://www.hbs.edu/faculty/Pages/item.aspx?teaching=205 — hbs-managing-human-capital
[14] https://hbsp.harvard.edu/catalog/collections/human-resources — hbsp-hr-collection
[15] https://www.mheducation.com/highered/product/employment-law-for-business-bennett-alexander.html — mcgraw-employment-law
[20] https://www.sixfifty.com/products/ai-powered-legal-updates — sixfifty-legal-updates
[24] https://www.rippling.com/platform/ai — rippling-ai
[32] https://som.yale.edu/programs/mba/curriculum/year-1-core — yale-core
[33] https://ecornell.cornell.edu/certificates/human-resources/employment-law — cornell-employment-cert
[34] https://en.wikipedia.org/wiki/List_of_Ivy_League_business_schools — ivy-bschools
[39] https://www.ecfr.gov/developers/documentation/api/v1 — ecfr-api
[40] https://www.federalregister.gov/developers/documentation/api/v1 — federalregister-api
[41] https://www.courtlistener.com — courtlistener
[64] https://arxiv.org/abs/2611.37706 — legalreasoningbench
[68] https://www.mheducation.com/highered/product/human-resource-management-gaining-a-competitive-advantage-noe.html — noe-hrm
