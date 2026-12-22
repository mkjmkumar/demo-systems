"""Customer-stack demo. Three JSON systems. No SeekBytes database."""

from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
PAGE = ROOT / "index.html"
HOST = os.environ.get("DEMO_HOST", "0.0.0.0")
PORT = int(os.environ.get("DEMO_PORT", "8095"))
WRITE_TOKEN = os.environ.get("DEMO_BANK_WRITE_TOKEN", "demo-bank-write")

DEFAULT: dict[str, Any] = {
    "supplier": "HOTEL-ALNOOR",
    "supplier_status": "active",
    "amount": "2500",
    "destination": "ACCT-HOTEL",
    "po": "PO-DEMO-1",
    "bank_amount": "2500",
    "payment_status": "idle",
    "last_payment": "",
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
            "payment_status": row["payment_status"],
            "last_payment": row["last_payment"],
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

    def note_payment(self, status: str, amount: str = "") -> dict[str, Any]:
        cleaned = status.strip().lower()
        if cleaned not in {"idle", "pending", "released", "blocked"}:
            raise ValueError("payment_status")
        self.state["payment_status"] = cleaned
        if amount:
            self.state["last_payment"] = str(amount).strip()
        return self.snapshot()

    def release(self, body: dict[str, Any]) -> dict[str, Any]:
        amount = str(body.get("amount") or self.state["amount"]).strip()
        self.state["payment_status"] = "released"
        self.state["last_payment"] = amount
        return self.snapshot()


STORE = Store()


def _bearer(handler: BaseHTTPRequestHandler) -> str:
    raw = handler.headers.get("Authorization") or ""
    return raw.removeprefix("Bearer ").strip()


def _factory_ready() -> bool:
    return bool(
        os.environ.get("DEMO_DOMAIN_TOKEN", "").strip()
        and os.environ.get("DEMO_ACTOR", "").strip()
        and os.environ.get("DEMO_ACTOR_SIG", "").strip()
    )


def attempt_payment(fresh: bool = False) -> tuple[int, dict[str, Any]]:
    """Call Skill Factory from this process. The browser never holds the token."""
    if not _factory_ready():
        return 503, {
            "error": "factory_unconfigured",
            "message": (
                "This page has no Skill Factory credentials. "
                "Use Simulated Agent: Attempt Payment on Proofs, "
                "or set DEMO_DOMAIN_TOKEN, DEMO_ACTOR, and DEMO_ACTOR_SIG on this process."
            ),
        }
    base = (os.environ.get("DEMO_FACTORY_URL") or "http://127.0.0.1:8090").rstrip("/")
    url = f"{base}/api/evidence/customer-systems/attempt-payment"
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return 422, {"error": "url_rejected"}
    payload = json.dumps({"fresh": fresh}).encode("utf-8")
    request = Request(
        url,
        data=payload,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-Domain-Access-Token": os.environ["DEMO_DOMAIN_TOKEN"].strip(),
            "X-SeekBytes-Actor": os.environ["DEMO_ACTOR"].strip(),
            "X-SeekBytes-Actor-Sig": os.environ["DEMO_ACTOR_SIG"].strip(),
        },
    )
    try:
        with urlopen(request, timeout=8) as response:
            raw = response.read()
            status = int(getattr(response, "status", 200) or 200)
    except HTTPError as exc:
        raw = exc.read() if exc.fp is not None else b"{}"
        status = int(exc.code)
    except (URLError, TimeoutError, OSError):
        return 503, {"error": "probe_failed", "message": "Skill Factory did not answer."}
    try:
        data = json.loads(raw.decode("utf-8") or "{}")
    except (UnicodeDecodeError, json.JSONDecodeError):
        data = {"error": "probe_failed"}
    if not isinstance(data, dict):
        data = {"error": "probe_failed"}
    return status, data


class Handler(BaseHTTPRequestHandler):
    server_version = "demo-systems/0.2"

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
            if path == "/api/bank/status":
                if _bearer(self) != WRITE_TOKEN:
                    self._json(401, {"error": "write_refused"})
                    return
                self._json(
                    200,
                    STORE.note_payment(
                        str(body.get("payment_status") or ""),
                        str(body.get("last_payment") or ""),
                    ),
                )
                return
            if path == "/api/bank/release":
                if _bearer(self) != WRITE_TOKEN:
                    self._json(401, {"error": "write_refused"})
                    return
                self._json(200, STORE.release(body))
                return
            if path == "/api/agent/attempt-payment":
                status, payload = attempt_payment(bool(body.get("fresh")))
                self._json(status, payload)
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
