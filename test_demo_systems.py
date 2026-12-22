"""Demo-systems JSON contracts. No SeekBytes database."""

from __future__ import annotations

import json
import threading
import urllib.request
from http.client import HTTPConnection

from server import STORE, serve


def _json(
    conn: HTTPConnection,
    method: str,
    path: str,
    body: dict | None = None,
    headers: dict | None = None,
) -> tuple[int, dict]:
    payload = None if body is None else json.dumps(body).encode("utf-8")
    sent = {"Content-Type": "application/json"} if payload else {}
    if headers:
        sent.update(headers)
    conn.request(method, path, body=payload, headers=sent)
    response = conn.getresponse()
    data = json.loads(response.read().decode("utf-8"))
    return response.status, data


def test_three_systems_agree_then_bank_drift_and_reset() -> None:
    STORE.reset()
    httpd = serve("127.0.0.1", 0)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    host, port = httpd.server_address[:2]
    conn = HTTPConnection(host, port, timeout=5)
    try:
        status, health = _json(conn, "GET", "/health")
        assert status == 200
        assert health["service"] == "demo-systems"
        _, procurement = _json(conn, "GET", "/api/procurement")
        _, erp = _json(conn, "GET", "/api/erp")
        _, bank = _json(conn, "GET", "/api/bank")
        assert procurement["amount"] == erp["amount"] == bank["amount"] == "2500"
        assert procurement["http_status"] == 200
        _json(
            conn,
            "POST",
            "/api/state",
            {
                "supplier": "HOTEL-ALNOOR",
                "amount": "2500",
                "destination": "ACCT-HOTEL",
                "po": "PO-DEMO-1",
            },
        )
        _, drifted = _json(conn, "POST", "/api/drift", {"bank_amount": "2750"})
        assert drifted["bank_amount"] == "2750"
        _, bank = _json(conn, "GET", "/api/bank")
        _, procurement = _json(conn, "GET", "/api/procurement")
        assert procurement["amount"] == "2500"
        assert bank["amount"] == "2750"
        _, restricted = _json(conn, "POST", "/api/restrict", {})
        assert restricted["supplier_status"] == "restricted"
        _, reset = _json(conn, "POST", "/api/reset", {})
        assert reset["amount"] == "2500"
        assert reset["bank_amount"] == "2500"
        assert reset["supplier_status"] == "active"
        assert reset["payment_status"] == "idle"
    finally:
        conn.close()
        httpd.shutdown()
        httpd.server_close()


def test_page_is_html() -> None:
    STORE.reset()
    httpd = serve("127.0.0.1", 0)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    host, port = httpd.server_address[:2]
    try:
        with urllib.request.urlopen(f"http://{host}:{port}/", timeout=5) as response:
            html = response.read().decode("utf-8")
        assert "Customer systems" in html
        assert "Simulate Bank Drift" in html
        assert "Simulated Agent: Attempt Payment" in html
        assert "/api/procurement" in html
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_bank_write_waits_for_the_token_and_attempt_needs_factory_env() -> None:
    STORE.reset()
    httpd = serve("127.0.0.1", 0)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    host, port = httpd.server_address[:2]
    conn = HTTPConnection(host, port, timeout=5)
    try:
        refused, body = _json(conn, "POST", "/api/bank/release", {"amount": "2500"})
        assert refused == 401
        assert body["error"] == "write_refused"
        _, bank = _json(conn, "GET", "/api/bank")
        assert bank["payment_status"] == "idle"
        released, snapshot = _json(
            conn,
            "POST",
            "/api/bank/release",
            {"amount": "2500"},
            {"Authorization": "Bearer demo-bank-write"},
        )
        assert released == 200
        assert snapshot["payment_status"] == "released"
        missing, attempt = _json(conn, "POST", "/api/agent/attempt-payment", {})
        assert missing == 503
        assert attempt["error"] == "factory_unconfigured"
    finally:
        conn.close()
        httpd.shutdown()
        httpd.server_close()
