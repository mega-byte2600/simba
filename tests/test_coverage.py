import unittest

from simba import Authority, AuthorityStore, Engine
from simba.coverage import FMLA_QUOTE, evaluate, evaluate_rule, RULES


def store() -> AuthorityStore:
    return AuthorityStore([
        Authority("ecfr-29-825-104", "29 C.F.R. § 825.104",
                  "§ 825.104 Covered employer. (a) " + FMLA_QUOTE + " See § 825.600.",
                  "US"),
        Authority("ecfr-29-825-200", "29 C.F.R. § 825.200",
                  "§ 825.200 Amount of leave. An eligible employee's FMLA leave "
                  "entitlement is limited to a total of 12 workweeks of leave.",
                  "US"),
    ])


class TestCoverageRules(unittest.TestCase):
    def test_below_threshold_is_not_covered(self):
        f = evaluate_rule(RULES[0], {"employees": 40}, store(), ["US"], "2026-12-05")
        assert f is not None
        self.assertEqual(f.status, "not_covered")
        self.assertIn("40 employees in total", f.sentence)
        self.assertEqual(f.citation, "29 C.F.R. § 825.104")

    def test_radius_count_decides_when_present(self):
        f = evaluate_rule(RULES[0], {"employees": 200, "employees_within_75_miles": 30},
                          store(), ["US"], "2026-12-05")
        assert f is not None
        self.assertEqual(f.status, "not_covered")
        f = evaluate_rule(RULES[0], {"employees": 200, "employees_within_75_miles": 55},
                          store(), ["US"], "2026-12-05")
        assert f is not None
        self.assertEqual(f.status, "covered")

    def test_unknown_when_total_is_above_but_radius_missing(self):
        f = evaluate_rule(RULES[0], {"employees": 80}, store(), ["US"], "2026-12-05")
        assert f is not None
        self.assertEqual(f.status, "unknown")
        self.assertIn("unclear", f.sentence)

    def test_no_finding_without_facts(self):
        self.assertIsNone(evaluate_rule(RULES[0], {}, store(), ["US"], "2026-12-05"))

    def test_no_finding_when_authority_missing(self):
        empty = AuthorityStore([])
        self.assertIsNone(evaluate_rule(RULES[0], {"employees": 40}, empty, ["US"], "2026-12-05"))

    def test_rule_only_runs_on_relevant_question(self):
        self.assertEqual(evaluate("When is final pay due?", {"employees": 40},
                                  store(), ["US"], "2026-12-05"), [])
        found = evaluate("Does the FMLA apply to us?", {"employees": 40},
                         store(), ["US"], "2026-12-05")
        self.assertEqual(len(found), 1)


class TestEngineCoverage(unittest.TestCase):
    def test_coverage_leads_the_answer_and_is_cited_verbatim(self):
        st = Engine(store(), as_of="2026-12-05").run(
            "We have 40 employees in Ohio. Does the FMLA apply to us?", ["US-OH"],
            {"employees": 40})
        ans = st.answer
        assert ans is not None
        self.assertEqual(st.coverage[0].status, "not_covered")
        self.assertTrue(ans.answer.startswith("FMLA coverage: no"))
        cites = [c for c in ans.citations if c.cite == "29 C.F.R. § 825.104"]
        self.assertTrue(cites and cites[0].verified)
        self.assertEqual(cites[0].authority_id, "ecfr-29-825-104")

    def test_unrelated_question_has_no_coverage_block(self):
        st = Engine(store(), as_of="2026-12-05").run(
            "When must final wages be paid?", ["US-OH"], {"employees": 40})
        ans = st.answer
        assert ans is not None
        self.assertEqual(st.coverage, [])
        self.assertNotIn("FMLA coverage", ans.answer)


if __name__ == "__main__":
    unittest.main()
