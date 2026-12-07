import unittest

from simba.documents import draft


class TestDocuments(unittest.TestCase):
    def test_handbook_checklist_is_complete(self):
        d = draft("Draft the required policy set for a California employee handbook "
                  "for a 65-person professional services company.")
        assert d is not None
        self.assertEqual(d.id, "handbook")
        self.assertTrue(all(c["present"] for c in d.checklist()))
        self.assertIn("final pay", d.text.lower())

    def test_offer_letter_state_variants(self):
        ca = draft("Draft an offer letter for a California non-exempt hourly operations coordinator.")
        tx = draft("Draft an offer letter for a Texas salaried exempt manager.")
        assert ca is not None and tx is not None
        self.assertIn("non-exempt status", ca.text.lower())
        self.assertIn("hourly rate", ca.text.lower())
        self.assertIn("exempt status", tx.text.lower())
        self.assertIn("salary", tx.text.lower())
        self.assertNotIn("pay scale", tx.text.lower())

    def test_separation_letter_mentions_release_caution(self):
        d = draft("Draft a termination letter for a non-exempt employee being laid off in Texas.")
        assert d is not None
        self.assertIn("no release of claims", d.text.lower())
        self.assertIn("COBRA", d.text)

    def test_designation_notice_timing(self):
        d = draft("Draft the FMLA designation notice for an eligible employee whose leave we are approving.")
        assert d is not None
        self.assertIn("five business days", d.text.lower())
        self.assertIn("amount of leave", d.text.lower())

    def test_unknown_document_abstains(self):
        self.assertIsNone(draft("Write a severance agreement for a departing executive."))


if __name__ == "__main__":
    unittest.main()
