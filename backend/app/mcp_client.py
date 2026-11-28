"""Secure Integration & MCP Client Layer.
Calls the 5 independent MCP microservices over HTTP when MCP_*_URL env vars are configured
(Docker Compose / Cloud Run mesh), and dispatches directly to the same MCP tool registries
with identical tenant/RBAC/approval enforcement when running single-process locally.
"""
from __future__ import annotations

import os
import sys
import time
from typing import Any
import httpx
from fastapi import HTTPException

_MCP_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "mcp-services"))
if _MCP_DIR not in sys.path:
    sys.path.insert(0, _MCP_DIR)

from common.sample_data import TENANTS
import mcp_audit
import mcp_vuln
import mcp_policy
import mcp_gov_rbac
import mcp_ticketing

MCP_SERVICES = {
    "mcp-audit-grc": {
        "label": "Audit / GRC",
        "access_mode": "Read-Only",
        "env_url": "MCP_AUDIT_URL",
        "tools": mcp_audit.TOOLS,
    },
    "mcp-vuln-siem": {
        "label": "Vuln / SIEM",
        "access_mode": "Read-Only",
        "env_url": "MCP_VULN_URL",
        "tools": mcp_vuln.TOOLS,
    },
    "mcp-policy-docs": {
        "label": "Policy & Docs",
        "access_mode": "Read-Only",
        "env_url": "MCP_POLICY_URL",
        "tools": mcp_policy.TOOLS,
    },
    "mcp-gov-rbac": {
        "label": "Governance & Roles",
        "access_mode": "Read-Only",
        "env_url": "MCP_GOV_URL",
        "tools": mcp_gov_rbac.TOOLS,
    },
    "mcp-ticketing": {
        "label": "ServiceNow / Jira",
        "access_mode": "Approval-Gated",
        "env_url": "MCP_TICKETING_URL",
        "tools": mcp_ticketing.TOOLS,
    },
}


async def call_mcp_tool(
    service: str,
    tool: str,
    tenant_id: str,
    user_role: str,
    arguments: dict[str, Any] | None = None,
    approval_token: str | None = None,
) -> dict[str, Any]:
    meta = MCP_SERVICES[service]
    base_url = os.getenv(meta["env_url"], "").strip().rstrip("/")
    args = arguments or {}
    t0 = time.perf_counter()

    if base_url:
        headers = {"X-Tenant-Id": tenant_id, "X-User-Role": user_role}
        if approval_token:
            headers["X-Approval-Token"] = approval_token
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(f"{base_url}/mcp/call", json={"tool": tool, "arguments": args}, headers=headers)
            resp.raise_for_status()
            data = resp.json()["data"]
            mode = "http-microservice"
    else:
        if tenant_id not in TENANTS:
            raise HTTPException(status_code=403, detail=f"Unauthorized tenant: {tenant_id}")
        req_tenant = args.get("tenant_id")
        if req_tenant and req_tenant != tenant_id:
            raise HTTPException(status_code=403, detail=f"Tenant isolation violation: {tenant_id} -> {req_tenant}")
        tool_meta = meta["tools"].get(tool)
        if not tool_meta:
            raise HTTPException(status_code=404, detail=f"Unknown MCP tool '{tool}' on {service}")
        if tool_meta.get("write") and not approval_token:
            raise HTTPException(status_code=403, detail="Officer Approval Token required for write MCP tools.")
        data = tool_meta["handler"](tenant_id=tenant_id, role=user_role, args=args, approval_token=approval_token)
        mode = "in-process-mcp"

    latency_ms = round((time.perf_counter() - t0) * 1000, 1)
    return {
        "service": service,
        "tool": tool,
        "mode": mode,
        "latency_ms": latency_ms,
        "data": data,
    }


async def get_connector_statuses() -> list[dict[str, Any]]:
    statuses = []
    for svc_id, meta in MCP_SERVICES.items():
        base_url = os.getenv(meta["env_url"], "").strip().rstrip("/")
        healthy = True
        mode = "http-microservice" if base_url else "in-process-mcp"
        tools = list(meta["tools"].keys())
        if base_url:
            try:
                async with httpx.AsyncClient(timeout=3.0) as client:
                    r = await client.get(f"{base_url}/health")
                    healthy = r.status_code == 200
                    if healthy:
                        tools = r.json().get("tools", tools)
            except Exception:
                healthy = False
        statuses.append({
            "id": svc_id,
            "label": meta["label"],
            "access_mode": meta["access_mode"],
            "healthy": healthy,
            "mode": mode,
            "tools": tools,
        })
    return statuses
