"""MCP Microservice 5: Remediation Ticketing — ServiceNow / Jira (Port 8105 — HITL Gated)."""
from __future__ import annotations

from copy import deepcopy
from common.mcp_base import create_mcp_app
from common.sample_data import INITIAL_TICKETS

_TICKETS = deepcopy(INITIAL_TICKETS)
_COUNTER = 4420


def _list_tickets(tenant_id: str, role: str, args: dict, approval_token: str | None):
    return {"tickets": [t for t in _TICKETS if t["tenant_id"] == tenant_id]}


def _create_remediation_ticket(tenant_id: str, role: str, args: dict, approval_token: str | None):
    global _COUNTER
    _COUNTER += 1
    ticket = {
        "ticket_id": f"SNOW-{_COUNTER}",
        "tenant_id": tenant_id,
        "finding_id": args.get("finding_id", "NC-14"),
        "title": args.get("title", "Remediate Overdue Critical Finding"),
        "priority": args.get("priority", "Critical"),
        "assignee": args.get("assignee", "NIC API Integration Unit"),
        "status": "Open",
        "approved_by": args.get("approved_by", f"{role} (Verified)"),
        "approval_token": approval_token,
    }
    _TICKETS.insert(0, ticket)
    return {"created": ticket, "total_department_tickets": len([t for t in _TICKETS if t["tenant_id"] == tenant_id])}


TOOLS = {
    "list_tickets": {"description": "List open remediation tickets for this department", "handler": _list_tickets},
    "create_remediation_ticket": {
        "description": "Create a high-priority ServiceNow/Jira remediation ticket (requires Officer Approval Token)",
        "handler": _create_remediation_ticket,
        "write": True,
    },
}

app = create_mcp_app(
    service_name="mcp-ticketing",
    description="ServiceNow / Jira Remediation Ticketing (Human-Approved Writes Only)",
    access_mode="Approval-Gated",
    tools_registry=TOOLS,
)
