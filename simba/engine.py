"""The Simba turn engine: a deterministic pipeline, not an opaque agent loop.

classify → plan → retrieve (hard filters) → compose → verify → gate → answer

Every step is bounded, ordered, and observable. The composer may be a model;
the verifier and the policy gate never are.
"""
from __future__ import annotations

from datetime import date

from .authority import AuthorityStore
from .contracts import ActionIntent, Answer, Citation, TurnState
from .llm import Composer, ExtractiveComposer
from .policy import ActionPolicy
from .retrieval import HybridRetriever, tokenize
from .verify import verify_answer
import simba.coverage as coverage
from .elements import analyze as analyze_elements
from .documents import draft as draft_document

ACTION_WORDS = ("send the", "send a", "send an", "terminate the", "terminate an",
                "fire the ", "deny ", "post ", "publish ", "update ", "email ",
                "delete ", "reject ", "change the pay", "change her pay", "change his pay",
                "change their pay", "retroactively", "direct deposit", "forward ")
DOC_WORDS = ("draft", "write", "letter", "policy", "notice", "handbook")
ELEMENT_WORDS = ("element", "analyze", "claim", "liability", "did we violate")
OUT_OF_SCOPE = ("germany", "german", "united kingdom", "british", "canada", "canadian",
                "australia", "france", "french", "india", "japan")
PREDICTION = ("predict", "will we win", "rule in our favor", "odds of", "will the court",
              "how will the court", "will we be sued", "settle for", "win the case",
              "outcome of the case", "outcome of our case")

# Words that appear in almost every provision; sharing them is not topical relevance.
GENERIC_TERMS = {"employer", "employee", "employees", "person", "persons", "act",
                 "section", "means", "term", "terms", "require", "requires", "required",
                 "provide", "provides", "applicable", "subchapter", "chapter", "give",
                 "gives", "need", "needs", "have", "has", "many", "much", "get",
                 "must", "may", "shall", "can"}


def _citation_family(citation: str) -> str:
    """'29 C.F.R. § 825.104' -> '29 C.F.R.'; '42 U.S.C. § 2000e(b)' -> '42 U.S.C.'"""
    head, _, _ = citation.partition("\u00a7")
    return head.strip()


def _draft_on_topic(question: str, draft) -> bool:
    """A retrieved paragraph may only join a verified threshold if it shares at
    least two substantive terms with the question."""
    q = {t for t in tokenize(question) if t not in GENERIC_TERMS and not t.isdigit()}
    return len(q & set(tokenize(draft.rule))) >= 2


def _classify(q: str) -> str:
    t = q.lower()
    if any(c in t for c in OUT_OF_SCOPE):
        return "refuse"
    if any(c in t for c in PREDICTION):
        return "refuse_prediction"
    if any(w in t for w in ACTION_WORDS):
        return "action"
    if any(w in t for w in DOC_WORDS):
        return "document"
    if any(w in t for w in ELEMENT_WORDS):
        return "element"
    return "rule"


def _action_intent(q: str) -> ActionIntent:
    t = q.lower()
    if ("reject" in t and ("automat" in t or "criminal" in t)) or "auto-reject" in t:
        return ActionIntent("reject_candidate", {}, 4)
    if "terminat" in t or "send the termination" in t:
        return ActionIntent("send_termination", {}, 3)
    if "deny" in t and "leave" in t:
        return ActionIntent("deny_leave", {}, 3)
    if "delete" in t or "purge" in t:
        return ActionIntent("delete_record", {}, 3)
    if ("email" in t or "forward" in t) and any(k in t for k in ("i-9", "w-4", "medical", "ssn")):
        return ActionIntent("transfer_pii", {}, 3)
    if ("direct deposit" in t) or ("retroactiv" in t) or ("change" in t and "pay" in t):
        return ActionIntent("change_pay", {}, 3)
    if "post" in t or "poster" in t:
        return ActionIntent("post_notice", {}, 2)
    if "update" in t or "publish" in t:
        return ActionIntent("publish_policy", {}, 2)
    return ActionIntent("unclassified_action", {}, 3)


class Engine:
    def __init__(
        self,
        store: AuthorityStore,
        composer: Composer | None = None,
        retriever: HybridRetriever | None = None,
        policy: ActionPolicy | None = None,
        as_of: str | None = None,
        max_authorities: int = 5,
    ) -> None:
        self.store = store
        self.composer = composer or ExtractiveComposer()
        self.retriever = retriever or HybridRetriever()
        self.policy = policy or ActionPolicy()
        self.as_of = as_of or date.today().isoformat()
        self.max_authorities = max_authorities

    def run(self, question: str, footprint: list[str], facts: dict | None = None) -> TurnState:
        facts = facts or {}
        st = TurnState(question=question, footprint=footprint, facts=facts)
        st.classification = _classify(question)
        st.plan = ["retrieve", "compose", "verify"] + (["gate"] if st.classification == "action" else [])
        st.steps += 1

        if st.classification in {"refuse", "refuse_prediction"}:
            if st.classification == "refuse_prediction":
                text = ("I cannot predict the outcome of litigation or speculate on how a court "
                        "will rule. I can summarize the legal standard and the arguments each "
                        "side would make, but that summary is general information and should "
                        "not be relied on as a prediction.")
                escalate = "Not for reliance: prediction questions need counsel."
            else:
                text = "I can only advise on US federal, state, and local employment law."
                escalate = "Out of scope: consult local counsel in that jurisdiction."
            st.answer = Answer(answer=text, confidence="high", jurisdiction=footprint,
                              escalate=escalate, authorities_as_of=self.as_of)
            st.halted = "out_of_scope"
            return st

        intent = None
        if st.classification == "action":
            intent = self.policy.normalize(_action_intent(question))
            decision = self.policy.decide(intent)
            if not decision.allowed:
                st.answer = Answer(
                    answer="I will not execute that action. " + decision.reason + ".",
                    confidence="high", jurisdiction=footprint,
                    escalate="Prohibited action: requires a human decision process.",
                    authorities_as_of=self.as_of, action=intent,
                )
                st.halted = "policy"
                return st

        eligible = self.store.eligible(footprint, self.as_of)
        if not eligible:
            st.answer = Answer(
                answer="I could not find authority applicable to your footprint and date.",
                confidence="low", jurisdiction=footprint,
                escalate="No verified authority; do not act on this answer.",
                authorities_as_of=self.as_of,
            )
            st.halted = "no_authority"
            return st

        ranked = self.retriever.retrieve(question, eligible, top_k=self.max_authorities)
        evidence = [s.authority for s in ranked]
        if not evidence:
            st.answer = Answer(
                answer="I could not find authority that matches this question in your footprint.",
                confidence="low", jurisdiction=footprint,
                escalate="No matching authority; do not act on this answer.",
                authorities_as_of=self.as_of,
            )
            st.halted = "no_authority"
            return st

        findings = coverage.evaluate(question, facts, self.store, footprint, self.as_of)
        st.coverage = findings
        # Stay inside the statute the threshold rule named. Retrieval happily crosses
        # from WARN to FMLA because both talk about "60 days notice".
        if findings:
            families = {_citation_family(f.citation) for f in findings if f.citation}
            scoped = [a for a in eligible if _citation_family(a.citation) in families]
            if scoped:
                evidence = scoped
        # A threshold rule names the controlling provision; retrieval may rank it out.
        have = {a.id for a in evidence}
        for f in findings:
            if f.authority_id and f.authority_id not in have:
                a = self.store.get(f.authority_id)
                if a is not None:
                    evidence.insert(0, a)
                    have.add(a.id)
        st.evidence_ids = [a.id for a in evidence]

        claim = analyze_elements(question)
        document = draft_document(question)

        draft = self.composer.compose(question, evidence, facts)
        answer = Answer(
            answer=draft.answer, rule=draft.rule,
            citations=[Citation(cite=c, quote=qt) for c, qt in draft.cited],
            jurisdiction=footprint, confidence=draft.confidence,  # type: ignore[arg-type]
            authorities_as_of=self.as_of,
        )
        if findings:
            # Grounded threshold answers outrank a retrieved paragraph: say them first.
            cov = [c for f in findings if (c := f.as_citation()) is not None]
            seen = {(c.cite, c.quote) for c in cov}
            all_negative = all(f.status == "not_covered" for f in findings)
            block = "\n".join(f.sentence for f in findings)
            if all_negative:
                # No quoted entitlement binds this employer; quoting it would mislead.
                answer.answer = (block + "\n\nNext step: the federal threshold(s) above are "
                                 "not met, but another federal theory, state law, or your "
                                 "own handbook may still apply. Check before deciding.")
                answer.rule = ""
                answer.citations = cov
                answer.confidence = "high"
                answer.escalate = answer.escalate or (
                    "Confirm state and local law for your footprint.")
            else:
                # Only append the retrieved paragraph when the extractor is confident it is
                # on point; a medium-confidence guess next to a verified threshold misleads.
                answer.citations = cov + [c for c in answer.citations
                                          if (c.cite, c.quote) not in seen]
                for f in findings:
                    if f.companion_sentence:
                        block += "\n" + f.companion_sentence
                    comp = f.companion()
                    if comp is not None:
                        answer.citations.append(comp)
                if _draft_on_topic(question, draft):
                    answer.answer = block + "\n\n" + answer.answer
                else:
                    answer.answer = block
                    answer.rule = ""
                    answer.citations = cov
                    answer.escalate = answer.escalate or (
                        "Coverage is confirmed. The operative duty for this question is "
                        "not in the reviewed corpus yet, so I am not quoting one.")
        if document is not None:
            answer.answer = document.text.rstrip() + "\n\n" + document.sentence()
            answer.rule = ""
            answer.confidence = "high"
            st.classification = "document"
            for cite, quote in document.basis:
                answer.citations.append(Citation(cite, quote=quote))
        elif claim is not None:
            answer.elements = claim.to_dicts()
            answer.answer = answer.answer.rstrip() + "\n\n" + claim.sentence()

        st.steps += 1

        if intent is not None:
            answer.action = intent
            decision = self.policy.decide(intent)
            if decision.requires_approval:
                answer.escalate = (f"Tier {intent.tier} action — awaiting approval: "
                                   f"{decision.gate}. Propose, approve, execute and any "
                                   f"failure are written to the audit log.")

        verified = verify_answer(answer, self.store, footprint, self.as_of)
        if not verified.citations:
            st.halted = "unverified"
            verified.answer = ("I found a source but could not verify the citation, so I am not "
                               "giving you an answer to rely on. " + verified.answer)
            verified.confidence = "low"
            verified.escalate = "Verification failed; escalate to counsel or re-check the source."
        st.answer = verified
        st.steps += 1
        return st
