"""MCP Microservice 1: Audit / GRC System (Port 8101 — Read-Only)."""
from __future__ import annotations

from common.mcp_base import create_mcp_app
from common.sample_data import AUDITS, COMPLIANCE_MATRIX, FINDINGS


def _list_audits(tenant_id: str, role: str, args: dict, approval_token: str | None):
    return {"audits": AUDITS.get(tenant_id, [])}


def _get_open_findings(tenant_id: str, role: str, args: dict, approval_token: str | None):
    items = FINDINGS.get(tenant_id, [])
    sev = args.get("severity")
    if sev:
        items = [f for f in items if f["severity"].lower() == str(sev).lower()]
    return {
        "total_open": len(items),
        "overdue_30d": sum(1 for f in items if f["overdue_30d"]),
        "api_security": sum(1 for f in items if "api" in f["category"].lower()),
        "internet_facing": sum(1 for f in items if f["internet_facing"]),
        "findings": items,
    }


def _get_nc_details(tenant_id: str, role: str, args: dict, approval_token: str | None):
    nc_id = str(args.get("nc_id", "")).upper()
    items = FINDINGS.get(tenant_id, [])
    match = next((f for f in items if f["id"].upper() == nc_id), None)
    if not match and items:
        match = items[0]
    return {"finding": match}


def _get_compliance_matrix(tenant_id: str, role: str, args: dict, approval_token: str | None):
    return {"matrix": COMPLIANCE_MATRIX.get(tenant_id, [])}


TOOLS = {
    "list_audits": {"description": "List security audits for the officer's department", "handler": _list_audits},
    "get_open_findings": {"description": "Fetch unresolved audit findings & non-compliances", "handler": _get_open_findings},
    "get_nc_details": {"description": "Get detailed explanation and fix steps for a specific NC ID", "handler": _get_nc_details},
    "get_compliance_matrix": {"description": "Get departmental compliance percentages across standards", "handler": _get_compliance_matrix},
}

app = create_mcp_app(
    service_name="mcp-audit-grc",
    description="Audit & GRC System (Audits, Findings, Non-Compliances, Compliance Matrix)",
    access_mode="Read-Only",
    tools_registry=TOOLS,
)
