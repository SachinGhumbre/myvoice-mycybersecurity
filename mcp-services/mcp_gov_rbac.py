"""MCP Microservice 4: Governance, Auditors & Role Matrix (Port 8104 — Read-Only)."""
from __future__ import annotations

from common.mcp_base import create_mcp_app
from common.sample_data import GOVERNANCE


def _list_auditable_entities(tenant_id: str, role: str, args: dict, approval_token: str | None):
    return {"entities": GOVERNANCE.get(tenant_id, {}).get("auditable_entities", [])}


def _list_assigned_auditors(tenant_id: str, role: str, args: dict, approval_token: str | None):
    return {"auditors": GOVERNANCE.get(tenant_id, {}).get("auditors", [])}


def _get_role_matrix(tenant_id: str, role: str, args: dict, approval_token: str | None):
    return {"role_matrix": GOVERNANCE.get(tenant_id, {}).get("role_matrix", [])}


TOOLS = {
    "list_auditable_entities": {"description": "List IT portals, APIs, DBs & apps eligible for audit in this department", "handler": _list_auditable_entities},
    "list_assigned_auditors": {"description": "List assigned CERT-In / CISA auditors for this department", "handler": _list_assigned_auditors},
    "get_role_matrix": {"description": "Retrieve the department's cybersecurity Role & Ownership Matrix", "handler": _get_role_matrix},
}

app = create_mcp_app(
    service_name="mcp-gov-rbac",
    description="Auditable Entities, Assigned Auditors & Role Matrix Directory",
    access_mode="Read-Only",
    tools_registry=TOOLS,
)
