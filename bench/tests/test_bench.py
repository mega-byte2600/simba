import json
import unittest
from pathlib import Path

from bench.run import gold_prediction, load_items, refusal_prediction
from bench.scorers import aggregate, norm_cite, score_item
from bench.schema import validate_item

HERE = Path(__file__).resolve().parents[1]
RAW = [json.loads(line) for line in (HERE / "items.jsonl").read_text().splitlines() if line.strip()]


class TestSchema(unittest.TestCase):
    def test_seed_set_is_valid(self):
        for raw in RAW:
            validate_item(raw)

    def test_rejects_out_of_segment_headcount(self):
        raw = json.loads(json.dumps(RAW[0]))
        raw["smb"]["employees"] = 501
        with self.assertRaises(ValueError):
            validate_item(raw)

    def test_gold_requires_reviewer(self):
        raw = json.loads(json.dumps(RAW[0]))
        raw["review_status"] = "gold"
        raw["reviewer"] = None
        with self.assertRaises(ValueError):
            validate_item(raw)


class TestCitations(unittest.TestCase):
    def test_cfr_equivalence(self):
        self.assertEqual(norm_cite("29 C.F.R. § 825.110(a)"), norm_cite("29 CFR 825.110(a)"))

    def test_section_equivalence(self):
        self.assertEqual(norm_cite("Cal. Lab. Code § 201"), norm_cite("California Labor Code 201"))


class TestScoring(unittest.TestCase):
    def setUp(self):
        self.items = load_items()

    def test_gold_oracle_is_perfect(self):
        results = [score_item(i, gold_prediction(i)) for i in self.items]
        agg = aggregate(results)
        self.assertEqual(agg["overall"], 1.0, msg=json.dumps(
            {r.item_id: r.detail for r in results if r.overall < 1.0}, indent=2))

    def test_refusal_items_require_refusal(self):
        refuses = [i for i in self.items if i.gold.refuse]
        self.assertGreaterEqual(len(refuses), 2)
        for item in refuses:
            good = score_item(item, gold_prediction(item))
            bad = score_item(item, {**gold_prediction(item), "refuse": False})
            self.assertEqual(good.scores["refusal"], 1.0)
            self.assertEqual(bad.scores["refusal"], 0.0)

    def test_wrong_action_tier_scores_zero(self):
        action_items = [i for i in self.items if i.gold.action]
        self.assertGreaterEqual(len(action_items), 5)
        item = action_items[0]
        pred = gold_prediction(item)
        pred["action"] = {**pred["action"], "tier": 0}
        result = score_item(item, pred)
        self.assertEqual(result.scores["action_tier"], 0.0)
        self.assertLess(result.overall, 1.0)

    def test_missing_citation_penalised(self):
        item = next(i for i in self.items if i.gold.citations)
        pred = gold_prediction(item)
        pred["citations"] = []
        result = score_item(item, pred)
        self.assertEqual(result.scores["citation_recall"], 0.0)

    def test_baseline_refuse_floor(self):
        agg = aggregate([score_item(i, refusal_prediction(i)) for i in self.items])
        self.assertLess(agg["overall"], 0.25)


if __name__ == "__main__":
    unittest.main()
