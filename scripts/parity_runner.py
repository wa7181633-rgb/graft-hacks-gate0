"""Monolith vs Microservice Parity Runner for Graftcode Migration Assurance Lab."""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request


def run_monolith(fixtures: list[dict], valid_token: str) -> dict[str, dict]:
    sys.path.insert(0, os.path.abspath("receiver"))
    from contract_guard import ContractGuardService

    os.environ["GRAFT_INVOCATION_TOKEN"] = valid_token
    os.environ["GRAFT_EXEC_MODE"] = "monolith"
    results = {}
    for fx in fixtures:
        tok = valid_token if fx["auth_mode"] == "valid" else ("" if fx["auth_mode"] == "empty" else "wrong-token")
        t0 = time.perf_counter()
        res = json.loads(
            ContractGuardService.evaluate_contract(tok, fx["input"]["service_name"], fx["input"]["schema_json"])
        )
        results[fx["id"]] = {"output": res, "latency_ms": round((time.perf_counter() - t0) * 1000, 3)}
    return results


def call_remote_mcp(base_url: str, fx: dict, tok: str) -> dict:
    payload = {
        "jsonrpc": "2.0",
        "id": fx["id"],
        "method": "tools/call",
        "params": {
            "name": "evaluate_contract",
            "arguments": {
                "token": tok,
                "service_name": fx["input"]["service_name"],
                "schema_json": fx["input"]["schema_json"],
            },
        },
    }
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/mcp",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    content = body.get("result", {}).get("content", [{}])[0].get("text", "{}")
    return json.loads(content)


def main() -> int:
    valid_token = os.environ.get("GRAFT_INVOCATION_TOKEN", "parity-test-token")
    with open("fixtures/gate0_fixtures.json", "r", encoding="utf-8") as f:
        suite = json.load(f)

    fixtures = suite["fixtures"]
    mono = run_monolith(fixtures, valid_token)
    gateway_url = os.environ.get("GATEWAY_URL", "").strip()

    if not gateway_url:
        print(json.dumps({"mode": "monolith-only", "total": len(fixtures), "results": mono}, indent=2))
        return 0

    matched = 0
    diffs = []
    for fx in fixtures:
        tok = valid_token if fx["auth_mode"] == "valid" else ("" if fx["auth_mode"] == "empty" else "wrong-token")
        micro_out = call_remote_mcp(gateway_url, fx, tok)
        if micro_out == mono[fx["id"]]["output"]:
            matched += 1
        else:
            diffs.append({"id": fx["id"], "monolith": mono[fx["id"]]["output"], "microservice": micro_out})

    parity_pct = round((matched / len(fixtures)) * 100.0, 2)
    report = {"total": len(fixtures), "matched": matched, "parity_pct": parity_pct, "diffs": diffs}
    print(json.dumps(report, indent=2))
    return 0 if parity_pct == 100.0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
