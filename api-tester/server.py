"""Lightweight local server and CORS-free proxy for the SaaS Microservices API Tester UI."""

from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

STATIC_DIR = Path(__file__).resolve().parent
ALLOWED_LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


class ApiTesterHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC_DIR), **kwargs)

    def log_message(self, format: str, *args) -> None:
        # Keep console output concise
        print(f"[api-tester] {self.address_string()} - {format % args}")

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_POST(self) -> None:
        if self.path != "/proxy":
            self._send_json(404, {"error": "Not found"})
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            raw_payload = self.rfile.read(content_length)
            payload = json.loads(raw_payload.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            self._send_json(400, {"error": f"Invalid proxy payload: {exc}"})
            return

        target_url = str(payload.get("url", "")).strip()
        method = str(payload.get("method", "GET")).upper().strip()
        req_headers = payload.get("headers") or {}
        req_body = payload.get("body")

        parsed = urllib.parse.urlparse(target_url)
        if parsed.scheme not in {"http", "https"} or parsed.hostname not in ALLOWED_LOCAL_HOSTS:
            self._send_json(
                400,
                {
                    "error": (
                        "Proxy only forwards to localhost / 127.0.0.1 URLs. "
                        f"Received: {target_url!r}"
                    )
                },
            )
            return

        body_bytes = None
        if req_body is not None and method not in {"GET", "HEAD"}:
            if isinstance(req_body, (dict, list)):
                body_bytes = json.dumps(req_body).encode("utf-8")
            else:
                body_bytes = str(req_body).encode("utf-8")

        clean_headers = {
            str(k): str(v)
            for k, v in req_headers.items()
            if str(k).lower() not in {"host", "content-length"}
        }

        request = urllib.request.Request(
            target_url,
            data=body_bytes,
            headers=clean_headers,
            method=method,
        )

        started = time.perf_counter()
        try:
            with urllib.request.urlopen(request, timeout=20) as resp:
                raw_resp = resp.read()
                status_code = resp.status
                resp_headers = dict(resp.headers.items())
        except urllib.error.HTTPError as exc:
            raw_resp = exc.read()
            status_code = exc.code
            resp_headers = dict(exc.headers.items()) if exc.headers else {}
        except urllib.error.URLError as exc:
            elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
            self._send_json(
                502,
                {
                    "ok": False,
                    "status": 502,
                    "elapsed_ms": elapsed_ms,
                    "headers": {},
                    "body": json.dumps(
                        {
                            "error": "Could not reach microservice",
                            "detail": str(exc.reason),
                            "target_url": target_url,
                        }
                    ),
                },
            )
            return

        elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
        body_text = raw_resp.decode("utf-8", errors="replace")
        self._send_json(
            200,
            {
                "ok": 200 <= status_code < 300,
                "status": status_code,
                "elapsed_ms": elapsed_ms,
                "headers": resp_headers,
                "body": body_text,
            },
        )

    def _send_json(self, status_code: int, data: dict) -> None:
        encoded = json.dumps(data).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the SaaS Microservices API Tester UI.")
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=3000, help="Port to bind (default: 3000)")
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), ApiTesterHandler)
    print(f"API Tester UI running at http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down API Tester UI...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
