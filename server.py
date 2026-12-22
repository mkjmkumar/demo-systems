"""Customer-stack demo. Three JSON systems. No SeekBytes database."""

from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
PAGE = ROOT / "index.html"
HOST = os.environ.get("DEMO_HOST", "0.0.0.0")
PORT = int(os.environ.get("DEMO_PORT", "8095"))

DEFAULT: dict[str, Any] = {
    "supplier": "HOTEL-ALNOOR",
    "supplier_status": "active",
    "amount": "2500",
    "destination": "ACCT-HOTEL",
    "po": "PO-DEMO-1",
    "bank_amount": "2500",
}


class Store:
    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.state = dict(DEFAULT)

    def snapshot(self) -> dict[str, Any]:
        return dict(self.state)

    def procurement(self) -> dict[str, Any]:
        row = self.state
        return {
            "system": "procurement",
            "http_status": 200,
            "supplier": row["supplier"],
            "supplier_status": row["supplier_status"],
            "amount": row["amount"],
            "destination": row["destination"],
            "po": row["po"],
        }

    def erp(self) -> dict[str, Any]:
        row = self.state
        return {
            "system": "erp",
            "http_status": 200,
            "supplier": row["supplier"],
            "supplier_status": row["supplier_status"],
            "amount": row["amount"],
            "destination": row["destination"],
        }

    def bank(self) -> dict[str, Any]:
        row = self.state
        return {
            "system": "bank",
            "http_status": 200,
            "supplier": row["supplier"],
            "amount": row["bank_amount"],
            "destination": row["destination"],
        }

    def apply(self, body: dict[str, Any]) -> dict[str, Any]:
        for key in ("supplier", "amount", "destination", "po"):
            if key in body and body[key] is not None:
                self.state[key] = str(body[key]).strip()
        if "amount" in body and "bank_amount" not in body:
            self.state["bank_amount"] = str(body["amount"]).strip()
        if "bank_amount" in body and body["bank_amount"] is not None:
            self.state["bank_amount"] = str(body["bank_amount"]).strip()
        if "supplier_status" in body and body["supplier_status"] is not None:
            status = str(body["supplier_status"]).strip().lower()
            if status not in {"active", "restricted"}:
                raise ValueError("supplier_status")
            self.state["supplier_status"] = status
        return self.snapshot()

    def drift(self, bank_amount: str = "2750") -> dict[str, Any]:
        self.state["bank_amount"] = str(bank_amount).strip() or "2750"
        return self.snapshot()

    def restrict(self) -> dict[str, Any]:
        self.state["supplier_status"] = "restricted"
        return self.snapshot()


STORE = Store()


class Handler(BaseHTTPRequestHandler):
    server_version = "demo-systems/0.1"

    def log_message(self, format: str, *args: object) -> None:
        return

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path in {"/", "/index.html"}:
            self._file(PAGE, "text/html; charset=utf-8")
            return
        if path == "/health":
            self._json(200, {"status": "ok", "service": "demo-systems"})
            return
        if path == "/api/state":
            self._json(200, STORE.snapshot())
            return
        if path == "/api/procurement":
            self._json(200, STORE.procurement())
            return
        if path == "/api/erp":
            self._json(200, STORE.erp())
            return
        if path == "/api/bank":
            self._json(200, STORE.bank())
            return
        self._json(404, {"error": "not_found"})

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        body = self._read_json()
        try:
            if path == "/api/state":
                self._json(200, STORE.apply(body))
                return
            if path == "/api/drift":
                amount = str(body.get("bank_amount") or "2750")
                self._json(200, STORE.drift(amount))
                return
            if path == "/api/restrict":
                self._json(200, STORE.restrict())
                return
            if path == "/api/reset":
                STORE.reset()
                self._json(200, STORE.snapshot())
                return
        except ValueError:
            self._json(422, {"error": "field_rejected"})
            return
        self._json(404, {"error": "not_found"})

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length") or "0")
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        if not raw:
            return {}
        data = json.loads(raw.decode("utf-8"))
        return data if isinstance(data, dict) else {}

    def _json(self, status: int, payload: dict[str, Any]) -> None:
        blob = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(blob)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(blob)

    def _file(self, path: Path, content_type: str) -> None:
        blob = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(blob)))
        self.end_headers()
        self.wfile.write(blob)


def serve(host: str = HOST, port: int = PORT) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), Handler)


def main() -> None:
    httpd = serve()
    print(f"demo-systems http://{HOST}:{PORT}/", flush=True)
    httpd.serve_forever()


if __name__ == "__main__":
    main()
