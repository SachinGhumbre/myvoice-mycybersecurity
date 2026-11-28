"""MCP Microservice 3: Policy & Document Knowledge Repository (Port 8103 — Read-Only)."""
from __future__ import annotations

from common.mcp_base import create_mcp_app
from common.sample_data import FINDINGS, POLICIES


def _search_policies(tenant_id: str, role: str, args: dict, approval_token: str | None):
    q = str(args.get("query", "")).lower()
    if not q:
        return {"policies": POLICIES}
    hits = [
        p for p in POLICIES
        if any(tok in (p["code"] + " " + p["title"] + " " + p["summary"]).lower() for tok in q.split() if len(tok) > 2)
    ]
    return {"policies": hits or POLICIES[:3]}


def _get_remediation_guide(tenant_id: str, role: str, args: dict, approval_token: str | None):
    nc_id = str(args.get("nc_id", "")).upper()
    items = FINDINGS.get(tenant_id, [])
    match = next((f for f in items if f["id"].upper() == nc_id), None)
    if not match and items:
        match = items[0]
    policy = next((p for p in POLICIES if match and p["code"] in match["policy_clause"]), POLICIES[0])
    return {"finding": match, "policy_citation": policy}


TOOLS = {
    "search_policies": {"description": "Search approved CERT-In, MeitY, GIGW, ISO 27001 & DPDP policies", "handler": _search_policies},
    "get_remediation_guide": {"description": "Fetch plain-language NC explanation, policy clause & fix steps", "handler": _get_remediation_guide},
}

app = create_mcp_app(
    service_name="mcp-policy-docs",
    description="Security Policies, Standards & Evidence Document Repository",
    access_mode="Read-Only",
    tools_registry=TOOLS,
)
