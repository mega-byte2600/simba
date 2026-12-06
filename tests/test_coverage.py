import unittest

from simba import Authority, AuthorityStore, Engine
from simba.coverage import FMLA_QUOTE, RULES, evaluate, evaluate_rule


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


def all_rules_store() -> AuthorityStore:
    return AuthorityStore([Authority(r.authority_id, r.citation, r.quote, "US")
                           for r in RULES])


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


class TestStatuteRules(unittest.TestCase):
    def rule(self, rule_id):
        return next(r for r in RULES if r.id == rule_id)

    def finding(self, rule_id, employees, question="x"):
        f = evaluate_rule(self.rule(rule_id), {"employees": employees},
                          all_rules_store(), ["US"], "2026-12-05")
        assert f is not None, rule_id
        return f

    def test_title_vii_thresholds(self):
        self.assertEqual(self.finding("title-vii-employer-coverage", 14).status, "not_covered")
        self.assertEqual(self.finding("title-vii-employer-coverage", 15).status, "covered")

    def test_ada_threshold(self):
        self.assertEqual(self.finding("ada-employer-coverage", 15).status, "covered")

    def test_adea_threshold(self):
        self.assertEqual(self.finding("adea-employer-coverage", 19).status, "not_covered")
        self.assertEqual(self.finding("adea-employer-coverage", 20).status, "covered")

    def test_warn_threshold(self):
        self.assertEqual(self.finding("warn-employer-coverage", 99).status, "not_covered")
        self.assertEqual(self.finding("warn-employer-coverage", 100).status, "covered")

    def test_flsa_enterprise_threshold_and_money_format(self):
        f = evaluate_rule(self.rule("flsa-enterprise-coverage"), {"gross_volume": 300_000},
                          all_rules_store(), ["US"], "2026-12-05")
        assert f is not None
        self.assertEqual(f.status, "not_covered")
        self.assertIn("$300,000", f.sentence)
        self.assertIn("$500,000", f.sentence)
        self.assertIn("Individual coverage", f.sentence)
        ok = evaluate_rule(self.rule("flsa-enterprise-coverage"), {"gross_volume": 750_000},
                           all_rules_store(), ["US"], "2026-12-05")
        assert ok is not None
        self.assertEqual(ok.status, "covered")

    def test_every_rule_quote_verifies_against_its_authority(self):
        from simba.contracts import Answer, Citation
        from simba.verify import verify_answer
        store = all_rules_store()
        for r in RULES:
            checked = verify_answer(
                Answer(answer="x", citations=[Citation(r.citation, quote=r.quote)]),
                store, ["US"], "2026-12-05")
            self.assertEqual(len(checked.citations), 1, r.id)
            self.assertTrue(checked.citations[0].verified, r.id)

    def test_short_keyword_needs_word_boundary(self):
        found = evaluate("Do we need a worksite in Canada?", {"employees": 50},
                         all_rules_store(), ["US"], "2026-12-05")
        self.assertEqual(found, [])


class TestEngineCoverage(unittest.TestCase):
    def test_coverage_leads_the_answer_and_is_cited_verbatim(self):
        st = Engine(store(), as_of="2026-12-05").run(
            "We have 40 employees in Ohio. Does the FMLA apply to us?", ["US-OH"],
            {"employees": 40})
        ans = st.answer
        assert ans is not None
        self.assertEqual(st.coverage[0].status, "not_covered")
        self.assertTrue(ans.answer.startswith("FMLA coverage: no"))
        cites = [c for c in ans.citations if c.cite.startswith("29 C.F.R. § 825.104")]
        self.assertTrue(cites and cites[0].verified)
        self.assertEqual(cites[0].authority_id, "ecfr-29-825-104")

    def test_unrelated_question_has_no_coverage_block(self):
        st = Engine(store(), as_of="2026-12-05").run(
            "When must final wages be paid?", ["US-OH"], {"employees": 40})
        ans = st.answer
        assert ans is not None
        self.assertEqual(st.coverage, [])
        self.assertNotIn("FMLA coverage", ans.answer)

    def test_multiple_statute_findings_suppress_unrelated_draft(self):
        st = Engine(all_rules_store(), as_of="2026-12-05").run(
            "We have 12 employees. Can we be sued for race discrimination?", ["US-OH"],
            {"employees": 12})
        ans = st.answer
        assert ans is not None
        statuses = {f.law: f.status for f in st.coverage}
        self.assertEqual(statuses, {"Title VII": "not_covered"})
        self.assertIn("Title VII coverage: no", ans.answer)
        self.assertNotIn("Under 42 U.S.C.", ans.answer)
        self.assertTrue(all(c.verified for c in ans.citations))


    def test_off_topic_draft_rejected_next_to_threshold(self):
        from simba import Draft
        from simba.engine import _draft_on_topic
        q = ("We are laying off 60 people at our plant in Ohio. "
             "Do we have to give WARN notice?")
        unrelated = Draft("x", "An employer wishing to change to another alternative "
                               "is required to give at least 60 days notice to all "
                               "employees, and the transition must take place.", [])
        related = Draft("x", "An employer must provide 60 days notice before a plant "
                             "closing affecting 50 or more employees at a single site.", [])
        self.assertFalse(_draft_on_topic(q, unrelated))
        self.assertTrue(_draft_on_topic(q, related))


if __name__ == "__main__":
    unittest.main()
