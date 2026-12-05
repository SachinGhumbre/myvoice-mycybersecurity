"""Native Audio-to-Audio Gemini Live WebSocket Bridge (/ws/live).
Implements all Google Cloud Gemini Live best practices:
- Explicit speech_config (voice_name=Charon, Indian language_code: en-IN / hi-IN / mr-IN)
- Tuned Semantic VAD (automatic_activity_detection for smooth turn-taking & barge-in)
- Context Window Compression (SlidingWindow) + Session Resumption (long sessions)
- Real-time usage_metadata token & cost metering
- Multimodal image/screen-frame input (send_realtime_input media)
- Agentic UI updates: streams structured table_rows + citations on every live MCP tool call
- Persistent cross-session officer memory injected into System Instructions
"""
from __future__ import annotations

import asyncio
import base64
import json
import os
import time
from typing import Any

from fastapi import WebSocket, WebSocketDisconnect
from google import genai
from google.genai import types

from .db import (
    capture_knowledge,
    create_approval_request,
    db_get_compliance_matrix,
    db_list_findings,
    db_list_siem_alerts,
    list_audit_logs,
    list_captured_knowledge,
    log_audit_event,
    record_cost_event,
)
from .mcp_client import call_mcp_tool
from .system_instructions import build_system_instruction

# Shared real-time Vertex AI usage_metadata tracker (live + text turns)
USAGE_TRACKER: dict[str, Any] = {
    "turns_metered": 0,
    "prompt_tokens": 0,
    "output_tokens": 0,
    "total_tokens": 0,
    "est_cost_inr": 0.0,
}


def record_usage_metadata(usage: Any) -> dict[str, Any] | None:
    if not usage:
        return None
    pt = int(getattr(usage, "prompt_token_count", 0) or 0)
    ot = int(getattr(usage, "candidates_token_count", 0) or getattr(usage, "response_token_count", 0) or 0)
    tt = int(getattr(usage, "total_token_count", 0) or (pt + ot))
    if tt <= 0:
        return None
    # Gemini Flash real Vertex AI pricing at $1 = ₹93 ($0.15/1M prompt, $0.60/1M output)
    turn_cost = round(pt * 0.00001395 + ot * 0.0000558, 4)
    USAGE_TRACKER["turns_metered"] += 1
    USAGE_TRACKER["prompt_tokens"] += pt
    USAGE_TRACKER["output_tokens"] += ot
    USAGE_TRACKER["total_tokens"] += tt
    USAGE_TRACKER["est_cost_inr"] = round(USAGE_TRACKER["est_cost_inr"] + turn_cost, 4)
    try:
        record_cost_event(
            event_type="gemini_ai",
            prompt_tokens=pt,
            output_tokens=ot,
            total_tokens=tt,
            ai_cost_inr=turn_cost,
            provider="vertex_gemini",
        )
    except Exception:
        pass
    return {
        "turn_tokens": tt,
        "total_tokens": USAGE_TRACKER["total_tokens"],
        "turn_cost_inr": turn_cost,
        "total_cost_inr": USAGE_TRACKER["est_cost_inr"],
    }


def _build_live_tools() -> list[types.Tool]:
    return [
        types.Tool(
            function_declarations=[
                types.FunctionDeclaration(
                    name="get_open_findings",
                    description="Fetch unresolved cybersecurity audit findings and overdue critical NCs for the department.",
                    parameters=types.Schema(
                        type=types.Type.OBJECT,
                        properties={
                            "severity": types.Schema(type=types.Type.STRING, description="Optional severity filter: Critical or High")
                        },
                    ),
                ),
                types.FunctionDeclaration(
                    name="get_nc_details",
                    description="Get plain-language explanation, policy clause, owner, and step-by-step fix instructions for a specific Non-Compliance ID like NC-14, NC-B04, or NC-C01.",
                    parameters=types.Schema(
                        type=types.Type.OBJECT,
                        properties={"nc_id": types.Schema(type=types.Type.STRING, description="Finding ID such as NC-14")},
                        required=["nc_id"],
                    ),
                ),
                types.FunctionDeclaration(
                    name="get_siem_alerts",
                    description="Fetch active SIEM security alerts correlated with open department findings.",
                    parameters=types.Schema(type=types.Type.OBJECT, properties={}),
                ),
                types.FunctionDeclaration(
                    name="get_governance_info",
                    description="Get auditable entities, assigned CERT-In/CISA auditors, and the department Role Matrix.",
                    parameters=types.Schema(type=types.Type.OBJECT, properties={}),
                ),
                types.FunctionDeclaration(
                    name="get_compliance_matrix",
                    description="Get department compliance percentages across CERT-In, MeitY GIGW 3.0, ISO 27001, and DPDP Act 2023.",
                    parameters=types.Schema(type=types.Type.OBJECT, properties={}),
                ),
                types.FunctionDeclaration(
                    name="propose_remediation_ticket",
                    description="Create a Human-in-the-Loop Officer Approval request to raise high-priority ServiceNow/Jira remediation tickets.",
                    parameters=types.Schema(
                        type=types.Type.OBJECT,
                        properties={
                            "nc_id": types.Schema(type=types.Type.STRING, description="Optional specific NC ID; omit to propose tickets for all overdue critical findings")
                        },
                    ),
                ),
                types.FunctionDeclaration(
                    name="capture_field_knowledge",
                    description="Capture a spoken field observation, fix update, or operational note into the department Knowledge Base.",
                    parameters=types.Schema(
                        type=types.Type.OBJECT,
                        properties={
                            "title": types.Schema(type=types.Type.STRING, description="Short title of the observation"),
                            "note": types.Schema(type=types.Type.STRING, description="Full structured observation details"),
                            "category": types.Schema(type=types.Type.STRING, description="Category such as Field Update, Remediation Note, or Policy Feedback"),
                        },
                        required=["title", "note"],
                    ),
                ),
            ]
        )
    ]


async def _execute_live_tool(
    name: str, args: dict[str, Any], tenant_id: str, user_name: str, user_role: str
) -> tuple[dict[str, Any], str, list[dict[str, Any]], list[dict[str, str]]]:
    """Execute live MCP/SQLite tool and return (result_data, ui_table_title, ui_table_rows, ui_citations)."""
    db_scope = "ALL" if user_role == "Admin" else tenant_id

    if name == "get_open_findings":
        items = db_list_findings(db_scope)
        sev = args.get("severity")
        if sev:
            items = [f for f in items if f["severity"].lower() == str(sev).lower()]
        data = {
            "total_open": len(items),
            "overdue_30d": sum(1 for f in items if f["overdue_30d"]),
            "findings": items,
        }
        log_audit_event(tenant_id, user_name, user_role, "LIVE_MCP:GET_OPEN_FINDINGS", json.dumps(args), ["Security Audit Agent"], ["sqlite:findings", "mcp-audit-grc:get_open_findings"])
        cites = [{"code": f"Finding · {f['id']} ({f.get('audit_id', '')})", "detail": f"{f['title']} ({f.get('policy_clause', '')})"} for f in items[:4]]
        return data, f"Open Audit Findings ({len(items)})", items[:8], cites

    if name == "get_nc_details":
        nc_id = str(args.get("nc_id", "")).upper()
        items = db_list_findings(db_scope)
        match = next((f for f in items if f["id"].upper() == nc_id), items[0] if items else None)
        log_audit_event(tenant_id, user_name, user_role, "LIVE_MCP:GET_NC_DETAILS", json.dumps(args), ["Security Audit Agent", "Remediation Agent"], ["sqlite:findings", "mcp-policy-docs:get_remediation_guide"])
        cites = []
        if match:
            cites = [
                {"code": f"Audit Report · {match.get('audit_id', '')}", "detail": f"{match['id']} — {match['title']}"},
                {"code": f"Policy · {match.get('policy_clause', '')}", "detail": f"Owner: {match.get('owner', '')}"},
            ]
        return {"finding": match}, f"Finding Details · {nc_id}", [match] if match else [], cites

    if name == "get_siem_alerts":
        alerts = db_list_siem_alerts(db_scope)
        log_audit_event(tenant_id, user_name, user_role, "LIVE_MCP:GET_SIEM_ALERTS", "{}", ["Risk Intelligence Agent"], ["sqlite:siem_alerts"])
        cites = [{"code": f"SIEM · {a['alert_id']}", "detail": f"{a['asset']} — {a['summary']}"} for a in alerts[:4]]
        return {"alerts": alerts}, f"Active SIEM Alerts ({len(alerts)})", alerts[:8], cites

    if name == "get_governance_info":
        r1, r2, r3 = await asyncio.gather(
            call_mcp_tool("mcp-gov-rbac", "list_auditable_entities", tenant_id, user_role),
            call_mcp_tool("mcp-gov-rbac", "list_assigned_auditors", tenant_id, user_role),
            call_mcp_tool("mcp-gov-rbac", "get_role_matrix", tenant_id, user_role),
        )
        log_audit_event(tenant_id, user_name, user_role, "LIVE_MCP:GOVERNANCE", "{}", ["Compliance Agent"], ["mcp-gov-rbac:*"])
        ents = r1["data"]["entities"]
        cites = [{"code": "Governance", "detail": f"{len(ents)} auditable entities & {len(r2['data']['auditors'])} empanelled auditors"}]
        return {"entities": ents, "auditors": r2["data"]["auditors"], "role_matrix": r3["data"]["role_matrix"]}, "Auditable Entities & Governance", ents[:8], cites

    if name == "get_compliance_matrix":
        mat = db_get_compliance_matrix(db_scope)
        log_audit_event(tenant_id, user_name, user_role, "LIVE_MCP:COMPLIANCE_MATRIX", "{}", ["Compliance Agent"], ["sqlite:compliance_matrix"])
        cites = [{"code": f"Compliance · {m['standard']}", "detail": f"{m['compliance_pct']}% ({m['passed']}/{m['total_controls']} controls passed)"} for m in mat[:4]]
        return {"matrix": mat}, "Department Compliance Matrix", mat[:8], cites

    if name == "propose_remediation_ticket":
        items = [f for f in db_list_findings(db_scope) if f["overdue_30d"]]
        nc_id = args.get("nc_id")
        if nc_id:
            m = next((f for f in db_list_findings(db_scope) if f["id"].upper() == str(nc_id).upper()), None)
            if m:
                items = [m]
        payload = [
            {"finding_id": f["id"], "title": f"Remediate {f['id']}: {f['title']}", "priority": "Critical", "assignee": f["owner"]}
            for f in items[:5]
        ]
        appr = create_approval_request(
            tenant_id=tenant_id,
            requested_by=user_name,
            requested_role=user_role,
            action_title=f"Create {len(payload)} High-Priority ServiceNow/Jira Ticket(s)",
            action_summary=f"Create remediation ticket(s) for {', '.join(p['finding_id'] for p in payload)}.",
            mcp_service="mcp-ticketing",
            mcp_tool="create_remediation_ticket",
            payload=payload,
        )
        log_audit_event(tenant_id, user_name, user_role, "LIVE_MCP:PROPOSE_TICKET", json.dumps(args), ["Workflow Agent"], ["mcp-ticketing:PROPOSAL_GATED"], status="PENDING_APPROVAL")
        cites = [{"code": f"Approval Gate · #{appr['id']}", "detail": f"Awaiting Officer Sign-Off for {len(payload)} ticket(s)"}]
        return {"approval_id": appr["id"], "status": "pending_officer_approval", "proposed_tickets": payload}, f"Proposed Tickets (Approval #{appr['id']})", payload, cites

    if name == "capture_field_knowledge":
        entry = capture_knowledge(
            tenant_id=tenant_id,
            author_name=user_name,
            author_role=user_role,
            title=str(args.get("title", "Field Observation")),
            note=str(args.get("note", "")),
            category=str(args.get("category", "Field Update")),
        )
        log_audit_event(tenant_id, user_name, user_role, "LIVE_KB:CAPTURE", entry["title"], ["Evidence & Docs Agent"], ["knowledge-base:capture"])
        cites = [{"code": f"KB-#{entry['id']}", "detail": f"{entry['title']} — saved to Knowledge Base"}]
        return {"saved": entry}, f"Captured Field Knowledge · KB-#{entry['id']}", [entry], cites

    return {"error": f"Unknown tool: {name}"}, "", [], []


def _load_officer_memory(tenant_id: str, user_role: str) -> list[str]:
    scope = "ALL" if user_role == "Admin" else tenant_id
    notes = list_captured_knowledge(scope, limit=3)
    logs = list_audit_logs(scope, limit=4)
    mem: list[str] = []
    for n in notes:
        mem.append(f"Field Note KB-#{n['id']} ({n['title']}): {n['note']}")
    for lg in logs:
        if lg["action_type"].startswith("VOICE_QUERY"):
            mem.append(f"Prior Question ({lg['timestamp']}): {lg['query_text'][:90]}")
    return mem[:5]


async def handle_gemini_live_ws(
    ws: WebSocket,
    tenant_id: str = "MEITY",
    user_name: str = "Rajesh Kulkarni",
    user_role: str = "CISO",
    lang: str = "en",
    resume_handle: str = "",
) -> None:
    await ws.accept()
    project = os.getenv("VERTEX_PROJECT", os.getenv("GOOGLE_CLOUD_PROJECT", "stable-ring-515218-r3"))
    live_location = os.getenv("GEMINI_LIVE_LOCATION", "us-central1")
    live_model = os.getenv("GEMINI_LIVE_MODEL", "gemini-live-2.5-flash-native-audio")
    lang_code = {"en": "en-IN", "hi": "hi-IN", "mr": "mr-IN"}.get(lang, "en-IN")
    sys_inst = build_system_instruction(
        tenant_id, user_name, user_role, lang,
        recent_memory=_load_officer_memory(tenant_id, user_role),
    )

    try:
        client = genai.Client(vertexai=True, project=project, location=live_location)
        config = types.LiveConnectConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                language_code=lang_code,
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Charon")
                ),
            ),
            realtime_input_config=types.RealtimeInputConfig(
                automatic_activity_detection=types.AutomaticActivityDetection(
                    disabled=False,
                    start_of_speech_sensitivity=types.StartSensitivity.START_SENSITIVITY_HIGH,
                    end_of_speech_sensitivity=types.EndSensitivity.END_SENSITIVITY_HIGH,
                    silence_duration_ms=700,
                )
            ),
            context_window_compression=types.ContextWindowCompressionConfig(
                sliding_window=types.SlidingWindow()
            ),
            session_resumption=types.SessionResumptionConfig(handle=resume_handle or None),
            system_instruction=types.Content(parts=[types.Part.from_text(text=sys_inst)]),
            tools=_build_live_tools(),
            input_audio_transcription=types.AudioTranscriptionConfig(),
            output_audio_transcription=types.AudioTranscriptionConfig(),
        )
    except Exception as exc:
        await ws.send_json({"type": "error", "message": f"Vertex AI Live init failed: {exc}"})
        await ws.close()
        return

    turn_start_ts = [time.perf_counter()]
    first_audio_sent = [False]

    try:
        async with client.aio.live.connect(model=live_model, config=config) as session:
            await ws.send_json({
                "type": "ready",
                "model": live_model,
                "voice": "Charon",
                "language_code": lang_code,
                "location": live_location,
                "project": project,
                "tenant_id": tenant_id,
                "semantic_vad": True,
                "context_compression": True,
            })

            async def recv_from_client():
                try:
                    while True:
                        raw = await ws.receive_text()
                        msg = json.loads(raw)
                        mtype = msg.get("type")
                        if mtype == "audio_chunk":
                            pcm = base64.b64decode(msg["data"])
                            await session.send_realtime_input(
                                audio=types.Blob(data=pcm, mime_type="audio/pcm;rate=16000")
                            )
                        elif mtype == "image_frame":
                            img_bytes = base64.b64decode(msg["data"])
                            await session.send_realtime_input(
                                media=types.Blob(data=img_bytes, mime_type=msg.get("mime_type", "image/jpeg"))
                            )
                        elif mtype == "text_turn":
                            turn_start_ts[0] = time.perf_counter()
                            first_audio_sent[0] = False
                            await session.send_client_content(
                                turns=types.Content(role="user", parts=[types.Part.from_text(text=msg["text"])]),
                                turn_complete=True,
                            )
                        elif mtype == "end_of_speech":
                            turn_start_ts[0] = time.perf_counter()
                            first_audio_sent[0] = False
                            await session.send_realtime_input(audio_stream_end=True)
                except WebSocketDisconnect:
                    pass

            async def recv_from_gemini():
                async for response in session.receive():
                    # Forward real-time usage_metadata metering
                    um = getattr(response, "usage_metadata", None)
                    if um:
                        metered = record_usage_metadata(um)
                        if metered:
                            await ws.send_json({"type": "usage", **metered})

                    # Forward session resumption handle for seamless reconnects
                    sru = getattr(response, "session_resumption_update", None)
                    if sru and getattr(sru, "new_handle", None):
                        await ws.send_json({"type": "session_handle", "handle": sru.new_handle})

                    sc = response.server_content
                    if sc:
                        if sc.interrupted:
                            await ws.send_json({"type": "interrupted"})
                        if sc.input_transcription and sc.input_transcription.text:
                            turn_start_ts[0] = time.perf_counter()
                            first_audio_sent[0] = False
                            await ws.send_json({"type": "input_transcript", "text": sc.input_transcription.text})
                        if sc.output_transcription and sc.output_transcription.text:
                            await ws.send_json({"type": "output_transcript", "text": sc.output_transcription.text})
                        if sc.model_turn and sc.model_turn.parts:
                            for part in sc.model_turn.parts:
                                if part.inline_data and part.inline_data.data:
                                    lat_ms = None
                                    if not first_audio_sent[0]:
                                        first_audio_sent[0] = True
                                        lat_ms = round((time.perf_counter() - turn_start_ts[0]) * 1000)
                                    await ws.send_json({
                                        "type": "audio_out",
                                        "data": base64.b64encode(part.inline_data.data).decode("ascii"),
                                        "latency_ms": lat_ms,
                                    })
                        if sc.turn_complete:
                            await ws.send_json({"type": "turn_complete"})

                    tc = response.tool_call
                    if tc and tc.function_calls:
                        fn_responses = []
                        for fc in tc.function_calls:
                            await ws.send_json({"type": "tool_call", "tool": fc.name, "args": fc.args or {}})
                            res_data, tbl_title, tbl_rows, cites = await _execute_live_tool(
                                fc.name, fc.args or {}, tenant_id, user_name, user_role
                            )
                            fn_responses.append(
                                types.FunctionResponse(id=fc.id, name=fc.name, response={"result": res_data})
                            )
                            await ws.send_json({
                                "type": "tool_result",
                                "tool": fc.name,
                                "summary": "Completed via MCP",
                                "table_title": tbl_title,
                                "table_rows": tbl_rows,
                                "citations": cites,
                            })
                        await session.send_tool_response(function_responses=fn_responses)

            t1 = asyncio.create_task(recv_from_client())
            t2 = asyncio.create_task(recv_from_gemini())
            done, pending = await asyncio.wait([t1, t2], return_when=asyncio.FIRST_COMPLETED)
            for p in pending:
                p.cancel()
    except WebSocketDisconnect:
        pass
    except Exception as exc:
        try:
            await ws.send_json({"type": "error", "message": f"Gemini Live session ended: {exc}"})
        except Exception:
            pass
