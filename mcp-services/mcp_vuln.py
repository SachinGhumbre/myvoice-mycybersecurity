"""MCP Microservice 2: Vulnerability / SIEM System (Port 8102 — Read-Only)."""
from __future__ import annotations

from common.mcp_base import create_mcp_app
from common.sample_data import FINDINGS, SIEM_ALERTS


def _get_overdue_criticals(tenant_id: str, role: str, args: dict, approval_token: str | None):
    items = [f for f in FINDINGS.get(tenant_id, []) if f["severity"] == "Critical" and f["overdue_30d"]]
    return {"overdue_count": len(items), "overdue_findings": items}


def _get_public_facing_risks(tenant_id: str, role: str, args: dict, approval_token: str | None):
    items = [f for f in FINDINGS.get(tenant_id, []) if f["internet_facing"]]
    return {"public_facing_count": len(items), "public_facing_findings": items}


def _get_siem_alerts(tenant_id: str, role: str, args: dict, approval_token: str | None):
    return {"alerts": SIEM_ALERTS.get(tenant_id, [])}


TOOLS = {
    "get_overdue_criticals": {"description": "List critical vulnerabilities overdue by more than 30 days", "handler": _get_overdue_criticals},
    "get_public_facing_risks": {"description": "List unresolved risks affecting internet-facing services", "handler": _get_public_facing_risks},
    "get_siem_alerts": {"description": "Fetch active SIEM alerts correlated with open findings", "handler": _get_siem_alerts},
}

app = create_mcp_app(
    service_name="mcp-vuln-siem",
    description="Vulnerability Management & SIEM Telemetry",
    access_mode="Read-Only",
    tools_registry=TOOLS,
)
