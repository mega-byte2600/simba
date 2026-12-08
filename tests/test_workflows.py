"""Tests for the ranked HR workflow catalog."""
from __future__ import annotations

import json
import unittest

from simba import workflows
from simba.corpus import load_dir


class CatalogTest(unittest.TestCase):
    def setUp(self) -> None:
        self.items = workflows.catalog()

    def test_ranked_one_to_fifteen(self) -> None:
        self.assertEqual(len(self.items), 15)
        self.assertEqual([w.rank for w in self.items], list(range(1, 16)))

    def test_ids_unique(self) -> None:
        ids = [w.id for w in self.items]
        self.assertEqual(len(ids), len(set(ids)))

    def test_every_workflow_is_described(self) -> None:
        for w in self.items:
            self.assertTrue(w.steps, w.id)
            self.assertTrue(w.consequence, w.id)
            self.assertTrue(w.owner, w.id)
            self.assertIn(w.build, {"decision", "answer-only", "none"})
            self.assertGreaterEqual(w.annual_events_per_100, 0)

    def test_cited_authorities_exist(self) -> None:
        corpus = {a.id for a in load_dir("data/authorities")}
        for w in self.items:
            for aid in w.authority_ids:
                self.assertIn(aid, corpus, f"{w.id} cites missing authority {aid}")

    def test_build_targets_are_priority_ordered(self) -> None:
        targets = workflows.build_targets()
        self.assertTrue(targets)
        self.assertEqual([w.priority for w in targets], sorted(w.priority for w in targets))
        self.assertTrue(all(w.build == "decision" for w in targets))

    def test_time_off_and_pay_are_answer_only(self) -> None:
        time_off = workflows.get("time-off")
        pay = workflows.get("pay-change")
        assert time_off is not None and pay is not None
        self.assertEqual(time_off.build, "answer-only")
        self.assertEqual(pay.build, "answer-only")

    def test_to_dict_is_json_serializable(self) -> None:
        payload = json.dumps([w.to_dict() for w in self.items])
        self.assertIn("termination", payload)


class RouteTest(unittest.TestCase):
    def assertRoute(self, text: str, expected: str) -> None:
        match = workflows.route(text)
        assert match is not None, f"no workflow routed for {text!r}"
        self.assertEqual(match.id, expected, text)

    def test_termination_phrases(self) -> None:
        for q in ("What is final paycheck timing after termination?",
                  "We need to lay off 60 staff, is WARN triggered?",
                  "Offboarding checklist for a resignation"):
            self.assertRoute(q, "termination")

    def test_leave_phrases(self) -> None:
        for q in ("Is she FMLA eligible after 8 months?",
                  "How fast must we designate a leave of absence?",
                  "Return to work after medical leave"):
            self.assertRoute(q, "leave")

    def test_onboarding_phrases(self) -> None:
        for q in ("When is the I-9 due for a new hire?",
                  "Offer letter for a California hourly employee"):
            self.assertRoute(q, "onboarding")

    def test_no_match_returns_none(self) -> None:
        self.assertIsNone(workflows.route("what is the capital of France"))


if __name__ == "__main__":
    unittest.main()
