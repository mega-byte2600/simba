"""Every ranked workflow builds, blocks honestly, and cites what it dates.

These tests are the durable guard behind `bench.workflow_eval`: the eval file is
a case list that can drift, this module states the invariants directly.
"""
from __future__ import annotations

import unittest
from datetime import date

from simba import plan, workflows
from simba.authority import AuthorityStore
from simba.corpus import load_dir

STORE = AuthorityStore(load_dir("data/authorities"))
STATUSES = {"checklist", "ready", "conditional", "blocked"}


def step(pl: plan.Plan, fragment: str) -> plan.PlanStep:
    for s in pl.steps:
        if fragment.lower() in s.title.lower():
            return s
    raise AssertionError(f"no step matching {fragment!r} in {[s.title for s in pl.steps]}")


class CatalogMatrixTest(unittest.TestCase):
    def test_all_fifteen_workflows_build(self) -> None:
        self.assertEqual(len(workflows.catalog()), 15)
        for wf in workflows.catalog():
            pl = plan.build(wf.id, {}, STORE)
            self.assertGreaterEqual(len(pl.steps), len(wf.steps), wf.id)
            self.assertIn(pl.status, {"checklist", "partial", "blocked", "ready"})

    def test_ready_steps_always_carry_a_resolved_citation(self) -> None:
        for wf in workflows.catalog():
            pl = plan.build(wf.id, {}, STORE)
            for s in pl.steps:
                self.assertIn(s.status, STATUSES, f"{wf.id}: {s.title}")
                if s.status == "ready":
                    self.assertTrue(s.citation, f"{wf.id}: ready without citation: {s.title}")
                    self.assertIsNotNone(STORE.get(s.authority_id or ""))

    def test_uncited_due_date_must_name_the_missing_authority(self) -> None:
        for wf in workflows.catalog():
            pl = plan.build(wf.id, {}, STORE)
            for s in pl.steps:
                if s.due and not s.citation:
                    self.assertEqual(s.status, "blocked", f"{wf.id}: {s.title}")
                    self.assertTrue(s.note, f"{wf.id}: uncited due unlabelled: {s.title}")

    def test_required_facts_are_named_when_missing(self) -> None:
        for wf in workflows.catalog():
            if not wf.required_facts:
                continue
            notes = " ".join(s.note or "" for s in plan.build(wf.id, {}, STORE).steps)
            for fact in wf.required_facts:
                self.assertIn(fact, notes, f"{wf.id} does not name {fact}")

    def test_every_catalog_authority_exists(self) -> None:
        for wf in workflows.catalog():
            for aid in wf.authority_ids:
                self.assertIsNotNone(STORE.get(aid), f"{wf.id}: {aid}")

    def test_plan_gaps_mirror_the_catalog(self) -> None:
        for wf in workflows.catalog():
            pl = plan.build(wf.id, {}, STORE)
            self.assertEqual([g["item"] for g in pl.gaps],
                             [item for item, _ in wf.gaps], wf.id)

    def test_junk_facts_never_crash_or_invent(self) -> None:
        junk_cases = (
            {"employees": "abc"},
            {"employees": True},
            {"termination_date": "not-a-date"},
            {"start_date": 20261204},
            {"weekly_salary": "$700", "exempt": "true"},
            {"affected_employees": -5},
            {"leave_request_date": "2026-13-40"},
        )
        for wf in workflows.catalog():
            for junk in junk_cases:
                pl = plan.build(wf.id, junk, STORE)
                for s in pl.steps:
                    if s.status == "ready":
                        self.assertTrue(s.citation, f"{wf.id}: {s.title}")


class BoundaryTest(unittest.TestCase):
    def test_warn_threshold_99_vs_100(self) -> None:
        base = {"state": "CA", "termination_date": "2027-01-15",
                "layoff_date": "2027-01-15"}
        below = plan.build("termination", {**base, "affected_employees": 99}, STORE)
        at = plan.build("termination", {**base, "affected_employees": 100}, STORE)
        self.assertEqual(step(below, "WARN").status, "conditional")
        self.assertIsNone(step(below, "WARN").due)
        self.assertEqual(step(at, "WARN").status, "ready")
        self.assertEqual(step(at, "WARN").due, "2026-11-16")

    def test_cobra_threshold_19_vs_20(self) -> None:
        base = {"state": "CA", "termination_date": "2026-12-20",
                "offers_health_plan": True}
        below = plan.build("termination", {**base, "employees": 19}, STORE)
        at = plan.build("termination", {**base, "employees": 20}, STORE)
        self.assertEqual(step(below, "COBRA").status, "conditional")
        self.assertIn("below the 20", step(below, "COBRA").note or "")
        self.assertEqual(step(at, "COBRA").status, "blocked")
        self.assertIn("1166", step(at, "COBRA").note or "")

    def test_ada_threshold_14_vs_15(self) -> None:
        below = plan.build("accommodation", {"employees": 14}, STORE)
        at = plan.build("accommodation", {"employees": 15}, STORE)
        self.assertEqual(step(below, "ADA coverage").status, "conditional")
        self.assertEqual(step(at, "ADA coverage").status, "ready")

    def test_title_vii_threshold_14_vs_15(self) -> None:
        below = plan.build("recruiting", {"employees": 14}, STORE)
        at = plan.build("recruiting", {"employees": 15}, STORE)
        self.assertEqual(step(below, "Title VII coverage").status, "conditional")
        self.assertEqual(step(at, "Title VII coverage").status, "ready")

    def test_salary_basis_683_vs_684(self) -> None:
        below = plan.build("pay-change", {"pay_event": "merit", "exempt": True,
                                          "weekly_salary": 683}, STORE)
        at = plan.build("pay-change", {"pay_event": "merit", "exempt": True,
                                       "weekly_salary": 684}, STORE)
        self.assertEqual(step(below, "salary basis").status, "conditional")
        self.assertEqual(step(at, "salary basis").status, "ready")

    def test_fmla_hours_1249_vs_1250(self) -> None:
        base = {"leave_request_date": "2026-12-04", "tenure_months": 12}
        below = plan.build("leave", {**base, "hours_12mo": 1249}, STORE)
        at = plan.build("leave", {**base, "hours_12mo": 1250}, STORE)
        self.assertEqual(step(below, "eligible-employee").status, "conditional")
        self.assertEqual(step(at, "eligible-employee").status, "ready")

    def test_fmla_tenure_11_vs_12_months(self) -> None:
        base = {"leave_request_date": "2026-12-04", "hours_12mo": 1300}
        below = plan.build("leave", {**base, "tenure_months": 11}, STORE)
        at = plan.build("leave", {**base, "tenure_months": 12}, STORE)
        self.assertEqual(step(below, "eligible-employee").status, "conditional")
        self.assertEqual(step(at, "eligible-employee").status, "ready")


class DatedGateTest(unittest.TestCase):
    def test_ca_involuntary_same_day(self) -> None:
        pl = plan.build("termination", {"state": "CA", "termination_date": "2026-12-20"},
                        STORE, as_of=date(2026, 12, 8))
        self.assertEqual(step(pl, "final pay").due, "2026-12-20")
        self.assertEqual(step(pl, "final pay").citation, "Cal. Lab. Code § 201")

    def test_leave_notice_and_certification(self) -> None:
        pl = plan.build("leave", {"leave_request_date": "2026-12-04"}, STORE)
        self.assertEqual(step(pl, "rights notice").due, "2026-12-11")
        self.assertEqual(step(pl, "certification").due, "2026-12-19")

    def test_i9_computed_but_flagged_uncited(self) -> None:
        pl = plan.build("onboarding", {"start_date": "2026-12-04"}, STORE)
        i9 = step(pl, "I-9")
        self.assertEqual(i9.due, "2026-12-09")
        self.assertEqual(i9.status, "blocked")
        self.assertIsNone(i9.citation)
        self.assertIn("274a.2", i9.note or "")

    def test_immigration_reverification_lead_time_is_flagged(self) -> None:
        pl = plan.build("immigration", {"work_authorization_expiry": "2027-03-01"}, STORE)
        rev = step(pl, "Reverify")
        self.assertEqual(rev.due, "2026-12-01")
        self.assertEqual(rev.status, "blocked")
        self.assertIn("not cited", rev.note or "")


class RouteBoundaryTest(unittest.TestCase):
    def test_warning_letter_is_corrective_action_not_warn(self) -> None:
        match = workflows.route("We sent a warning letter about attendance")
        self.assertIsNotNone(match)
        self.assertEqual(match.id, "performance-docs")

    def test_warn_notice_is_termination(self) -> None:
        match = workflows.route("Do we owe a WARN notice for the layoff?")
        self.assertIsNotNone(match)
        self.assertEqual(match.id, "termination")

    def test_ada_does_not_fire_on_canada(self) -> None:
        match = workflows.route("Our Canada office asked about vacation carryover")
        self.assertIsNotNone(match)
        self.assertEqual(match.id, "time-off")

    def test_fire_does_not_fire_on_fireplace(self) -> None:
        self.assertIsNone(workflows.route("the fireplace in the lobby"))


if __name__ == "__main__":
    unittest.main()
