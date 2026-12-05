"""Comprehensive automated test suite for MyVoice MyCyberSecurity v2.1 (Government of India Ministries).
Verifies all 5 MCP microservices, strict 3-Ministry isolation (MEITY, MOHFW, MORTH),
explicit system instructions, latency & ROI metrics, EN/HI/MR responses,
Voice Knowledge Capture, Officer Approval Gate (HITL), RBAC Login, and Admin-only Management.
"""
from __future__ import annotations

import asyncio
import os
import tempfile
import httpx

os.environ["MYVOICE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "test_myvoice_goi_ci.db")
if os.path.exists(os.environ["MYVOICE_DB_PATH"]):
    os.remove(os.environ["MYVOICE_DB_PATH"])

from app.main import app  # noqa: E402
from app.db import init_db  # noqa: E402

init_db()


def _req(method: str, path: str, **kwargs) -> httpx.Response:
    async def _go():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.request(method, path, **kwargs)
    return asyncio.run(_go())


def test_health_and_all_5_mcp_connectors():
    r = _req("GET", "/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["mcp_connectors_online"] == 5
    assert body["mcp_connectors_total"] == 5
    assert body["system_instructions_active"] is True
    assert "gemini-live" in body["live_audio_model"]


def test_system_instruction_endpoint():
    r = _req("GET", "/api/system-instruction?tenant_id=MEITY&user_role=CISO&lang=en")
    assert r.status_code == 200
    body = r.json()
    assert "MEITY" in body["system_instruction"]
    assert "STRICT MINISTRY ISOLATION" in body["system_instruction"]
    assert "MID-SENTENCE INTERRUPTIONS" in body["system_instruction"]


def test_critical_findings_multi_agent_correlation_and_latency():
    r = _req(
        "POST",
        "/api/query",
        json={
            "query": "Tell me all unresolved critical cybersecurity audit findings for MeitY.",
            "tenant_id": "MEITY",
            "user_name": "Rajesh Kulkarni",
            "user_role": "CISO",
            "lang": "en",
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert data["intent"] == "critical_findings"
    assert isinstance(data["latency_ms"], int) and data["latency_ms"] >= 0
    assert len(data["agent_trace"]) >= 4
    assert len(data["citations"]) >= 1
    assert any(k["value"] == "8" for k in data["kpis"])


def test_explain_nc_in_hindi_and_marathi():
    for lang in ("en", "hi", "mr"):
        r = _req(
            "POST",
            "/api/query",
            json={
                "query": "Explain NC-14 and how to resolve it",
                "tenant_id": "MEITY",
                "user_name": "Amit Patil",
                "user_role": "IT Officer",
                "lang": lang,
            },
        )
        assert r.status_code == 200
        d = r.json()
        assert d["intent"] == "explain_nc"
        assert "NC-14" in d["spoken_answer"]
        assert len(d["remediation_steps"]) >= 2


def test_governance_auditors_and_role_matrix():
    r = _req(
        "POST",
        "/api/query",
        json={
            "query": "Who are the assigned auditors and which entities can be audited?",
            "tenant_id": "MEITY",
            "user_name": "Sunita Joshi",
            "user_role": "Department Head",
            "lang": "en",
        },
    )
    assert r.status_code == 200
    d = r.json()
    assert d["intent"] == "governance"
    assert "Vikram Rao" in d["spoken_answer"]


def test_strict_tenant_isolation_blocks_cross_ministry():
    r = _req(
        "POST",
        "/api/query",
        json={
            "query": "Show me National e-Hospital findings for MoHFW",
            "tenant_id": "MEITY",
            "user_name": "Rajesh Kulkarni",
            "user_role": "CISO",
            "lang": "en",
        },
    )
    assert r.status_code == 200
    d = r.json()
    assert d["intent"] == "tenant_denied"
    assert "cannot access" in d["spoken_answer"].lower() or "denied" in d["spoken_answer"].lower()


def test_voice_knowledge_capture_and_listing():
    r = _req(
        "POST",
        "/api/query",
        json={
            "query": "Note that NIC NDC team scheduled TLS 1.3 upgrade for UMANG portal tonight at 11 PM.",
            "tenant_id": "MEITY",
            "user_name": "Rajesh Kulkarni",
            "user_role": "CISO",
            "lang": "en",
        },
    )
    assert r.status_code == 200
    d = r.json()
    assert d["intent"] == "capture_knowledge"
    assert "KB-#" in d["spoken_answer"]

    kb = _req("GET", "/api/knowledge?tenant_id=MEITY").json()["items"]
    assert len(kb) >= 1
    assert "TLS 1.3" in kb[0]["note"]


def test_roi_metrics_endpoint():
    r = _req("GET", "/api/metrics?tenant_id=MEITY")
    assert r.status_code == 200
    m = r.json()
    assert m["cost_per_query_inr"] == 0.12
    assert m["grounding_accuracy_pct"] == 100
    assert m["queries_resolved"] >= 1
    assert len(m["languages_supported"]) >= 4


def test_hitl_approval_gate_and_rbac_enforcement():
    # 1. Propose ticket creation via voice
    r = _req(
        "POST",
        "/api/query",
        json={
            "query": "Create high-priority ServiceNow tickets for the 3 overdue findings",
            "tenant_id": "MEITY",
            "user_name": "Amit Patil",
            "user_role": "IT Officer",
            "lang": "en",
        },
    )
    assert r.status_code == 200
    d = r.json()
    assert d["intent"] == "create_ticket"
    appr = d["approval_proposal"]
    assert appr is not None
    assert appr["status"] == "pending"
    aid = appr["id"]

    # 2. IT Officer cannot approve write actions -> 403
    r_deny = _req(
        "POST",
        f"/api/approvals/{aid}/approve",
        json={"decided_by": "Amit Patil", "decided_role": "IT Officer", "tenant_id": "MEITY"},
    )
    assert r_deny.status_code == 403

    # 3. MoHFW CISO cannot approve MeitY request -> 403
    r_cross = _req(
        "POST",
        f"/api/approvals/{aid}/approve",
        json={"decided_by": "Dr. Meera Deshmukh", "decided_role": "CISO", "tenant_id": "MOHFW"},
    )
    assert r_cross.status_code == 403

    # 4. MeitY CISO approves -> creates real tickets in mcp-ticketing & SQLite
    r_ok = _req(
        "POST",
        f"/api/approvals/{aid}/approve",
        json={"decided_by": "Rajesh Kulkarni", "decided_role": "CISO", "tenant_id": "MEITY"},
    )
    assert r_ok.status_code == 200
    res = r_ok.json()
    assert res["approval"]["status"] == "approved"
    assert len(res["created_tickets"]) == 3

    # 5. Audit logs recorded every query & approval
    logs = _req("GET", "/api/audit-logs?tenant_id=MEITY").json()["logs"]
    assert len(logs) >= 5


def test_rbac_login_admin_only_management_and_3_ministry_isolation():
    # 1. Admin login succeeds
    r_adm = _req("POST", "/api/auth/login", json={"username": "admin", "password": "admin@123"})
    assert r_adm.status_code == 200
    adm_tok = r_adm.json()["token"]
    assert r_adm.json()["user"]["is_admin"] is True

    # 2. Admin can list and create RBAC users
    r_users = _req("GET", "/api/admin/users", headers={"Authorization": f"Bearer {adm_tok}"})
    assert r_users.status_code == 200
    assert len(r_users.json()["users"]) >= 7

    r_new = _req(
        "POST",
        "/api/admin/users",
        headers={"Authorization": f"Bearer {adm_tok}"},
        json={
            "username": "test_officer_morth",
            "password": "pass@123",
            "name": "Test MoRTH Officer",
            "email": "test@morth.gov.in",
            "role": "IT Officer",
            "tenant_id": "MORTH",
        },
    )
    assert r_new.status_code == 200
    new_uid = r_new.json()["user"]["id"]

    # 3. MoHFW CISO login succeeds, CANNOT access Admin endpoints -> 403
    r_b = _req("POST", "/api/auth/login", json={"username": "ciso_mohfw", "password": "health@123"})
    assert r_b.status_code == 200
    b_tok = r_b.json()["token"]
    r_b_adm = _req("GET", "/api/admin/users", headers={"Authorization": f"Bearer {b_tok}"})
    assert r_b_adm.status_code == 403

    # 4. MoHFW dashboard shows ONLY MoHFW audits
    r_b_dash = _req("GET", "/api/dashboard", headers={"Authorization": f"Bearer {b_tok}"})
    assert r_b_dash.status_code == 200
    b_audit_ids = [a["audit_id"] for a in r_b_dash.json()["audits"]]
    assert "AUD-2026-MOHFW-01" in b_audit_ids
    assert "AUD-2026-MEITY-01" not in b_audit_ids

    # 5. MoHFW asking about MeitY's NC-14 is politely denied
    r_b_deny = _req(
        "POST",
        "/api/query",
        headers={"Authorization": f"Bearer {b_tok}"},
        json={"query": "Explain NC-14 on DigiLocker for MeitY", "lang": "en"},
    )
    assert r_b_deny.status_code == 200
    assert r_b_deny.json()["intent"] == "tenant_denied"

    # 6. MoRTH CISO login -> denied when asking about MoHFW NC-H04
    r_c = _req("POST", "/api/auth/login", json={"username": "ciso_morth", "password": "trans@123"})
    assert r_c.status_code == 200
    c_tok = r_c.json()["token"]
    r_c_deny = _req(
        "POST",
        "/api/query",
        headers={"Authorization": f"Bearer {c_tok}"},
        json={"query": "Tell me about NC-H04 on National e-Hospital", "lang": "en"},
    )
    assert r_c_deny.status_code == 200
    assert r_c_deny.json()["intent"] == "tenant_denied"

    # 7. Admin has global access to ALL 3 Ministries (MeitY, MoHFW, MoRTH)
    r_adm_dash = _req("GET", "/api/dashboard", headers={"Authorization": f"Bearer {adm_tok}"})
    assert r_adm_dash.status_code == 200
    adm_audit_ids = [a["audit_id"] for a in r_adm_dash.json()["audits"]]
    assert "AUD-2026-MEITY-01" in adm_audit_ids
    assert "AUD-2026-MOHFW-01" in adm_audit_ids
    assert "AUD-2026-MORTH-01" in adm_audit_ids

    r_adm_q_h = _req(
        "POST",
        "/api/query",
        headers={"Authorization": f"Bearer {adm_tok}"},
        json={"query": "Explain NC-H04 for National e-Hospital in MoHFW", "lang": "en"},
    )
    assert r_adm_q_h.status_code == 200
    assert r_adm_q_h.json()["intent"] != "tenant_denied"
    assert "NC-H04" in r_adm_q_h.json()["spoken_answer"]

    # 8. Cleanup created test user
    r_del = _req("DELETE", f"/api/admin/users/{new_uid}", headers={"Authorization": f"Bearer {adm_tok}"})
    assert r_del.status_code == 200
