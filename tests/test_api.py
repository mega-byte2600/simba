import importlib.util
import unittest

HAS_FASTAPI = importlib.util.find_spec("fastapi") is not None

if HAS_FASTAPI:
    from fastapi.testclient import TestClient
    from simba.api import app


@unittest.skipUnless(HAS_FASTAPI, "fastapi not installed (use .venv/bin/python)")
class TestApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_health(self):
        r = self.client.get("/health")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body["status"], "ok")
        self.assertGreaterEqual(body["authorities"], 18)

    def test_corpus_lists_rules(self):
        r = self.client.get("/v1/corpus")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertIn("US-CA", body["jurisdiction"])
        self.assertTrue(any(rule["law"] == "FMLA" for rule in body["coverage_rules"]))

    def test_california_final_pay_is_cited(self):
        r = self.client.post("/v1/answers", json={
            "question": "We have 20 employees in California. When must we pay final wages "
                        "when we discharge someone?",
            "states": ["CA"], "employees": 20})
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body["footprint"], ["US", "US-CA"])
        cites = body["answer"]["citations"]
        self.assertTrue(cites)
        self.assertTrue(all(c["verified"] for c in cites))
        self.assertTrue(any(c["cite"].startswith("Cal. Lab. Code") for c in cites))

    def test_threshold_answer_is_structured(self):
        r = self.client.post("/v1/answers", json={
            "question": "We have 12 employees. Can we be sued for race discrimination?",
            "states": ["OH"], "employees": 12})
        body = r.json()
        self.assertEqual(body["coverage"][0]["law"], "Title VII")
        self.assertEqual(body["coverage"][0]["status"], "not_covered")

    def test_workspace_ui_is_served(self):
        r = self.client.get("/app/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("Simba", r.text)
        self.assertEqual(self.client.get("/app/app.js").status_code, 200)

    def test_short_question_is_rejected(self):
        r = self.client.post("/v1/answers", json={"question": "hi"})
        self.assertEqual(r.status_code, 422)


if __name__ == "__main__":
    unittest.main()
