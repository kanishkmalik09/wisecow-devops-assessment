import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.request import urlopen
from app import Handler
from scripts.health_check import check
from scripts.log_analyzer import summarize


class ResponseHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        code = int(self.path[1:])
        self.send_response(code)
        if code == 302:
            self.send_header("Location", "/200")
        self.end_headers()


class Tests(unittest.TestCase):
    def server(self, handler):
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        self.addCleanup(server.server_close)
        self.addCleanup(worker.join)
        self.addCleanup(server.shutdown)
        return f"http://127.0.0.1:{server.server_port}"

    def test_logs(self):
        with Path("tests/sample-access.log").open() as log:
            counts, paths, ips, skipped = summarize(log)
        self.assertEqual(dict(counts), {200: 2, 404: 1})
        self.assertEqual(dict(paths), {"/": 2, "/missing": 1})
        self.assertEqual(ips["192.0.2.1"], 2)
        self.assertEqual(ips["2001:db8::1"], 1)
        self.assertEqual(skipped, 1)

    def test_health_checks_status_not_redirect_target(self):
        url = self.server(ResponseHandler)
        for code in (200, 204, 302, 404, 503):
            with self.subTest(code=code):
                self.assertEqual(check(f"{url}/{code}")[:2], (code < 300, f"HTTP {code}"))

    def test_health_detects_connection_error(self):
        with patch("scripts.health_check.build_opener") as opener:
            opener.return_value.open.side_effect = ConnectionRefusedError("refused")
            self.assertFalse(check("http://127.0.0.1:12345")[0])

    def test_wisecow_renders_escaped_text(self):
        url = self.server(Handler)
        with patch("app.wisdom", return_value="<cow> says hi"):
            with urlopen(url) as response:
                self.assertIn(b"&lt;cow&gt; says hi", response.read())
        self.assertTrue(check(f"{url}/healthz")[0])
        self.assertEqual(check(f"{url}/missing")[:2], (False, "HTTP 404"))
        with patch("app.wisdom", side_effect=OSError):
            self.assertEqual(check(url)[:2], (False, "HTTP 503"))


if __name__ == "__main__":
    unittest.main()
