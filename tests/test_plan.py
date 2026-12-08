"""Tests for dated, cited workflow plans."""
from __future__ import annotations

import unittest
from datetime import date

from simba import plan
from simba.authority import AuthorityStore
from simba.corpus import load_dir

STORE = AuthorityStore(load_dir("data/authorities"))


def step(pl: plan.Plan, title_fragment: str) -> plan.PlanStep:
    for s in pl.steps:
        if title_fragment.lower() in s.title.lower():
            return s
    raise AssertionError(f"no step matching {title_fragment!r} in {[s.title for s in pl.steps]}")


class TerminationTest(unittest.TestCase):
    def test_ca_involuntary_pay_due_same_day(self) -> None:
        pl = plan.build("termination", {
            "state": "CA", "separation_type": "involuntary",
            "termination_date": "2026-12-20"}, STORE, as_of=date(2026, 12, 8))
        final = step(pl, "final pay")
        self.assertEqual(final.due, "2026-12-20")
        self.assertEqual(final.citation, "Cal. Lab. Code § 201")
        self.assertEqual(final.status, "ready")
        self.assertEqual(pl.status, "ready")

    def test_ca_voluntary_pay_within_72_hours(self) -> None:
        pl = plan.build("termination", {
            "state": "CA", "separation_type": "voluntary",
            "termination_date": "2026-12-18"}, STORE)
        final = step(pl, "final pay")
        self.assertEqual(final.due, "2026-12-21")
        self.assertEqual(final.authority_id, "ca-lab-201")

    def test_ny_requires_payday(self) -> None:
        blocked = plan.build("termination", {
            "state": "NY", "termination_date": "2026-12-18"}, STORE)
        self.assertEqual(step(blocked, "final pay").status, "blocked")
        self.assertEqual(blocked.status, "blocked")

        dated = plan.build("termination", {
            "state": "NY", "termination_date": "2026-12-18",
            "next_payday": "2026-12-25"}, STORE)
        self.assertEqual(step(dated, "final pay").due, "2026-12-25")
        self.assertEqual(step(dated, "final pay").citation, "N.Y. Lab. Law § 191")

    def test_unknown_state_blocks_instead_of_guessing(self) -> None:
        pl = plan.build("termination", {
            "state": "TX", "termination_date": "2026-12-18"}, STORE)
        final = step(pl, "final pay")
        self.assertEqual(final.status, "blocked")
        assert final.note is not None
        self.assertIn("TX", final.note)
        self.assertTrue(any("TX" in b for b in pl.blockers))

    def test_warn_notice_60_days_before(self) -> None:
        pl = plan.build("termination", {
            "state": "CA", "termination_date": "2027-01-15",
            "affected_employees": 120, "layoff_date": "2027-01-15"}, STORE)
        warn = step(pl, "WARN")
        self.assertEqual(warn.due, "2026-11-16")
        self.assertEqual(warn.authority_id, "usc-29-2102")

    def test_small_layoff_is_conditional_not_dated(self) -> None:
        pl = plan.build("termination", {
            "state": "CA", "termination_date": "2027-01-15",
            "affected_employees": 40}, STORE)
        warn = step(pl, "WARN")
        self.assertEqual(warn.status, "conditional")
        self.assertIsNone(warn.due)


class LeaveTest(unittest.TestCase):
    def test_five_business_days(self) -> None:
        pl = plan.build("leave", {"leave_request_date": "2026-12-04"}, STORE)
        notice = step(pl, "eligibility")
        self.assertEqual(notice.due, "2026-12-11")  # Fri + 5 business days
        self.assertEqual(notice.citation, "29 C.F.R. § 825.300")

    def test_designation_uses_sufficient_information_date(self) -> None:
        pl = plan.build("leave", {
            "leave_request_date": "2026-12-01",
            "sufficient_info_date": "2026-12-04"}, STORE)
        self.assertEqual(step(pl, "designate").due, "2026-12-11")

    def test_certification_15_days(self) -> None:
        pl = plan.build("leave", {"leave_request_date": "2026-12-04"}, STORE)
        self.assertEqual(step(pl, "certification").due, "2026-12-19")


class OnboardingTest(unittest.TestCase):
    def test_i9_three_business_days_and_flagged_uncited(self) -> None:
        pl = plan.build("onboarding", {"start_date": "2026-12-04"}, STORE)
        i9 = step(pl, "I-9")
        self.assertEqual(i9.due, "2026-12-09")  # Fri + 3 business days
        self.assertEqual(i9.status, "blocked")
        self.assertIsNone(i9.authority_id)
        self.assertEqual(pl.status, "blocked")


class PlanInvariantsTest(unittest.TestCase):
    def test_unknown_workflow_raises(self) -> None:
        with self.assertRaises(ValueError):
            plan.build("nope", {}, STORE)

    def test_every_cited_authority_resolves(self) -> None:
        for wid, facts in (("termination", {"state": "CA", "termination_date": "2026-12-20"}),
                           ("leave", {"leave_request_date": "2026-12-04"})):
            pl = plan.build(wid, facts, STORE)
            for s in pl.steps:
                if s.authority_id:
                    self.assertIsNotNone(STORE.get(s.authority_id), s.title)

    def test_documents_come_from_the_workflow(self) -> None:
        pl = plan.build("termination", {"state": "CA", "termination_date": "2026-12-20"}, STORE)
        self.assertIn("separation-letter", pl.documents)

    def test_checklist_only_workflow_has_no_dates(self) -> None:
        pl = plan.build("policy-question", {}, STORE)
        self.assertEqual(pl.status, "checklist")
        self.assertTrue(pl.steps)
        self.assertTrue(all(s.due is None for s in pl.steps))


if __name__ == "__main__":
    unittest.main()
