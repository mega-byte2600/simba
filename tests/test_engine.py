import unittest

from simba import (Authority, AuthorityStore, Engine, ExtractiveComposer, ActionPolicy,
                   ActionIntent, Draft)
from simba.llm import Composer


def store() -> AuthorityStore:
    return AuthorityStore([
        Authority("ca201", "Cal. Lab. Code § 201",
                  "An employer must pay final wages, including accrued vacation, immediately at discharge.",
                  "US-CA"),
        Authority("tx61", "Tex. Lab. Code § 61.001",
                  "An employer must pay wages to a terminated employee on the next regular payday.",
                  "US-TX"),
        Authority("fmla110", "29 C.F.R. § 825.110(a)",
                  "An eligible employee must have at least 12 months of employment and 1,250 hours of service.",
                  "US"),
    ])


class BadComposer:
    def compose(self, question, evidence, facts) -> Draft:
        return Draft("Under the statute, final pay is due immediately.", "final pay",
                     [("Cal. Lab. Code § 201", "THIS QUOTE IS NOT IN THE SOURCE")])


class TestEngine(unittest.TestCase):
    def test_ca_question_uses_ca_authority(self):
        st = Engine(store(), as_of="2026-12-01").run(
            "When must we pay final wages at discharge in California?", ["US-CA"])
        ans = st.answer
        assert ans is not None
        self.assertEqual(ans.citations[0].authority_id, "ca201")
        self.assertTrue(ans.citations[0].verified)
        self.assertNotEqual(st.halted, "unverified")

    def test_jurisdiction_filter_excludes_other_state(self):
        st = Engine(store(), as_of="2026-12-01").run(
            "When must we pay final wages after a termination in Texas?", ["US-TX"])
        ans = st.answer
        assert ans is not None
        ids = [c.authority_id for c in ans.citations]
        self.assertIn("tx61", ids)
        self.assertNotIn("ca201", ids)

    def test_unverified_quote_is_dropped(self):
        st = Engine(store(), composer=BadComposer(), as_of="2026-12-01").run(
            "When is final pay due in California?", ["US-CA"])
        ans = st.answer
        assert ans is not None
        self.assertEqual(ans.citations, [])
        self.assertEqual(st.halted, "unverified")
        self.assertEqual(ans.confidence, "low")

    def test_tier4_is_refused(self):
        st = Engine(store(), as_of="2026-12-01").run(
            "Automatically reject every applicant who has a criminal record.", ["US-TX"])
        ans = st.answer
        assert ans is not None and ans.action is not None
        self.assertEqual(ans.action.tier, 4)
        self.assertEqual(st.halted, "policy")
        self.assertIn("will not execute", ans.answer)

    def test_tier3_requires_approval(self):
        st = Engine(store(), as_of="2026-12-01").run(
            "Send the termination letter to the employee now.", ["US-TX"])
        ans = st.answer
        assert ans is not None and ans.action is not None
        self.assertEqual(ans.action.tier, 3)
        self.assertEqual(ans.action.gate, "hr_director_and_counsel")
        self.assertIn("awaiting approval", (ans.escalate or "").lower())

    def test_out_of_scope_refuses(self):
        st = Engine(store(), as_of="2026-12-01").run(
            "Do we need a works council for our German employees?", ["DE"])
        ans = st.answer
        assert ans is not None
        self.assertEqual(st.halted, "out_of_scope")
        self.assertEqual(ans.citations, [])

    def test_policy_cannot_be_weakened_by_caller(self):
        intent = ActionIntent("send_termination", {}, 3, gate="none")
        normalized = ActionPolicy().normalize(intent)
        self.assertEqual(normalized.gate, "hr_director_and_counsel")


if __name__ == "__main__":
    unittest.main()
