"""Graft Hacks Gate 0 Python Receiver — Plain DTOs + Explicit Invocation Auth.

Rules enforced:
1. Public callable surface uses only primitives/strings/plain dicts (no framework objects -> zero HTTP 422).
2. Explicit invocation auth token (GRAFT_INVOCATION_TOKEN) validated inside every business method
   (separate from GC_PROJECT_KEY, which only identifies gateway/registry).
"""

from __future__ import annotations

import hmac
import json
import os
import time
from typing import Any


def _expected_token() -> str:
    return os.environ.get("GRAFT_INVOCATION_TOKEN", "dev-gate0-token")


def _verify_auth(token: str) -> tuple[bool, str]:
    if not isinstance(token, str) or not token.strip():
        return False, "UNAUTHORIZED: missing invocation token"
    if not hmac.compare_digest(token.strip(), _expected_token()):
        return False, "FORBIDDEN: invalid invocation token"
    return True, "OK"


class ContractGuardService:
    """Plain-DTO Python Receiver exposed over Graftcode Gateway WS + native /mcp."""

    @staticmethod
    def ping() -> str:
        """Unauthenticated liveness probe returning plain JSON string."""
        return json.dumps(
            {
                "status": "ok",
                "service": "ContractGuardService",
                "runtime": "python",
                "mode": os.environ.get("GRAFT_EXEC_MODE", "microservice"),
                "timestamp": int(time.time()),
            }
        )

    @staticmethod
    def evaluate_contract(token: str, service_name: str, schema_json: str) -> str:
        """Validate a plain-DTO schema against Graftcode HTTP-422 safety rules.

        Args:
            token: Explicit invocation auth token (never GC_PROJECT_KEY).
            service_name: Target Receiver class or module name.
            schema_json: JSON string mapping field names to type names.

        Returns:
            JSON string with ok, status_code, checked_fields, and violations list.
        """
        ok, msg = _verify_auth(token)
        if not ok:
            return json.dumps(
                {
                    "ok": False,
                    "status_code": 401 if msg.startswith("UNAUTHORIZED") else 403,
                    "error": msg,
                }
            )

        if not isinstance(service_name, str) or not service_name.strip():
            return json.dumps(
                {"ok": False, "status_code": 400, "error": "INVALID_INPUT: service_name required"}
            )

        try:
            fields: Any = json.loads(schema_json)
        except Exception as exc:
            return json.dumps(
                {"ok": False, "status_code": 400, "error": f"INVALID_JSON: {exc}"}
            )

        if not isinstance(fields, dict):
            return json.dumps(
                {"ok": False, "status_code": 400, "error": "INVALID_SCHEMA: expected JSON object"}
            )

        allowed_types = {"str", "string", "int", "integer", "float", "number", "bool", "boolean"}
        violations: list[str] = []
        for field_name, field_type in fields.items():
            t = str(field_type).strip().lower()
            if t not in allowed_types:
                violations.append(
                    f"Field '{field_name}' uses non-primitive type '{field_type}' (risk of HTTP 422)"
                )

        return json.dumps(
            {
                "ok": len(violations) == 0,
                "status_code": 200,
                "service_name": service_name.strip(),
                "checked_fields": len(fields),
                "violations": violations,
                "safe_for_graftcode": len(violations) == 0,
            }
        )

    @staticmethod
    def topology_probe(token: str, requested_mode: str) -> str:
        """Report active execution topology (monolith vs microservice) with trace metadata."""
        ok, msg = _verify_auth(token)
        if not ok:
            return json.dumps({"ok": False, "status_code": 401, "error": msg})

        active_mode = os.environ.get("GRAFT_EXEC_MODE", "microservice")
        return json.dumps(
            {
                "ok": True,
                "status_code": 200,
                "requested_mode": str(requested_mode),
                "active_mode": active_mode,
                "runtime": "python-3.12",
                "gateway_port": os.environ.get("PORT", "7860"),
            }
        )
