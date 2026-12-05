import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from simba import Authority
from simba.cli import main
from simba.corpus import save_authorities

CA201 = Authority(
    "ca201", "Cal. Lab. Code § 201",
    "An employer must pay final wages, including accrued vacation, immediately at discharge. "
    "If an employer willfully fails to pay, the wages continue as a penalty.",
    "US-CA",
)

FMLA = Authority(
    "fmla110", "29 C.F.R. § 825.110",
    "An eligible employee must have been employed by the employer for at least 12 months "
    "and must have at least 1,250 hours of service.",
    "US",
)


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class TestCli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.corpus = Path(self.tmp.name) / "corpus.jsonl"
        save_authorities(self.corpus, [CA201, FMLA])

    def tearDown(self):
        self.tmp.cleanup()

    def test_ask_json_returns_verified_citation(self):
        code, out, _ = run(["ask", "When must we pay final wages at discharge in California?",
                            "--corpus", str(self.corpus), "--state", "CA", "--json"])
        payload = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(payload["footprint"], ["US", "US-CA"])
        cites = payload["answer"]["citations"]
        self.assertTrue(cites and cites[0]["verified"])
        self.assertEqual(cites[0]["authority_id"], "ca201")
        self.assertIsNone(payload["halted"])

    def test_state_flag_accepts_full_jurisdiction(self):
        code, out, _ = run(["ask", "When must we pay final wages at discharge?",
                            "--corpus", str(self.corpus), "--state", "US-CA", "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["footprint"], ["US", "US-CA"])

    def test_human_output_names_evidence_and_source(self):
        _, out, _ = run(["ask", "How many months must an employee work before leave eligibility?",
                         "--corpus", str(self.corpus), "--state", "OH", "--employees", "40"])
        self.assertIn("EVIDENCE", out)
        self.assertIn("[verified] 29 C.F.R. § 825.110", out)
        self.assertIn("ANSWER", out)

    def test_out_of_scope_exits_2(self):
        code, out, _ = run(["ask", "Do we need a works council in Germany?",
                            "--corpus", str(self.corpus), "--json"])
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out)["halted"], "out_of_scope")

    def test_missing_corpus_exits_1(self):
        code, _, err = run(["ask", "anything", "--corpus", str(self.corpus) + ".nope"])
        self.assertEqual(code, 1)
        self.assertIn("corpus not found", err)

    def test_bad_fact_exits_1(self):
        code, _, err = run(["ask", "anything", "--corpus", str(self.corpus), "--fact", "oops"])
        self.assertEqual(code, 1)
        self.assertIn("key=value", err)

    def test_corpus_summary(self):
        code, out, _ = run(["corpus", str(self.corpus)])
        self.assertEqual(code, 0)
        self.assertIn("2 authorities", out)
        self.assertIn("US-CA=1", out)


if __name__ == "__main__":
    unittest.main()
