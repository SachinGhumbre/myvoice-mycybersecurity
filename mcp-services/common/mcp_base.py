"""Shared FastAPI JSON-RPC 2.0 MCP server factory with strict tenant & RBAC checks."""
from __future__ import annotations

from typing import Any, Callable
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

from .sample_data import TENANTS


class MCPCallRequest(BaseModel):
    tool: str
    arguments: dict[str, Any] = {}


def create_mcp_app(
    service_name: str,
    description: str,
    access_mode: str,
    tools_registry: dict[str, dict[str, Any]],
) -> FastAPI:
    app = FastAPI(title=f"MyVoice MCP — {service_name}", version="1.0.0")

    @app.get("/health")
    def health():
        return {
            "status": "ok",
            "service": service_name,
            "description": description,
            "access_mode": access_mode,
            "tools": list(tools_registry.keys()),
        }

    @app.get("/mcp/tools")
    def list_tools():
        return {
            "service": service_name,
            "access_mode": access_mode,
            "tools": [
                {"name": name, "description": meta["description"], "write": meta.get("write", False)}
                for name, meta in tools_registry.items()
            ],
        }

    @app.post("/mcp/call")
    def call_tool(
        req: MCPCallRequest,
        x_tenant_id: str = Header(default="MH-DEPT-A"),
        x_user_role: str = Header(default="CISO"),
        x_approval_token: str | None = Header(default=None),
    ):
        if x_tenant_id not in TENANTS:
            raise HTTPException(status_code=403, detail=f"Unauthorized or unknown tenant: {x_tenant_id}")
        # Enforce strict tenant isolation if caller tries to request another tenant's data
        requested_tenant = req.arguments.get("tenant_id")
        if requested_tenant and requested_tenant != x_tenant_id:
            raise HTTPException(
                status_code=403,
                detail=f"Tenant isolation violation: {x_tenant_id} cannot access {requested_tenant}",
            )
        if req.tool not in tools_registry:
            raise HTTPException(status_code=404, detail=f"Unknown MCP tool '{req.tool}' on {service_name}")

        tool_meta = tools_registry[req.tool]
        if tool_meta.get("write") and not x_approval_token:
            raise HTTPException(
                status_code=403,
                detail="Human-in-the-Loop Approval Token required for write MCP tools.",
            )

        fn: Callable[..., Any] = tool_meta["handler"]
        result = fn(tenant_id=x_tenant_id, role=x_user_role, args=req.arguments, approval_token=x_approval_token)
        return {
            "service": service_name,
            "tool": req.tool,
            "tenant_id": x_tenant_id,
            "role": x_user_role,
            "data": result,
        }

    return app
