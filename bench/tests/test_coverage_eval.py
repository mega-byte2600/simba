import unittest

from bench.coverage_eval import CASES, run


class TestCoverageEval(unittest.TestCase):
    def test_all_pre_registered_cases_match(self):
        self.assertEqual(run(), 0)

    def test_cases_are_unique_and_named(self):
        items = [c.item for c in CASES]
        self.assertEqual(len(items), len(set(items)))
        self.assertTrue(all(c.expected in {"covered", "not_covered"} for c in CASES))


if __name__ == "__main__":
    unittest.main()
