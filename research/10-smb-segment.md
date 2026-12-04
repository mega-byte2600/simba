# 10 — SMB Segment Definition (1–500 employees)

Hard scope decision: **the product serves employers with 1–500 employees.**
Everything else — enterprise, law firms, employees — is either a later market or
a channel, not the customer. This document translates that constraint into
product, pricing, and benchmark decisions.

## 1. Who is actually in the segment

| Sub-band | Headcount | HR function | Typical footprint | Buying trigger |
|---|---|---|---|---|
| Micro | 1–19 | owner + office manager | 1 state | first hire, first termination, a complaint |
| Small | 20–99 | 1 HR generalist or fractional HR | 1–3 states | multi-state hire, leave request, handbook refresh |
| Lower mid | 100–500 | 1–3 HR people, no in-house counsel | 3–10 states | audit, charge, acquisition, WARN threshold |

Working assumptions to validate in EXP-1 (not established facts):

- Fewer than one in five employers in this band has any in-house lawyer.
- The HR function is 0.5–2 people, and employment law is a fraction of the job.
- Most operate in one state; multi-state complexity arrives with remote hires and
  expansion, not with headcount.
- The decision maker is the owner, COO, or HR director — often the same person
  who will use the product daily.

## 2. Why the segment is underserved

The incumbents are pulled upmarket or sideways:

- SixFifty sells to HR teams with enough document volume to justify a
  subscription, and its content depth is US multi-state.[1][2]
- ComplianceHR's expert systems assume a compliance function.[3]
- Mineral bundles human advisors and targets employers with a compliance
  budget.[4]
- Harvey/CoCounsel/Protégé are priced for lawyers.[5][21][22]
- HRIS assistants answer questions about *your data*, not about *the law*.[24][25]

The SMB HR generalist is left with Google, a professional association
membership, an insurance hotline, or a $400/hour call they are reluctant to
make. That is the gap.

## 3. Jobs ranked by (frequency × severity)

| Rank | Job | Why it wins | Product surface |
|---|---|---|---|
| 1 | "Can I do this?" (termination, leave, pay, discipline) | high frequency, high fear | conversational answer + elements |
| 2 | "Write it for me" (warning, termination letter, leave notice, offer) | immediate, tangible output | document generation |
| 3 | "Is my handbook current?" | annual pain, multi-state | monitor + required-element checklist |
| 4 | "What changed and what do I do?" | recurring, low effort to consume | change feed with action step |
| 5 | "Handle the follow-through" (post notice, collect acknowledgement, calendar deadline) | high value, low competition | tiered actions |

Rank 1 and 2 are the wedge. Rank 5 is the moat but cannot lead, because trust
is earned on answers first.

## 4. SMB-specific product constraints

1. **Time poverty.** A cited answer in under 30 seconds beats a perfect memo
   tomorrow. p95 ≤ 10s is a product requirement, not an engineering nicety.
2. **No legal literacy.** The UI must teach the analysis (elements, "what would
   change the answer") rather than expose doctrine.
3. **One person, many roles.** Memory of the company footprint matters more than
   per-user personalization.
4. **Price sensitivity with severe downside.** They will pay $100–$500/month to
   avoid a $50k mistake, but will not sign an annual enterprise contract to get
   there. Monthly, self-serve, cancel anytime.
5. **They cannot evaluate quality.** Trust proxies: citations, "attorney
   reviewed," a named reviewer, a published accuracy report, and a peer or
   consultant recommendation. This is why the benchmark is a commercial asset.
6. **Event-driven usage.** Usage spikes around a hire, a termination, a leave
   request, or a state expansion. Pricing must not punish the spike.

## 5. What this changes in the requirements

| Requirement | Change for SMB |
|---|---|
| F1 Ask | Default to the company's work states; ask for state only when unknown |
| F2 Analyze | Lead with "what to do", not a legal memo; show missing facts |
| F3 Draft | Short, plain-language templates; one-click DOCX; no legal drafting |
| F4 Monitor | Only jurisdictions where they employ people; max 5 alerts/month |
| F5 Act | Tier 3 approvals can be a single owner approval with a counsel escalation option |
| F6 Prove | Downloadable "decision record" the owner can hand to a lawyer or insurer |
| Non-goal | No candidate scoring, no employee-facing advice, no litigation prediction |
| Latency | p95 ≤ 10s for answers; ≤ 60s for a document |
| Pricing | $99–$299/month company subscription; actions metered or bundled |

## 6. SMB-specific benchmark implications

The seed set already encodes SMB facts: 1–500 headcount, `counsel: false`,
1–3 states, and questions that arrive at a 40-person company (FMLA coverage at
40 employees, final pay in CA, a first termination). Three additions for
loop 2:

1. **Threshold items.** Many SMB answers turn on a headcount threshold (FMLA 50,
   WARN 100, CA pay transparency 15, COBRA 20). The benchmark must test both
   sides of every threshold in the segment.
2. **"No in-house counsel" items.** The expected answer includes when to call a
   lawyer and what packet to hand over. A model that never escalates is wrong
   for this segment.
3. **Budget-constrained alternatives.** Gold answers should include the cheap
   compliant option ("use this state association template, then have counsel
   review once") where it exists, because that is what the customer will do.

## 7. Segment risks

- **Thin willingness to pay.** SMBs under-insure until an event; the product
  must be bought *before* the event, which is a marketing problem, not a
  feature problem.
- **Adverse selection.** The customers most likely to buy are the ones already
  in trouble; the product must not become a crisis hotline with legal exposure.
- **Channel conflict.** HR consultants and PEOs are the best distribution and
  the most likely to see the product as competition. Position as leverage
  (white-label, per-client seats) rather than replacement.
- **Support load.** A scared owner at 9pm on a Friday is not a scalable support
  model; the product needs a strong self-serve answer, a clear escalation path,
  and honest office hours.

## Sources

[1] https://www.sixfifty.com — sixfifty-home
[2] https://www.sixfifty.com/products/research — sixfifty-research
[3] https://www.littler.com/products-services/compliancehr — compliancehr
[4] https://mitratech.com/products/mineral-elite — mineral-elite
[5] https://www.harvey.ai/blog/ai-for-employment-law — harvey-employment
[21] https://legal.thomsonreuters.com/en/products/cocounsel-legal — cocounsel
[22] https://www.lexisnexis.com/en-us/products/protege.page — protege
[24] https://www.rippling.com/platform/ai — rippling-ai
[25] https://gusto.com/company-news/gus-ai-assistant — gusto-gus
