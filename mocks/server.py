"""Dependency-free, loopback-only scenario mock. No real credentials or persistence."""

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

SCENARIOS = json.loads((Path(__file__).parent / "scenarios.json").read_text())
ORIGINS = {"http://localhost:5173", "http://127.0.0.1:5173"}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def respond(self, status, body, headers=None):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        origin = self.headers.get("Origin")
        if origin in ORIGINS:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        data = b"" if status == 204 else json.dumps(body).encode()
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        if self.headers.get("Origin") not in ORIGINS:
            return self.respond(403, {"detail": "Origin not allowed"})
        self.respond(
            204,
            None,
            {
                "Access-Control-Allow-Methods": "GET,POST,PUT,DELETE,OPTIONS",
                "Access-Control-Allow-Headers": "Authorization,Content-Type",
            },
        )

    def dispatch(self):
        url = urlsplit(self.path)
        allowed = {
            "/health": ("GET",),
            "/api/v1/items": ("GET", "POST"),
            "/api/v1/items/1": ("GET", "PUT", "DELETE"),
        }
        if url.path not in allowed:
            return self.respond(404, {"detail": "Item not found"})
        if self.command not in allowed[url.path]:
            return self.respond(
                405, {"detail": "Method Not Allowed"}, {"Allow": ", ".join(allowed[url.path])}
            )
        scenario = parse_qs(url.query).get("scenario", ["success"])[0]
        if url.path == "/health":
            if scenario == "unavailable":
                return self.respond(503, {"detail": "Database unavailable"})
            return self.respond(200, {"status": "ok"})
        fixture = SCENARIOS.get(scenario)
        if fixture is None:
            return self.respond(400, {"detail": "Unknown scenario"})
        if scenario != "success":
            return self.respond(fixture["status"], fixture["body"], fixture.get("headers"))
        item = fixture["body"][0]
        if self.command in ("POST", "PUT"):
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 4096:
                    return self.respond(413, {"detail": "Body size must be 1-4096 bytes"})
                body = json.loads(self.rfile.read(length))
                if (
                    not isinstance(body, dict)
                    or not isinstance(body.get("title"), str)
                    or not 1 <= len(body["title"]) <= 120
                    or not body["title"].strip()
                ):
                    raise ValueError()
                if set(body) - {"title", "completed"} or not isinstance(
                    body.get("completed", False), bool
                ):
                    raise ValueError()
            except (ValueError, TypeError):
                error = SCENARIOS["validation"]
                return self.respond(error["status"], error["body"])
            return self.respond(
                201 if self.command == "POST" else 200,
                {
                    "id": 1,
                    "title": body["title"].strip(),
                    "completed": body.get("completed", False),
                },
            )
        if self.command == "DELETE":
            return self.respond(204, None)
        return self.respond(200, fixture["body"] if url.path.endswith("items") else item)

    do_GET = dispatch
    do_POST = dispatch
    do_PUT = dispatch
    do_DELETE = dispatch


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=4010)
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print("Scenario mock: http://127.0.0.1:" + str(server.server_port), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
