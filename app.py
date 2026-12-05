"""HTTP adapter for the upstream Wisecow fortune and cowsay commands."""
import html
import os
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit


def wisdom():
    fortune = subprocess.check_output(["fortune"], timeout=2)
    cow = subprocess.run(
        ["cowsay", "-n"], input=fortune, capture_output=True, check=True, timeout=2
    )
    return cow.stdout.decode("utf-8", errors="replace")


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/healthz":
            return self.respond(200, "ok\n")
        if path != "/":
            return self.respond(404, "Not found\n")
        try:
            message = html.escape(wisdom())
        except (OSError, subprocess.SubprocessError):
            return self.respond(503, "Wisdom temporarily unavailable\n")
        self.respond(200, f"<!doctype html><meta charset=utf-8><title>Wisecow</title><pre>{message}</pre>\n", "text/html")

    def respond(self, status, body, media_type="text/plain"):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", f"{media_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    host = os.environ.get("WISECOW_BIND", "0.0.0.0")
    port = int(os.environ.get("WISECOW_PORT", "4499"))
    ThreadingHTTPServer((host, port), Handler).serve_forever()
