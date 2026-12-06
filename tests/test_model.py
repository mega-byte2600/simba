import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from simba import Authority
from simba.model import ModelError, OpenAICompatibleComposer, parse_draft

EVIDENCE = [Authority("ca201", "Cal. Lab. Code § 201",
                      "If an employer discharges an employee, the wages earned and unpaid "
                      "at the time of discharge are due and payable immediately.", "US-CA")]


class _Handler(BaseHTTPRequestHandler):
    response_text = ""

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        self.rfile.read(length)
        body = json.dumps({"choices": [{"message": {"content": self.response_text}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def serve(text: str) -> tuple[ThreadingHTTPServer, str]:
    handler = type("H", (_Handler,), {"response_text": text})
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}/v1"


class TestParseDraft(unittest.TestCase):
    def test_parses_plain_json(self):
        text = json.dumps({"answer": "Immediately.", "rule": "final pay",
                           "citations": [{"citation": "Cal. Lab. Code § 201",
                                          "quote": "due and payable immediately"}],
                           "confidence": "high"})
        d = parse_draft(text, EVIDENCE)
        self.assertEqual(d.confidence, "high")
        self.assertEqual(d.cited[0][0], "Cal. Lab. Code § 201")

    def test_parses_fenced_json(self):
        text = '```json\n{"answer": "x", "citations": [], "confidence": "low"}\n```'
        self.assertEqual(parse_draft(text, EVIDENCE).confidence, "low")

    def test_invented_citation_is_discarded(self):
        text = json.dumps({"answer": "x", "citations": [
            {"citation": "Fake Stat. § 1", "quote": "nonsense"}], "confidence": "high"})
        self.assertEqual(parse_draft(text, EVIDENCE).cited, [])

    def test_non_json_raises(self):
        with self.assertRaises(ModelError):
            parse_draft("Sorry, I cannot help with that.", EVIDENCE)


class TestTransport(unittest.TestCase):
    def test_composer_posts_and_parses(self):
        text = json.dumps({"answer": "Final wages are due immediately.",
                           "rule": "discharge", "confidence": "high",
                           "citations": [{"citation": "Cal. Lab. Code § 201",
                                          "quote": "due and payable immediately"}]})
        server, base = serve(text)
        try:
            c = OpenAICompatibleComposer(base_url=base, api_key="test", model="stub")
            d = c.compose("When must final wages be paid?", EVIDENCE, {"employees": 20})
        finally:
            server.shutdown()
        self.assertIn("immediately", d.answer)
        self.assertEqual(d.cited[0][0], "Cal. Lab. Code § 201")

    def test_missing_config_raises(self):
        with self.assertRaises(ModelError):
            OpenAICompatibleComposer(base_url="", api_key="", model="")


if __name__ == "__main__":
    unittest.main()
