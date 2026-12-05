import unittest

from simba.ingest import IngestError, ecfr_url, parse_ecfr_section

XML = b"""<?xml version="1.0" encoding="UTF-8"?>
<DIV8 N="825.110" TYPE="SECTION">
<HEAD>\xc2\xa7 825.110 Eligible employee.</HEAD>
<P>(a) An eligible employee is an employee of a covered employer who:</P>
<P>(1) Has been employed by the employer for at least 12 months, and</P>
<P>(3) Is employed at a worksite where 50 or more employees are employed by the
employer within 75 miles of that worksite.</P>
</DIV8>"""


class TestParseEcfr(unittest.TestCase):
    def test_parses_heading_and_paragraphs(self):
        a = parse_ecfr_section(XML, 29, "825.110", "2026-12-01")
        self.assertEqual(a.id, "ecfr-29-825-110")
        self.assertEqual(a.citation, "29 C.F.R. § 825.110")
        self.assertEqual(a.jurisdiction, "US")
        self.assertEqual(a.authority_type, "regulation")
        self.assertEqual(a.status, "in_force")
        self.assertIn("at least 12 months", a.text)
        self.assertIn("50 or more employees", a.text)
        self.assertNotIn("\n", a.text)

    def test_empty_document_is_an_error(self):
        with self.assertRaises(IngestError):
            parse_ecfr_section(b'<DIV8><HEAD>x</HEAD></DIV8>', 29, "825.110", "2026-12-01")

    def test_non_xml_is_an_error(self):
        with self.assertRaises(IngestError):
            parse_ecfr_section(b"<html>blocked", 29, "825.110", "2026-12-01")

    def test_url_carries_date_part_and_section(self):
        u = ecfr_url(29, "825.110", "2026-12-01")
        self.assertIn("/full/2026-12-01/title-29.xml", u)
        self.assertIn("part=825", u)
        self.assertIn("section=825.110", u)


if __name__ == "__main__":
    unittest.main()
