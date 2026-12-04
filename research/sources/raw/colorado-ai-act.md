## What is the Colorado AI Act?

"Colorado AI Act" is the common name for [Senate Bill 24-205](https://leg.colorado.gov/bills/sb24-205), signed on May 17, 2024. It would have required developers and deployers of high-risk AI systems to use reasonable care against algorithmic discrimination, with risk programs, impact assessments and reports to the attorney general. Its duties were due to start on February 1, 2026. A special session bill, [SB 25B-004](https://leg.colorado.gov/bills/sb25b-004), moved that to June 30, 2026.

Before that date, Colorado passed a law to repeal and replace it. [SB 26-189](https://leg.colorado.gov/bills/sb26-189), signed on May 14, 2026, rewrites the same part of the state's consumer protection law as a narrower law on [automated decision-making](https://venpo.com/glossary/automated-decision-making) technology (ADMT). The repeal and the new duties take effect on January 1, 2027, and the law applies to consequential decisions made on or after that date. Until then SB 24-205 stays on the books, but the attorney general cannot enforce it (see the status below).

### What SB 26-189 requires

The [signed act](https://leg.colorado.gov/bill_files/116489/download) covers ADMT that materially influences a consequential decision: one about a person's access to, eligibility for or pay in education, employment, housing, financial or lending services, insurance, health care, or essential government services. "Consumer" includes employees and Colorado job applicants. Advertising, search, routine scheduling and tools that only summarize or organize information for a human, without scoring or ranking anyone, are left out.

- **Developers** (companies that build or sell covered tools) must give deployers documentation on intended and harmful uses, training data, known limits and human review, and tell them about material updates.
- **Deployers** (companies that use the tools) must give a clear notice before using one in a decision and, after an adverse outcome, a plain-language explanation within 30 days.
- **People** who get an adverse outcome can ask to correct inaccurate personal data and, "to the extent commercially reasonable," for meaningful human review and reconsideration of the decision.
- **Both sides** keep compliance records for at least three years.

Only the attorney general enforces it, as a deceptive trade practice. There is no new private right of action. Until January 1, 2030, the attorney general must first allow 60 days to cure where a cure is possible, unless a violation was knowing or repeated.

### Status as of October 2026

The attorney general must adopt rules on the post-decision notices and human review by January 1, 2027. The Colorado Department of Law filed proposed rules on August 11, 2026, released an interim draft on October 6 and held its rulemaking hearing on October 26, 2026, taking written comments until the end of that day. As of October 31, 2026, its [rulemaking page](https://coag.gov/ai/) showed no final rules yet.

Separately, xAI sued the attorney general over SB 24-205 in April 2026 (X. AI LLC v. Weiser, in the federal district court for Colorado). On April 27, 2026, on a joint motion by both sides, the court [ordered](https://www.courtlistener.com/docket/73171074/x-ai-llc-v-weiser/) that the attorney general will not start enforcement, including investigations, of SB 24-205 or the law replacing it until 14 days after the court rules on a preliminary injunction motion that xAI is to file within 28 days of the final rules. The legislature's [final fiscal note](https://leg.colorado.gov/bill_files/117715/download) sums this up as no enforcement until rulemaking is complete and the court rules.

## What it looks like in a vendor's terms

The new law reads vendor paperwork closely. A developer's duties and its share of discrimination liability depend on how its tool was "intended, documented, marketed, advertised, configured, or contracted" to be used. That makes the [acceptable use policy](https://venpo.com/glossary/acceptable-use-policy) and [AI terms](https://venpo.com/glossary/ai-terms) part of the picture. A typical clause reads like this:

> You may not use the Services to make, or as a substantial factor in making, decisions about a person's employment, credit, housing, insurance, education or access to health care or government services, unless we have agreed to that use in writing.

- **"You may not use"**: a use the vendor did not intend. The law does not hold the vendor liable for that use and, if the vendor gave its documentation, it does not limit your liability as deployer for it.
- **"Employment, credit, housing"**: the list tracks the law's covered areas.
- **"Unless we have agreed"**: a vendor that does sell for these uses takes on the developer duties.

The law also settles some terms for the parties. A tool that talks to people in natural language falls outside the definition if it is not meant for consequential decisions and its acceptable use policy bans using its content in one. And a contract term that purports to indemnify, defend or [hold harmless](https://venpo.com/glossary/hold-harmless) a developer or deployer against discrimination damages caused by its own acts is void, with a narrow exception for uses the developer never intended. Watch [indemnification](https://venpo.com/glossary/indemnification) clauses for this.

Vendor policies already draw lines like these. Venpo flagged that [Anthropic will let AI approve a claim without a human, but not deny one](https://venpo.com/blog/anthropic-will-let-ai-approve-a-claim-without-a-human-but-not-deny-one).

## Why it matters to you

A small SaaS company can become a deployer through its own hiring. If an applicant-screening or HR tool scores or ranks Colorado candidates or employees, the notice, explanation and review duties can fall on you, not the vendor. If your own product is sold for one of the covered decisions, you may be a developer, with documentation and update duties to your customers.

If you prepared for SB 24-205, the reasonable-care duty, risk program and impact assessments are gone. The new law is about notice, explanation, correction and review.

## What to check

- **Your tools in covered areas:** anything that scores, ranks or recommends in hiring, pay, lending, insurance, housing, education or health care for people in Colorado. Include them in your [AI vendor risk assessment](https://venpo.com/glossary/vendor-risk-assessment#ai-vendor-risk-assessment).
- **Vendor documentation:** whether each developer gives you intended uses, known limits and human review instructions.

[... middle omitted — see footer ...]

ct) [Vendor DocumentsAcceptable Use Policy (AUP)An acceptable use policy (AUP) is a vendor's list of things you and your team may not do with its product, such as attacking the service, scraping data or misusing AI. Breaking it can get your account suspended.](https://venpo.com/glossary/acceptable-use-policy) [Vendor DocumentsAI Terms (AI Addendum)AI terms, or an AI addendum, are the part of a vendor's contract that governs its AI features: what happens to your inputs and outputs, which model providers are involved, and whether your data can train AI models.](https://venpo.com/glossary/ai-terms) [Laws and RegulationsUS State Privacy LawsUS state privacy laws are the comprehensive consumer privacy laws passed state by state, starting with California. As of October 2026, about 20 are in force and four more take effect in 2027 and 2028, each with its own thresholds, opt-outs and rules for vendors.](https://venpo.com/glossary/us-state-privacy-laws) [Liability and RiskIndemnification ClauseAn indemnification clause decides who pays when a third party sues: one side promises to defend the other and cover legal fees, settlements and judgments for claims the contract assigns to it.](https://venpo.com/glossary/indemnification)

## Sources

- [Colorado General Assembly: SB 26-189, Automated Decision-Making Technology](https://leg.colorado.gov/bills/sb26-189)
- [SB 26-189 as signed by the Governor, May 14, 2026 (PDF)](https://leg.colorado.gov/bill_files/116489/download)
- [Legislative Council Staff: SB 26-189 final fiscal note, September 8, 2026 (PDF)](https://leg.colorado.gov/bill_files/117715/download)
- [Colorado General Assembly: SB 24-205, Consumer Protections for Artificial Intelligence](https://leg.colorado.gov/bills/sb24-205)
- [Colorado General Assembly: SB 25B-004, Increase Transparency for Algorithmic Systems](https://leg.colorado.gov/bills/sb25b-004)
- [Colorado Attorney General: Automated Decision-Making Technology and Chatbot Safety rulemaking (status page)](https://coag.gov/ai/)
- [X. AI LLC v. Weiser, No. 1:26-cv-01515 (D. Colo.): docket with the April 27, 2026 minute order staying enforcement (CourtListener)](https://www.courtlistener.com/docket/73171074/x-ai-llc-v-weiser/)

Last reviewed October 31, 2026

──────── [TRUNCATED] ────────
Showing 6,632 chars (head) + 2,250 chars (tail) of 11,410 total clean characters.
Full text saved to: /Users/user/.hermes/cache/web/venpo.com-e0a2ffd8f1.md
To read the omitted middle: read_file path="/Users/user/.hermes/cache/web/venpo.com-e0a2ffd8f1.md" offset=48 limit=200  (the file is the complete page; raise/lower offset to page through it).
─────────────────────────────