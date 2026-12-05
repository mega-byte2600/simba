import unittest

from simba import Authority
from simba.llm import ExtractiveComposer, _sentences


def auth(text: str, citation: str = "29 C.F.R. § 825.110") -> Authority:
    return Authority("a", citation, text, "US")


class TestSplitter(unittest.TestCase):
    def test_splits_numbered_enumerators(self):
        text = ("(a) An eligible employee is an employee who: (1) Has been employed for at "
                "least 12 months, and (2) Has at least 1,250 hours of service.")
        parts = _sentences(text)
        self.assertTrue(any(p.startswith("(1) Has been employed") for p in parts), parts)
        self.assertTrue(any(p.startswith("(2) Has at least") for p in parts), parts)

    def test_splits_sentence_end(self):
        parts = _sentences("The employer must pay. The employee may file a claim.")
        self.assertEqual(len(parts), 2)


class TestComposer(unittest.TestCase):
    def test_prefers_rule_over_example(self):
        text = ("(a) An eligible employee must have 12 months of employment. For example, "
                "an employer with 60 employees in August may drop to 40 in December.")
        d = ExtractiveComposer().compose("How long must an employee be employed?", [auth(text)], {})
        quote = d.cited[0][1]
        assert quote is not None
        self.assertIn("12 months of employment", quote)
        self.assertNotIn("For example", quote)

    def test_duration_question_prefers_time_expression(self):
        text = ("(a) An eligible employee is an employee of a covered employer who: "
                "(1) Has been employed by the employer for at least 12 months, and "
                "(2) Has been employed for at least 1,250 hours of service.")
        d = ExtractiveComposer().compose(
            "How long must an employee have worked to be eligible?", [auth(text)], {})
        quote = d.cited[0][1]
        assert quote is not None
        self.assertIn("12 months", quote)
        self.assertLessEqual(len(quote), 420)

    def test_quote_is_verbatim_substring(self):
        text = "An employer must pay final wages immediately at discharge."
        d = ExtractiveComposer().compose("When must final wages be paid?", [auth(text)], {})
        quote = d.cited[0][1]
        assert quote is not None
        self.assertIn(quote, text)

    def test_empty_evidence_refuses(self):
        d = ExtractiveComposer().compose("anything", [], {})
        self.assertEqual(d.cited, [])
        self.assertEqual(d.confidence, "low")


if __name__ == "__main__":
    unittest.main()
