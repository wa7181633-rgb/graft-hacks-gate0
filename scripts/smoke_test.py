"""Gate 0 Automated Smoke Test: Fail-Closed Auth + Full MCP Lifecycle (initialize -> tools/list -> tools/call)."""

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


def test_mcp_full_lifecycle() -> bool:
    init_payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "gate0-smoke", "version": "1.1.0"},
        },
    }
    code, text, headers = http_req("POST", "/mcp", body=init_payload)
    session_id = headers.get("Mcp-Session-Id") or headers.get("mcp-session-id")
    print(f"[INFO] POST /mcp initialize -> HTTP {code} | session={session_id} | body={text[:240]}")
    if code not in (200, 202):
        print("[FAIL] /mcp initialize failed")
        return False

    mcp_headers = {"MCP-Protocol-Version": "2025-03-26"}
    if session_id:
        mcp_headers["Mcp-Session-Id"] = session_id

    # Step 2: notifications/initialized
    n_code, _, _ = http_req(
        "POST",
        "/mcp",
        body={"jsonrpc": "2.0", "method": "notifications/initialized"},
        headers=mcp_headers,
    )
    print(f"[INFO] POST /mcp notifications/initialized -> HTTP {n_code}")

    # Step 3: tools/list
    l_code, l_text, _ = http_req(
        "POST",
        "/mcp",
        body={"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
        headers=mcp_headers,
    )
    print(f"[INFO] POST /mcp tools/list -> HTTP {l_code} | body={l_text[:300]}")
    if l_code != 200:
        print("[FAIL] /mcp tools/list failed")
        return False

    # Step 4: tools/call (explicit auth test via method argument)
    token = os.environ.get("GRAFT_INVOCATION_TOKEN", "")
    c_code, c_text, _ = http_req(
        "POST",
        "/mcp",
        body={
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "evaluate_contract",
                "arguments": {
                    "token": token,
                    "service_name": "SmokeService",
                    "schema_json": '{"id": "int", "name": "str"}',
                },
            },
        },
        headers=mcp_headers,
    )
    print(f"[INFO] POST /mcp tools/call -> HTTP {c_code} | body={c_text[:300]}")
    if c_code != 200:
        print("[FAIL] /mcp tools/call failed")
        return False

    print("[PASS] Full MCP lifecycle (initialize -> initialized -> tools/list -> tools/call) passed")
    return True


def test_fail_closed_and_fixtures() -> bool:
    sys.path.insert(0, os.path.abspath("receiver"))
    from contract_guard import ContractGuardService

    # 1. Verify fail-closed when GRAFT_INVOCATION_TOKEN is unset
    saved = os.environ.pop("GRAFT_INVOCATION_TOKEN", None)
    try:
        try:
            ContractGuardService.evaluate_contract("any", "Demo", '{"id":"int"}')
            print("[FAIL] Expected RuntimeError when GRAFT_INVOCATION_TOKEN is unset")
            return False
        except RuntimeError as err:
            print(f"[PASS] Fail-closed verified: {err}")
    finally:
        if saved is not None:
            os.environ["GRAFT_INVOCATION_TOKEN"] = saved

    # 2. Run all 7 canonical fixtures in monolith mode
    valid_token = os.environ.get("GRAFT_INVOCATION_TOKEN", "ci-unit-test-token")
    os.environ["GRAFT_INVOCATION_TOKEN"] = valid_token
    with open("fixtures/gate0_fixtures.json", "r", encoding="utf-8") as f:
        suite = json.load(f)

    passed = 0
    for fx in suite["fixtures"]:
        tok = valid_token if fx["auth_mode"] == "valid" else ("" if fx["auth_mode"] == "empty" else "wrong-token")
        raw = ContractGuardService.evaluate_contract(
            tok, fx["input"]["service_name"], fx["input"]["schema_json"]
        )
        res = json.loads(raw)
        for k, v in fx["expected"].items():
            assert res.get(k) == v, f"Fixture {fx['id']} mismatch on {k}: got {res.get(k)}, expected {v}"
        passed += 1

    print(f"[PASS] Monolith fixture suite passed ({passed}/{len(suite['fixtures'])})")
    return True


def main() -> int:
    if not test_fail_closed_and_fixtures():
        return 1
    if os.environ.get("RUN_LIVE_GATEWAY", "0") == "1":
        if not wait_for_status():
            return 1
        if not test_mcp_full_lifecycle():
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
