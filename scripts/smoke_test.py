"""Gate 0 Automated Smoke Test for Graftcode Gateway single-port (7860) + /mcp."""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request

BASE_URL = os.environ.get("GATEWAY_URL", "http://127.0.0.1:7860").rstrip("/")


def http_req(method: str, path: str, body: dict | None = None, headers: dict | None = None):
    url = f"{BASE_URL}{path}"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req_headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace"), dict(resp.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace"), dict(e.headers)


def wait_for_status(timeout_s: int = 45) -> bool:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            code, text, _ = http_req("GET", "/status")
            if code == 200:
                print(f"[PASS] GET /status -> {code} ({text.strip()[:80]})")
                return True
        except Exception:
            pass
        time.sleep(2)
    print("[FAIL] Gateway did not become ready on /status within timeout")
    return False


def test_mcp_initialize() -> bool:
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "gate0-smoke", "version": "0.1.0"},
        },
    }
    code, text, headers = http_req("POST", "/mcp", body=payload)
    print(f"[INFO] POST /mcp initialize -> HTTP {code} | body={text[:300]}")
    if code in (200, 202):
        print("[PASS] Native /mcp endpoint responded cleanly on port 7860")
        return True
    print("[FAIL] /mcp initialize failed")
    return False


def test_local_receiver_unit() -> bool:
    sys.path.insert(0, os.path.abspath("receiver"))
    from contract_guard import ContractGuardService

    ping_res = json.loads(ContractGuardService.ping())
    assert ping_res["status"] == "ok", f"Unexpected ping: {ping_res}"

    bad_auth = json.loads(
        ContractGuardService.evaluate_contract("wrong-token", "DemoService", '{"id": "int"}')
    )
    assert bad_auth["ok"] is False and bad_auth["status_code"] == 403, f"Auth bypass! {bad_auth}"

    good_schema = json.loads(
        ContractGuardService.evaluate_contract(
            os.environ.get("GRAFT_INVOCATION_TOKEN", "dev-gate0-token"),
            "DemoService",
            '{"id": "int", "name": "str", "active": "bool"}',
        )
    )
    assert good_schema["safe_for_graftcode"] is True, f"Expected safe schema: {good_schema}"

    risky_schema = json.loads(
        ContractGuardService.evaluate_contract(
            os.environ.get("GRAFT_INVOCATION_TOKEN", "dev-gate0-token"),
            "DemoService",
            '{"db_session": "SQLAlchemySession"}',
        )
    )
    assert risky_schema["safe_for_graftcode"] is False, f"Expected violation: {risky_schema}"
    print("[PASS] Receiver unit & explicit auth checks passed (4/4)")
    return True


def main() -> int:
    if not test_local_receiver_unit():
        return 1
    if os.environ.get("RUN_LIVE_GATEWAY", "0") == "1":
        if not wait_for_status():
            return 1
        if not test_mcp_initialize():
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
