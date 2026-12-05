import json
import tempfile
import unittest
from pathlib import Path

from simba import Authority, AuthorityStore
from simba.corpus import (load_authorities, save_authorities, store_from_file,
                          validate)


def auth(id="f1", jur="US", **kw) -> Authority:
    base = dict(id=id, citation="29 C.F.R. § 825.110", text="Twelve months of employment.",
                jurisdiction=jur)
    base.update(kw)
    return Authority(**base)


class TestValidate(unittest.TestCase):
    def test_good_record(self):
        self.assertEqual(validate(auth()), [])

    def test_bad_jurisdiction(self):
        self.assertIn("bad jurisdiction", " ".join(validate(auth(jur="CA"))))

    def test_empty_text(self):
        self.assertTrue(validate(auth(text="  ")))

    def test_inverted_window(self):
        problems = validate(auth(effective_from="2026-01-01", effective_to="2025-01-01"))
        self.assertTrue(any("after effective_to" in p for p in problems))

    def test_bad_status(self):
        self.assertTrue(validate(auth(status="repealed")))


class TestCorpusIO(unittest.TestCase):
    def test_roundtrip_and_merge(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "corpus.jsonl"
            self.assertEqual(save_authorities(p, [auth()]), 1)
            self.assertEqual(len(load_authorities(p)), 1)
            # Re-saving a same-id record replaces it, does not duplicate.
            save_authorities(p, [auth(text="Revised text.")])
            loaded = load_authorities(p)
            self.assertEqual(len(loaded), 1)
            self.assertEqual(loaded[0].text, "Revised text.")
            # A new id adds.
            save_authorities(p, [auth(id="f2")])
            self.assertEqual(len(load_authorities(p)), 2)

    def test_duplicate_id_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "corpus.jsonl"
            line = json.dumps({"id": "x", "citation": "c", "text": "t", "jurisdiction": "US"})
            p.write_text(line + "\n" + line + "\n")
            with self.assertRaises(ValueError):
                load_authorities(p)

    def test_unknown_field_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "corpus.jsonl"
            p.write_text(json.dumps({"id": "x", "citation": "c", "text": "t",
                                     "jurisdiction": "US", "colr": "typo"}) + "\n")
            with self.assertRaises(ValueError):
                load_authorities(p)

    def test_store_from_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "corpus.jsonl"
            save_authorities(p, [auth()])
            store = store_from_file(p)
            self.assertIsNotNone(store.get("f1"))


class TestHardFilters(unittest.TestCase):
    def setUp(self):
        self.store = AuthorityStore([
            auth("fed", "US", citation="29 C.F.R. § 825.110"),
            auth("ca", "US-CA", citation="Cal. Lab. Code § 201"),
            auth("nyc", "US-NY-NYC", citation="NYC Admin. Code § 8-107"),
            auth("old", "US", effective_to="2020-01-01"),
            auth("repealed", "US", status="superseded"),
        ])

    def test_state_footprint_sees_federal_and_own_state_only(self):
        ids = {a.id for a in self.store.eligible(["US-CA"], "2026-12-05")}
        self.assertEqual(ids, {"fed", "ca"})

    def test_federal_only_footprint_does_not_leak_state_law(self):
        ids = {a.id for a in self.store.eligible(["US"], "2026-12-05")}
        self.assertEqual(ids, {"fed"})

    def test_local_law_requires_local_footprint(self):
        self.assertNotIn("nyc", {a.id for a in self.store.eligible(["US-NY"], "2026-12-05")})
        self.assertIn("nyc", {a.id for a in self.store.eligible(["US-NY-NYC"], "2026-12-05")})

    def test_inactive_authority_excluded(self):
        ids = {a.id for a in self.store.eligible(["US"], "2026-12-05")}
        self.assertNotIn("old", ids)
        self.assertNotIn("repealed", ids)


if __name__ == "__main__":
    unittest.main()
