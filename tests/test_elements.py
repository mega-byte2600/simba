import unittest

from simba.elements import analyze


class TestElementAnalysis(unittest.TestCase):
    def test_retaliation_template_from_paraphrase(self):
        a = analyze("She was demoted two weeks after she complained about unpaid overtime.")
        assert a is not None
        self.assertEqual(a.claim, "flsa-retaliation")
        self.assertEqual([e.name for e in a.elements],
                         ["Protected activity", "Adverse action", "Causal link"])
        self.assertTrue(all(e.status == "satisfied" for e in a.elements))

    def test_unknown_when_facts_do_not_say(self):
        a = analyze("An employee had outpatient surgery and her doctor ordered rest.")
        assert a is not None
        statuses = {e.name: e.status for e in a.elements}
        self.assertIn("unknown", statuses.values())

    def test_no_template_for_unrelated_question(self):
        self.assertIsNone(analyze("When must final wages be paid in California?"))

    def test_elements_are_named_known_statuses(self):
        a = analyze("A wheelchair-using employee asked for a desk and HR has not responded.")
        assert a is not None
        for e in a.elements:
            self.assertIn(e.status, {"satisfied", "fails", "unknown"})
            self.assertTrue(e.name)

    def test_sentence_is_readable(self):
        a = analyze("He was fired three days after he reported racist comments.")
        assert a is not None
        self.assertIn("Elements of", a.sentence())
        self.assertIn("satisfied", a.sentence())


if __name__ == "__main__":
    unittest.main()
