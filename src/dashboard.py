from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv

from dashboard_data import build_dashboard_payload, read_customer_logs

ASSETS_DIR = Path(__file__).parent / "dashboard_assets"


class DashboardHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        path = urlparse(self.path).path

        if path == "/api/dashboard":
            self.send_dashboard_payload()
            return

        if path in {"/", "/index.html"}:
            self.send_asset("index.html", "text/html; charset=utf-8")
            return

        if path == "/styles.css":
            self.send_asset("styles.css", "text/css; charset=utf-8")
            return

        if path == "/app.js":
            self.send_asset("app.js", "application/javascript; charset=utf-8")
            return

        self.send_error(404)

    def log_message(self, message_format: str, *args: object) -> None:
        del message_format, args
        return

    def send_dashboard_payload(self) -> None:
        try:
            payload = build_dashboard_payload(read_customer_logs())
            status = 200
        except Exception as error:
            payload = {"error": str(error), "configured": False}
            status = 500

        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_asset(self, name: str, content_type: str) -> None:
        body = (ASSETS_DIR / name).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    load_dotenv(".env.local")
    server = ThreadingHTTPServer(("127.0.0.1", 8765), DashboardHandler)
    print("Gert_ti dashboard running at http://127.0.0.1:8765")
    server.serve_forever()


if __name__ == "__main__":
    main()
