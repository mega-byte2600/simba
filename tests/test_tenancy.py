import os
import tempfile
import unittest

HAS_FASTAPI = __import__("importlib.util", fromlist=["find_spec"]).find_spec("fastapi") is not None

if HAS_FASTAPI:
    from fastapi.testclient import TestClient
    from simba import api, db

QUESTION = "We have 12 employees in Ohio. Can we be sued for race discrimination?"


@unittest.skipUnless(HAS_FASTAPI, "fastapi not installed (use .venv/bin/python)")
class TestTenancy(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["SIMBA_DB"] = os.path.join(self.tmp.name, "test.db")
        os.environ["SIMBA_ADMIN_TOKEN"] = "admin-test-token"
        self.client = TestClient(api.app)
        self.client.__enter__()
        db.init()

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.tmp.cleanup()
        os.environ.pop("SIMBA_ADMIN_TOKEN", None)
        os.environ.pop("SIMBA_DB", None)

    def tenant(self, name="Acme"):
        r = self.client.post("/v1/tenants", json={"name": name, "states": ["OH"], "headcount": 12},
                             headers={"X-Admin-Token": "admin-test-token"})
        self.assertEqual(r.status_code, 201, r.text)
        return r.json()

    def auth(self, key):
        return {"Authorization": f"Bearer {key}"}

    def test_admin_token_required(self):
        r = self.client.post("/v1/tenants", json={"name": "NoToken"})
        self.assertEqual(r.status_code, 403)

    def test_tenant_created_with_one_time_key(self):
        body = self.tenant()
        self.assertTrue(body["api_key"].startswith("sk_simba_"))
        self.assertTrue(body["tenant_id"].startswith("t_"))

    def test_invalid_key_rejected(self):
        r = self.client.post("/v1/answers", json={"question": QUESTION},
                             headers=self.auth("sk_simba_nope"))
        self.assertEqual(r.status_code, 401)

    def test_keyed_answer_persists_and_meters(self):
        t = self.tenant()
        r = self.client.post("/v1/answers", json={"question": QUESTION}, headers=self.auth(t["api_key"]))
        self.assertEqual(r.status_code, 200, r.text)
        body = r.json()
        self.assertIn("id", body)
        self.assertEqual(body["coverage"][0]["law"], "Title VII")

        history = self.client.get("/v1/answers", headers=self.auth(t["api_key"])).json()
        self.assertEqual(len(history["answers"]), 1)
        self.assertEqual(history["answers"][0]["id"], body["id"])

        usage = self.client.get("/v1/usage", headers=self.auth(t["api_key"])).json()
        self.assertEqual(usage["usage"]["answer"], 1)

        audit = self.client.get("/v1/audit", headers=self.auth(t["api_key"])).json()
        self.assertTrue(audit["chain_valid"])
        self.assertTrue(any(e["event"] == "answer.created" for e in audit["events"]))

    def test_tenant_cannot_read_another_tenants_answer(self):
        a, b = self.tenant("Alpha"), self.tenant("Beta")
        created = self.client.post("/v1/answers", json={"question": QUESTION},
                                   headers=self.auth(a["api_key"])).json()
        r = self.client.get(f"/v1/answers/{created['id']}", headers=self.auth(b["api_key"]))
        self.assertEqual(r.status_code, 404)

    def test_idempotency_returns_same_answer(self):
        t = self.tenant()
        headers = {**self.auth(t["api_key"]), "Idempotency-Key": "abc-123"}
        first = self.client.post("/v1/answers", json={"question": QUESTION}, headers=headers).json()
        second = self.client.post("/v1/answers", json={"question": QUESTION}, headers=headers).json()
        self.assertEqual(first["id"], second["id"])
        usage = self.client.get("/v1/usage", headers=self.auth(t["api_key"])).json()
        self.assertEqual(usage["usage"]["answer"], 1)

    def test_unkeyed_answer_is_stateless(self):
        r = self.client.post("/v1/answers", json={"question": QUESTION})
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("id", r.json())

    def test_audit_chain_detects_tampering(self):
        t = self.tenant()
        self.client.post("/v1/answers", json={"question": QUESTION}, headers=self.auth(t["api_key"]))
        self.assertTrue(db.verify_audit_chain(t["tenant_id"]))
        with db.connection() as conn:
            conn.execute("UPDATE audit_events SET event = 'tampered' WHERE tenant_id = ?",
                         (t["tenant_id"],))
        self.assertFalse(db.verify_audit_chain(t["tenant_id"]))

    def test_rate_limit(self):
        t = self.tenant()
        old = api.RATE_LIMIT_PER_MIN
        api.RATE_LIMIT_PER_MIN = 1
        try:
            first = self.client.post("/v1/answers", json={"question": QUESTION},
                                     headers=self.auth(t["api_key"]))
            second = self.client.post("/v1/answers", json={"question": QUESTION},
                                      headers=self.auth(t["api_key"]))
        finally:
            api.RATE_LIMIT_PER_MIN = old
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 429)


if __name__ == "__main__":
    unittest.main()
