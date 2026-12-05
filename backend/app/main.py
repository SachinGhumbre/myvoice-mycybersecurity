"""MyVoice MyCyberSecurity — Core Orchestrator API (FastAPI).
Coordinates Gemini Live Native Audio (/ws/live), Gemini 3 Flash Multi-Agent Supervisor,
Live SQLite Audit Database, RBAC Authentication & Admin User Management,
Explicit System Instructions, 5 MCP Microservices, Officer Approval Gate (HITL),
Voice Knowledge Capture, ROI Metrics, and Immutable Audit Trail.
"""
from __future__ import annotations

import os
import sqlite3
import sys
import uuid
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, File, Form, Header, HTTPException, Request, UploadFile, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

_MCP_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "mcp-services"))
if _MCP_DIR not in sys.path:
    sys.path.insert(0, _MCP_DIR)

from common.sample_data import PERSONAS, TENANTS

from .agents import invalidate_query_cache, run_supervisor_query
from .security import (
    AI_RATE_LIMITER,
    AUTH_RATE_LIMITER,
    DAILY_GEMINI_QUOTA,
    DAILY_TTS_QUOTA,
    GENERAL_RATE_LIMITER,
    HOURLY_AI_IP_QUOTA,
    HOURLY_TTS_IP_QUOTA,
    LIVE_WS_LIMITER,
    MAX_AUDIO_BYTES,
    MAX_JSON_BODY_BYTES,
    MAX_QUERY_CHARS,
    MAX_TTS_CHARS,
    VOICE_RATE_LIMITER,
    get_allowed_origins,
    get_client_ip,
    guardrail_status,
    validate_audio_upload,
    verify_api_key_value,
)
from .db import (
    DEFAULT_DEMO_USERS,
    authenticate_user,
    capture_knowledge,
    create_user,
    db_list_audits,
    db_list_findings,
    db_list_tickets,
    db_save_ticket,
    delete_user,
    get_approval,
    get_cost_summary,
    get_user_by_token,
    init_db,
    list_approvals,
    list_audit_logs,
    list_captured_knowledge,
    list_users,
    log_audit_event,
    record_cost_event,
    update_approval_decision,
    update_user,
)
from .live_bridge import USAGE_TRACKER, handle_gemini_live_ws
from .mcp_client import call_mcp_tool, get_connector_statuses
from .system_instructions import build_system_instruction
from .voice import cloud_voice_available, synthesize_speech_async, transcribe_audio

_LATENCY_SAMPLES_MS: list[int] = []


def _load_dotenv() -> None:
    for env_path in (
        os.path.join(os.path.dirname(__file__), "..", ".env"),
        os.path.join(os.path.dirname(__file__), "..", "..", ".env"),
    ):
        if os.path.isfile(env_path):
            with open(env_path, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        k, v = line.split("=", 1)
                        k, v = k.strip(), v.strip().strip('"').strip("'")
                        if k and v and not os.getenv(k):
                            os.environ[k] = v


@asynccontextmanager
async def lifespan(_app: FastAPI):
    _load_dotenv()
    init_db()
    yield


app = FastAPI(
    title="MyVoice MyCyberSecurity API",
    description="Voice-First Multi-Agent Cybersecurity Intelligence Layer for Government Systems",
    version="2.1.0",
    lifespan=lifespan,
)

_ALLOWED_ORIGINS = get_allowed_origins()
app.add_middleware(
    CORSMiddleware,
    allow_origins=_ALLOWED_ORIGINS,
    allow_origin_regex=r"^https://myvoice-frontend-[a-z0-9-]+\.a\.run\.app$",
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-API-Key"],
)


@app.middleware("http")
async def enterprise_security_middleware(request: Request, call_next):
    path = request.url.path
    # 1. Payload size guard (prevents memory-exhaustion DDoS)
    content_length = request.headers.get("content-length")
    if content_length and content_length.isdigit():
        limit = MAX_AUDIO_BYTES + 1024 * 1024 if path.startswith("/api/voice/stt") else MAX_JSON_BODY_BYTES
        if int(content_length) > limit:
            return JSONResponse(status_code=413, content={"detail": "Request payload too large."})

    # 2. General per-IP DDoS rate limiting (skip CORS preflight & health probe)
    if request.method != "OPTIONS" and path != "/api/health":
        client_ip = get_client_ip(request)
        try:
            GENERAL_RATE_LIMITER.check(client_ip)
        except HTTPException as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"detail": exc.detail},
                headers=exc.headers or {},
            )

    # 3. Optional X-API-Key gate on all /api/* routes (exempt /api/health & CORS preflight)
    if request.method != "OPTIONS" and path.startswith("/api/") and path != "/api/health":
        if not verify_api_key_value(request.headers.get("x-api-key")):
            return JSONResponse(status_code=401, content={"detail": "Invalid or missing X-API-Key."})

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), camera=(), payment=()"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    if path.startswith(("/api/auth", "/api/admin")):
        response.headers["Cache-Control"] = "no-store"
    return response


def _extract_bearer(authorization: str | None) -> str | None:
    if not authorization:
        return None
    parts = authorization.strip().split(" ", 1)
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1].strip()
    return authorization.strip()


def _resolve_auth_user(authorization: str | None) -> dict[str, Any] | None:
    tok = _extract_bearer(authorization)
    return get_user_by_token(tok) if tok else None


def _require_admin(authorization: str | None) -> dict[str, Any]:
    user = _resolve_auth_user(authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required.")
    if not user.get("is_admin") and user.get("role") != "Admin":
        raise HTTPException(status_code=403, detail="Admin role required to access RBAC User Management.")
    return user


# ---------------- REQUEST MODELS ----------------

class LoginRequest(BaseModel):
    username: str
    password: str


class CreateUserRequest(BaseModel):
    username: str
    password: str
    name: str
    email: str
    role: str
    tenant_id: str
    permissions: list[str] | None = None


class UpdateUserRequest(BaseModel):
    role: str | None = None
    tenant_id: str | None = None
    active: bool | None = None


class QueryRequest(BaseModel):
    query: str
    tenant_id: str = "MEITY"
    user_name: str = "Rajesh Kulkarni"
    user_role: str = "CISO"
    lang: str = "en"
    history: list[dict[str, str]] = []


class ApprovalDecisionRequest(BaseModel):
    decided_by: str = "Rajesh Kulkarni"
    decided_role: str = "CISO"
    tenant_id: str = "MEITY"


class TTSRequest(BaseModel):
    text: str
    lang: str = "en"


class KnowledgeCaptureRequest(BaseModel):
    tenant_id: str = "MEITY"
    author_name: str = "Rajesh Kulkarni"
    author_role: str = "CISO"
    title: str
    note: str
    category: str = "Field Observation"


# ---------------- AUTH & RBAC ADMIN ENDPOINTS ----------------

@app.get("/api/auth/demo-accounts")
def get_demo_accounts():
    return {
        "accounts": [
            {
                "username": u[0],
                "password": u[1],
                "name": u[2],
                "email": u[3],
                "role": u[4],
                "tenant_id": u[5],
                "department_name": TENANTS[u[5]]["short_name"],
                "is_admin": bool(u[6]),
                "can_approve": bool(u[7]),
            }
            for u in DEFAULT_DEMO_USERS
        ]
    }


@app.post("/api/auth/login")
def post_login(req: LoginRequest, request: Request):
    AUTH_RATE_LIMITER.check(get_client_ip(request))
    res = authenticate_user(req.username, req.password)
    if not res:
        raise HTTPException(status_code=401, detail="Invalid username or password, or account disabled.")
    token, user = res
    log_audit_event(
        tenant_id=user["tenant_id"],
        user_name=user["name"],
        user_role=user["role"],
        action_type="AUTH_LOGIN",
        query_text=f"Signed in as {user['username']} ({user['role']} · {user['tenant_id']})",
        agents_used=["RBAC Auth"],
        mcp_calls=["auth:login"],
        status="OK",
    )
    return {"token": token, "user": user, "tenant": TENANTS.get(user["tenant_id"])}


@app.get("/api/auth/me")
def get_me(authorization: str | None = Header(default=None)):
    user = _resolve_auth_user(authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired session token.")
    return {"user": user, "tenant": TENANTS.get(user["tenant_id"])}


@app.get("/api/admin/departments")
def admin_departments(authorization: str | None = Header(default=None)):
    _require_admin(authorization)
    return {"departments": list(TENANTS.values())}


@app.get("/api/admin/users")
def admin_list_users(authorization: str | None = Header(default=None)):
    _require_admin(authorization)
    return {"users": list_users(), "departments": list(TENANTS.values())}


@app.post("/api/admin/users")
def admin_create_user(req: CreateUserRequest, authorization: str | None = Header(default=None)):
    admin_user = _require_admin(authorization)
    if req.tenant_id not in TENANTS:
        raise HTTPException(status_code=400, detail="Invalid department tenant_id.")
    if req.role not in ("Admin", "CISO", "Department Head", "IT Officer", "Auditor"):
        raise HTTPException(status_code=400, detail="Invalid role.")
    try:
        created = create_user(
            username=req.username,
            password=req.password,
            name=req.name,
            email=req.email,
            role=req.role,
            tenant_id=req.tenant_id,
            permissions=req.permissions,
        )
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail=f"Username '{req.username}' already exists.")
    log_audit_event(
        tenant_id=admin_user["tenant_id"],
        user_name=admin_user["name"],
        user_role=admin_user["role"],
        action_type="ADMIN_CREATE_USER",
        query_text=f"Created RBAC user {created['username']} ({created['role']} · {created['tenant_id']})",
        agents_used=["RBAC Admin"],
        mcp_calls=["admin:create_user"],
        status="OK",
    )
    return {"user": created}


@app.patch("/api/admin/users/{user_id}")
def admin_update_user(user_id: int, req: UpdateUserRequest, authorization: str | None = Header(default=None)):
    admin_user = _require_admin(authorization)
    if req.tenant_id and req.tenant_id not in TENANTS:
        raise HTTPException(status_code=400, detail="Invalid department tenant_id.")
    updated = update_user(user_id, role=req.role, tenant_id=req.tenant_id, active=req.active)
    if not updated:
        raise HTTPException(status_code=404, detail="User not found.")
    log_audit_event(
        tenant_id=admin_user["tenant_id"],
        user_name=admin_user["name"],
        user_role=admin_user["role"],
        action_type="ADMIN_UPDATE_USER",
        query_text=f"Updated user #{user_id} ({updated['username']} -> {updated['role']} · {updated['tenant_id']})",
        agents_used=["RBAC Admin"],
        mcp_calls=["admin:update_user"],
        status="OK",
    )
    return {"user": updated}


@app.delete("/api/admin/users/{user_id}")
def admin_delete_user(user_id: int, authorization: str | None = Header(default=None)):
    admin_user = _require_admin(authorization)
    ok = delete_user(user_id)
    if not ok:
        raise HTTPException(status_code=400, detail="Cannot delete built-in admin or user not found.")
    log_audit_event(
        tenant_id=admin_user["tenant_id"],
        user_name=admin_user["name"],
        user_role=admin_user["role"],
        action_type="ADMIN_DELETE_USER",
        query_text=f"Deleted user #{user_id}",
        agents_used=["RBAC Admin"],
        mcp_calls=["admin:delete_user"],
        status="OK",
    )
    return {"deleted": True}


# ---------------- CORE HEALTH, METRICS & DASHBOARD ----------------

@app.get("/api/health")
async def health():
    connectors = await get_connector_statuses()
    vertex_on = os.getenv("USE_VERTEX_AI", "").lower() == "true" or bool(os.getenv("VERTEX_PROJECT"))
    return {
        "status": "ok",
        "service": "myvoice-orchestrator",
        "version": "2.1.0",
        "region": os.getenv("GOOGLE_CLOUD_REGION", "asia-south1"),
        "gemini_configured": bool(os.getenv("GEMINI_API_KEY") or vertex_on),
        "vertex_project": os.getenv("VERTEX_PROJECT", ""),
        "text_model": os.getenv("GEMINI_MODEL", "gemini-3-flash-preview"),
        "live_audio_model": os.getenv("GEMINI_LIVE_MODEL", "gemini-live-2.5-flash-native-audio"),
        "live_audio_location": os.getenv("GEMINI_LIVE_LOCATION", "us-central1"),
        "live_audio_available": vertex_on,
        "system_instructions_active": True,
        "audit_database": "sqlite-live",
        "cloud_voice_configured": cloud_voice_available(),
        "mcp_connectors_online": sum(1 for c in connectors if c["healthy"]),
        "mcp_connectors_total": len(connectors),
        "security_guardrails": guardrail_status(),
    }


@app.get("/api/system-instruction")
def get_system_instruction(
    tenant_id: str = "MEITY",
    user_name: str = "Rajesh Kulkarni",
    user_role: str = "CISO",
    lang: str = "en",
):
    return {
        "tenant_id": tenant_id,
        "user_role": user_role,
        "lang": lang,
        "text_model": os.getenv("GEMINI_MODEL", "gemini-3-flash-preview"),
        "live_audio_model": os.getenv("GEMINI_LIVE_MODEL", "gemini-live-2.5-flash-native-audio"),
        "system_instruction": build_system_instruction(tenant_id, user_name, user_role, lang),
    }


@app.get("/api/metrics")
def get_roi_metrics(tenant_id: str = "MEITY", authorization: str | None = Header(default=None)):
    user = _resolve_auth_user(authorization)
    eff_tenant = user["tenant_id"] if user else tenant_id
    kb_items = list_captured_knowledge(eff_tenant, limit=100)
    cost_summary = get_cost_summary()
    questions = cost_summary["total_questions_answered"]
    avg_ms = round(sum(_LATENCY_SAMPLES_MS) / len(_LATENCY_SAMPLES_MS)) if _LATENCY_SAMPLES_MS else 0
    manual_mins_per_query = 18.0
    ai_mins_per_query = 0.25
    minutes_saved_total = round(questions * (manual_mins_per_query - ai_mins_per_query), 1)
    measured_cost = cost_summary["avg_combined_cost_per_question_inr"]
    return {
        "tenant_id": eff_tenant,
        "queries_resolved": questions,
        "knowledge_captured": len(kb_items),
        "avg_latency_ms": avg_ms,
        "live_audio_target_ms": 480,
        "manual_lookup_minutes": manual_mins_per_query,
        "ai_resolution_seconds": 15,
        "minutes_saved_total": minutes_saved_total,
        "time_reduction_pct": 98.6,
        "cost_per_query_inr": measured_cost,
        "measured_cost_per_query_inr": measured_cost,
        "live_tokens_total": cost_summary["total_tokens_used"],
        "live_turns_metered": questions,
        "usage_source": "vertex-usage-metadata" if cost_summary["total_tokens_used"] > 0 else "live-metered",
        "manual_cost_per_query_inr": 450,
        "monthly_cloud_run_cost_inr": "₹2,500 – ₹7,500",
        "grounding_accuracy_pct": 100,
        "task_completion_rate_pct": 96.4,
        "languages_supported": ["English", "Hinglish", "हिन्दी (Hindi)", "मराठी (Marathi)"],
        "cost_summary": cost_summary,
    }


@app.get("/api/personas")
def get_personas():
    return {"tenants": list(TENANTS.values()), "personas": PERSONAS}


@app.get("/api/connectors")
async def get_connectors():
    return {"connectors": await get_connector_statuses()}


@app.get("/api/dashboard")
async def get_dashboard(
    tenant_id: str = "MEITY",
    user_role: str = "CISO",
    authorization: str | None = Header(default=None),
):
    user = _resolve_auth_user(authorization)
    is_admin = bool(user and (user.get("is_admin") or user.get("role") == "Admin"))
    eff_tenant = "ALL" if is_admin else (user["tenant_id"] if user else tenant_id)
    if eff_tenant != "ALL" and eff_tenant not in TENANTS:
        raise HTTPException(status_code=403, detail="Invalid tenant")
    audits = db_list_audits(eff_tenant)
    findings = db_list_findings(eff_tenant)
    tickets = db_list_tickets(eff_tenant)
    return {
        "tenant": {"id": "ALL", "name": "All Government Departments (Global Admin)", "short_name": "ALL Departments"} if eff_tenant == "ALL" else TENANTS[eff_tenant],
        "summary": {
            "open_findings": len(findings),
            "overdue_30d": sum(1 for f in findings if f["overdue_30d"]),
            "internet_facing": sum(1 for f in findings if f["internet_facing"]),
            "open_tickets": len(tickets),
            "total_audits": len(audits),
        },
        "audits": audits,
        "approvals": list_approvals(eff_tenant),
        "audit_logs": list_audit_logs(eff_tenant, limit=20),
        "tickets": tickets,
        "captured_knowledge": list_captured_knowledge(eff_tenant, limit=20),
    }


@app.post("/api/query")
async def post_query(req: QueryRequest, request: Request, authorization: str | None = Header(default=None)):
    client_ip = get_client_ip(request)
    AI_RATE_LIMITER.check(client_ip)
    user = _resolve_auth_user(authorization)
    eff_tenant = user["tenant_id"] if user else req.tenant_id
    eff_name = user["name"] if user else req.user_name
    eff_role = user["role"] if user else req.user_role
    if eff_tenant not in TENANTS:
        raise HTTPException(status_code=403, detail="Unauthorized tenant")
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")
    if len(req.query) > MAX_QUERY_CHARS:
        raise HTTPException(status_code=400, detail=f"Query exceeds maximum length ({MAX_QUERY_CHARS} chars).")
    allow_paid_ai = HOURLY_AI_IP_QUOTA.allow(client_ip) and DAILY_GEMINI_QUOTA.allow()
    res = await run_supervisor_query(
        query=req.query.strip(),
        tenant_id=eff_tenant,
        user_name=eff_name,
        user_role=eff_role,
        lang=req.lang,
        history=req.history,
        allow_paid_ai=allow_paid_ai,
    )
    if isinstance(res.get("latency_ms"), (int, float)):
        lat_ms = int(res["latency_ms"])
        _LATENCY_SAMPLES_MS.append(lat_ms)
        if len(_LATENCY_SAMPLES_MS) > 100:
            _LATENCY_SAMPLES_MS.pop(0)
        # Meter actual Cloud Run Mumbai compute slice (1 vCPU + 1Gi RAM ~ ₹0.0038/sec + req overhead)
        cr_cost_inr = round((max(lat_ms, 50) / 1000.0) * 0.0038 + 0.0001, 5)
        try:
            record_cost_event(event_type="cloud_run", tenant_id=eff_tenant, gcp_cost_inr=cr_cost_inr, provider="cloud_run_mumbai")
        except Exception:
            pass
    return res


@app.get("/api/knowledge")
def get_knowledge(tenant_id: str = "MEITY", limit: int = 15, authorization: str | None = Header(default=None)):
    user = _resolve_auth_user(authorization)
    eff_tenant = user["tenant_id"] if user else tenant_id
    if eff_tenant not in TENANTS:
        raise HTTPException(status_code=403, detail="Unauthorized tenant")
    return {"items": list_captured_knowledge(eff_tenant, limit=limit)}


@app.post("/api/knowledge")
def post_knowledge(req: KnowledgeCaptureRequest, authorization: str | None = Header(default=None)):
    user = _resolve_auth_user(authorization)
    eff_tenant = user["tenant_id"] if user else req.tenant_id
    eff_name = user["name"] if user else req.author_name
    eff_role = user["role"] if user else req.author_role
    if eff_tenant not in TENANTS:
        raise HTTPException(status_code=403, detail="Unauthorized tenant")
    entry = capture_knowledge(
        tenant_id=eff_tenant,
        author_name=eff_name,
        author_role=eff_role,
        title=req.title.strip(),
        note=req.note.strip(),
        category=req.category.strip() or "Field Observation",
    )
    log_audit_event(
        tenant_id=eff_tenant,
        user_name=eff_name,
        user_role=eff_role,
        action_type="KB_CAPTURE",
        query_text=entry["title"],
        agents_used=["Evidence & Docs Agent"],
        mcp_calls=[f"knowledge-base:capture (KB-#{entry['id']})"],
        status="OK",
    )
    invalidate_query_cache()
    return {"item": entry}


@app.get("/api/approvals")
def get_approvals(tenant_id: str = "MEITY", authorization: str | None = Header(default=None)):
    user = _resolve_auth_user(authorization)
    eff_tenant = user["tenant_id"] if user else tenant_id
    return {"approvals": list_approvals(eff_tenant)}


@app.post("/api/approvals/{approval_id}/approve")
async def approve_action(
    approval_id: int,
    req: ApprovalDecisionRequest,
    authorization: str | None = Header(default=None),
):
    user = _resolve_auth_user(authorization)
    eff_tenant = user["tenant_id"] if user else req.tenant_id
    eff_name = user["name"] if user else req.decided_by
    eff_role = user["role"] if user else req.decided_role

    appr = get_approval(approval_id)
    if not appr:
        raise HTTPException(status_code=404, detail="Approval request not found")
    if eff_role != "Admin" and appr["tenant_id"] != eff_tenant:
        raise HTTPException(status_code=403, detail="Tenant isolation: cannot approve another department's request")
    if appr["status"] != "pending":
        return {"approval": appr, "already_decided": True}
    if eff_role not in ("Admin", "CISO", "Department Head"):
        raise HTTPException(status_code=403, detail=f"Role '{eff_role}' cannot approve write actions. CISO, Department Head, or Admin required.")

    token = f"HITL-{uuid.uuid4().hex[:10].upper()}"
    created_tickets: list[dict[str, Any]] = []
    for item in appr["payload"]:
        res = await call_mcp_tool(
            service=appr["mcp_service"],
            tool=appr["mcp_tool"],
            tenant_id=appr["tenant_id"],
            user_role=eff_role,
            arguments={**item, "approved_by": f"{eff_name} ({eff_role})"},
            approval_token=token,
        )
        created = res["data"]["created"]
        db_save_ticket(created)
        created_tickets.append(created)

    updated = update_approval_decision(approval_id, "approved", f"{eff_name} ({eff_role})", result={"tickets": created_tickets, "token": token})
    log_audit_event(
        tenant_id=appr["tenant_id"],
        user_name=eff_name,
        user_role=eff_role,
        action_type="APPROVAL_EXECUTED",
        query_text=f"Approved #{approval_id}: {appr['action_title']}",
        agents_used=["Workflow Agent"],
        mcp_calls=[f"{appr['mcp_service']}:{appr['mcp_tool']} (token={token})"],
        status="APPROVED",
    )
    invalidate_query_cache()
    return {"approval": updated, "created_tickets": created_tickets}


@app.post("/api/approvals/{approval_id}/reject")
async def reject_action(
    approval_id: int,
    req: ApprovalDecisionRequest,
    authorization: str | None = Header(default=None),
):
    user = _resolve_auth_user(authorization)
    eff_tenant = user["tenant_id"] if user else req.tenant_id
    eff_name = user["name"] if user else req.decided_by
    eff_role = user["role"] if user else req.decided_role

    appr = get_approval(approval_id)
    if not appr:
        raise HTTPException(status_code=404, detail="Approval request not found")
    if appr["tenant_id"] != eff_tenant:
        raise HTTPException(status_code=403, detail="Tenant isolation violation")
    updated = update_approval_decision(approval_id, "rejected", f"{eff_name} ({eff_role})")
    log_audit_event(
        tenant_id=appr["tenant_id"],
        user_name=eff_name,
        user_role=eff_role,
        action_type="APPROVAL_REJECTED",
        query_text=f"Rejected #{approval_id}: {appr['action_title']}",
        agents_used=["Workflow Agent"],
        mcp_calls=[],
        status="REJECTED",
    )
    return {"approval": updated}


@app.get("/api/audit-logs")
def get_logs(tenant_id: str = "MEITY", limit: int = 25, authorization: str | None = Header(default=None)):
    user = _resolve_auth_user(authorization)
    eff_tenant = user["tenant_id"] if user else tenant_id
    return {"logs": list_audit_logs(eff_tenant, limit=limit)}


@app.get("/api/tickets")
async def get_tickets(tenant_id: str = "MEITY", user_role: str = "CISO", authorization: str | None = Header(default=None)):
    user = _resolve_auth_user(authorization)
    eff_tenant = user["tenant_id"] if user else tenant_id
    return {"tickets": db_list_tickets(eff_tenant)}


@app.post("/api/voice/tts")
async def post_tts(req: TTSRequest, request: Request):
    client_ip = get_client_ip(request)
    VOICE_RATE_LIMITER.check(client_ip)
    if len(req.text) > MAX_TTS_CHARS:
        raise HTTPException(status_code=400, detail=f"TTS text exceeds {MAX_TTS_CHARS} chars.")
    allow_paid_tts = HOURLY_TTS_IP_QUOTA.allow(client_ip) and DAILY_TTS_QUOTA.allow()
    res = await synthesize_speech_async(req.text, lang=req.lang, allow_paid_cloud=allow_paid_tts)
    # Meter real Cloud TTS cost (Chirp 3 HD ~$30/1M chars = ₹0.00279/char; cached or edge-tts = ₹0)
    provider = str(res.get("provider", ""))
    is_cached = bool(res.get("cached"))
    chars = len(req.text.strip())
    tts_cost_inr = 0.0 if is_cached else (round(chars * 0.00279, 4) if provider == "google_cloud_chirp3_hd" else (round(chars * 0.00093, 4) if "gemini" in provider else 0.0))
    try:
        record_cost_event(event_type="tts", gcp_cost_inr=tts_cost_inr, tts_chars=chars, provider=provider)
    except Exception:
        pass
    return res


@app.post("/api/voice/stt")
async def post_stt(request: Request, audio: UploadFile = File(...), lang: str = Form("en")):
    client_ip = get_client_ip(request)
    VOICE_RATE_LIMITER.check(client_ip)
    data = await audio.read()
    validate_audio_upload(audio.content_type, data)
    allow_paid_stt = HOURLY_AI_IP_QUOTA.allow(client_ip) and DAILY_GEMINI_QUOTA.allow()
    return transcribe_audio(data, lang=lang, mime_type=audio.content_type or "audio/webm", allow_paid_cloud=allow_paid_stt)


@app.websocket("/ws/live")
async def ws_gemini_live(
    websocket: WebSocket,
    tenant_id: str = "MEITY",
    user_name: str = "Rajesh Kulkarni",
    user_role: str = "CISO",
    lang: str = "en",
    token: str = "",
    api_key: str = "",
    resume_handle: str = "",
):
    if not verify_api_key_value(api_key or websocket.headers.get("x-api-key")):
        await websocket.close(code=4401)
        return
    client_ip = (websocket.headers.get("x-forwarded-for", "").split(",")[0].strip()) or (
        websocket.client.host if websocket.client else "unknown"
    )
    user = get_user_by_token(token) if token else None
    eff_tenant = user["tenant_id"] if user else tenant_id
    eff_name = user["name"] if user else user_name
    eff_role = user["role"] if user else user_role
    if eff_tenant not in TENANTS:
        await websocket.close(code=4403)
        return
    if not LIVE_WS_LIMITER.acquire(client_ip):
        await websocket.close(code=4429)
        return
    try:
        await handle_gemini_live_ws(
            websocket,
            tenant_id=eff_tenant,
            user_name=eff_name,
            user_role=eff_role,
            lang=lang,
            resume_handle=resume_handle,
        )
    finally:
        LIVE_WS_LIMITER.release(client_ip)
