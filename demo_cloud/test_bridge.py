"""Standard-library contract tests against a local stub; not full repository tests."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import tempfile
import threading
import unittest

from backend import Api, DemoError
from metrics import read_evaluation, read_tests, pct


class Stub(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, code, data):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def do_GET(self):
        self.reply(200, {"status":"ok","generator":"extractive","transport":"mcp"})

    def do_POST(self):
        if self.headers.get("X-API-Key") != "test-key":
            self.reply(401, {})
            return
        payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/api/runs":
            self.reply(200, {"id":"12345678-1234-1234-1234-123456789abc",
                             "answer":payload["question"],"route":payload["route"],"status":"completed"})
        elif self.path.endswith("/decision"):
            self.reply(200, {"status":payload["decision"]})
        else:
            self.reply(404, {})


class BridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1",0), Stub)
        cls.thread = threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def test_health_and_run(self):
        api = Api(self.url,"test-key")
        self.assertEqual(api.health()["status"],"ok")
        self.assertEqual(api.run("Example query","knowledge")["route"],"knowledge")

    def test_decision(self):
        api = Api(self.url,"test-key")
        self.assertEqual(api.decide("12345678-1234-1234-1234-123456789abc","approved")["status"],"approved")

    def test_auth_error(self):
        with self.assertRaisesRegex(DemoError,"API key rejected"):
            Api(self.url).run("Example query")

    def test_invalid_input(self):
        api = Api(self.url,"test-key")
        for q,r in [("a","auto"),("a"*1001,"auto"),("valid query","unknown")]:
            with self.assertRaises(DemoError):
                api.run(q,r)
        with self.assertRaises(DemoError):
            api.decide("../anything","approved")
        with self.assertRaises(DemoError):
            Api("http://example.com")
        with self.assertRaises(DemoError):
            Api("https://example.com/a")

    def test_metrics_bom_and_missing(self):
        with tempfile.TemporaryDirectory() as p:
            root = Path(p)
            self.assertEqual(read_evaluation(root),{})
            (root/"final_evaluation_results.txt").write_text('{"cases":10}',encoding="utf-8-sig")
            self.assertEqual(read_evaluation(root)["cases"],10)
            (root/"final_test_results.txt").write_text("9 passed, 1 skipped",encoding="utf-8-sig")
            self.assertEqual(read_tests(root),{"passed":9,"skipped":1})
        self.assertEqual(pct(1),"100.0%")
        self.assertEqual(pct(None),"—")


if __name__ == "__main__":
    unittest.main()
