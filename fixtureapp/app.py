"""Minimal stdlib HTTP API — the smoke gate's target.

GET /health          -> 200 {"status": "ok"}
GET /add?a=1&b=2     -> 200 {"result": 3.0}

API-level smoke only (D13: no GUI on s1). tests/smoke.sh starts this,
curls both endpoints, and kills it.
"""
import argparse
import http.server
import json
import urllib.parse

from fixtureapp import calc


class Handler(http.server.BaseHTTPRequestHandler):
    def _json(self, code: int, doc: dict) -> None:
        body = json.dumps(doc).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        url = urllib.parse.urlparse(self.path)
        if url.path == "/health":
            self._json(200, {"status": "ok"})
            return
        if url.path == "/add":
            q = urllib.parse.parse_qs(url.query)
            try:
                a = float(q["a"][0])
                b = float(q["b"][0])
            except (KeyError, ValueError, IndexError):
                self._json(400, {"error": "need numeric a and b"})
                return
            self._json(200, {"result": calc.add(a, b)})
            return
        self._json(404, {"error": "not found"})

    def log_message(self, format: str, *args: object) -> None:
        pass


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8123)
    args = ap.parse_args()
    http.server.HTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
