"""Native Audio-to-Audio Gemini Live WebSocket Bridge (/ws/live).
Streams 16kHz PCM mic audio from the browser directly to Vertex AI
`gemini-live-2.5-flash-native-audio`, handles live MCP function/tool calls,
supports mid-sentence interruptions (barge-in), and streams 24kHz PCM audio
+ live transcripts + response latency back to the browser.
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

from .db import capture_knowledge, create_approval_request, log_audit_event
from .mcp_client import call_mcp_tool
from .system_instructions import build_system_instruction


def _build_live_tools() -> list[types.Tool]:
    return [
        types.Tool(
            function_declarations=[
                types.FunctionDeclaration(
                    name="get_open_findings",
                    description="Fetch unresolved cybersecurity audit findings and overdue critical NCs for the officer's department.",
                    parameters=types.Schema(
                        type=types.Type.OBJECT,
                        properties={
                            "severity": types.Schema(type=types.Type.STRING, description="Optional severity filter: Critical or High")
                        },
                    ),
                ),
                types.FunctionDeclaration(
                    name="get_nc_details",
                    description="Get plain-language explanation, policy clause, owner, and step-by-step fix instructions for a specific Non-Compliance ID like NC-14 or NC-16.",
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
                    description="Capture a spoken field observation, fix update, or operational note from the officer into the department's Knowledge Base.",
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
) -> dict[str, Any]:
    if name == "get_open_findings":
        r = await call_mcp_tool("mcp-audit-grc", "get_open_findings", tenant_id, user_role, args)
        log_audit_event(tenant_id, user_name, user_role, "LIVE_MCP:GET_OPEN_FINDINGS", json.dumps(args), ["Security Audit Agent", "Risk Intelligence Agent"], ["mcp-audit-grc:get_open_findings"])
        return r["data"]
    if name == "get_nc_details":
        r_nc = await call_mcp_tool("mcp-audit-grc", "get_nc_details", tenant_id, user_role, args)
        r_pol = await call_mcp_tool("mcp-policy-docs", "get_remediation_guide", tenant_id, user_role, args)
        log_audit_event(tenant_id, user_name, user_role, "LIVE_MCP:GET_NC_DETAILS", json.dumps(args), ["Security Audit Agent", "Remediation Agent", "Evidence & Docs Agent"], ["mcp-audit-grc:get_nc_details", "mcp-policy-docs:get_remediation_guide"])
        return {"finding": r_nc["data"]["finding"], "policy": r_pol["data"]["policy_citation"]}
    if name == "get_siem_alerts":
        r = await call_mcp_tool("mcp-vuln-siem", "get_siem_alerts", tenant_id, user_role)
        log_audit_event(tenant_id, user_name, user_role, "LIVE_MCP:GET_SIEM_ALERTS", "{}", ["Risk Intelligence Agent"], ["mcp-vuln-siem:get_siem_alerts"])
        return r["data"]
    if name == "get_governance_info":
        r1, r2, r3 = await asyncio.gather(
            call_mcp_tool("mcp-gov-rbac", "list_auditable_entities", tenant_id, user_role),
            call_mcp_tool("mcp-gov-rbac", "list_assigned_auditors", tenant_id, user_role),
            call_mcp_tool("mcp-gov-rbac", "get_role_matrix", tenant_id, user_role),
        )
        log_audit_event(tenant_id, user_name, user_role, "LIVE_MCP:GOVERNANCE", "{}", ["Compliance Agent", "Evidence & Docs Agent"], ["mcp-gov-rbac:*"])
        return {"entities": r1["data"]["entities"], "auditors": r2["data"]["auditors"], "role_matrix": r3["data"]["role_matrix"]}
    if name == "get_compliance_matrix":
        r = await call_mcp_tool("mcp-audit-grc", "get_compliance_matrix", tenant_id, user_role)
        log_audit_event(tenant_id, user_name, user_role, "LIVE_MCP:COMPLIANCE_MATRIX", "{}", ["Compliance Agent"], ["mcp-audit-grc:get_compliance_matrix"])
        return r["data"]
    if name == "propose_remediation_ticket":
        r_v = await call_mcp_tool("mcp-vuln-siem", "get_overdue_criticals", tenant_id, user_role)
        items = r_v["data"]["overdue_findings"]
        nc_id = args.get("nc_id")
        if nc_id:
            r_one = await call_mcp_tool("mcp-audit-grc", "get_nc_details", tenant_id, user_role, {"nc_id": nc_id})
            if r_one["data"].get("finding"):
                items = [r_one["data"]["finding"]]
        payload = [
            {"finding_id": f["id"], "title": f"Remediate {f['id']}: {f['title']}", "priority": "Critical", "assignee": f["owner"]}
            for f in items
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
        return {"approval_id": appr["id"], "status": "pending_officer_approval", "proposed_tickets": payload}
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
        return {"saved": entry}
    return {"error": f"Unknown tool: {name}"}


async def handle_gemini_live_ws(
    ws: WebSocket,
    tenant_id: str = "MH-DEPT-A",
    user_name: str = "Rajesh Kulkarni",
    user_role: str = "CISO",
    lang: str = "en",
) -> None:
    await ws.accept()
    project = os.getenv("VERTEX_PROJECT", os.getenv("GOOGLE_CLOUD_PROJECT", "stable-ring-515218-r3"))
    live_location = os.getenv("GEMINI_LIVE_LOCATION", "us-central1")
    live_model = os.getenv("GEMINI_LIVE_MODEL", "gemini-live-2.5-flash-native-audio")
    sys_inst = build_system_instruction(tenant_id, user_name, user_role, lang)

    try:
        client = genai.Client(vertexai=True, project=project, location=live_location)
        config = types.LiveConnectConfig(
            response_modalities=["AUDIO"],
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
                "location": live_location,
                "project": project,
                "tenant_id": tenant_id,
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
                            res_data = await _execute_live_tool(fc.name, fc.args or {}, tenant_id, user_name, user_role)
                            fn_responses.append(
                                types.FunctionResponse(id=fc.id, name=fc.name, response={"result": res_data})
                            )
                            cites = []
                            if fc.name == "get_nc_details" and isinstance(res_data, dict) and res_data.get("finding"):
                                f = res_data["finding"]
                                cites = [
                                    {"code": f"Audit Report · {f.get('audit_id', 'N/A')}", "detail": f"{f.get('id')} — {f.get('title')}"},
                                    {"code": f"Policy · {f.get('policy_clause', 'CERT-In')}", "detail": f"Owner: {f.get('owner', '')}"},
                                ]
                            elif fc.name == "get_open_findings" and isinstance(res_data, dict):
                                cites = [
                                    {"code": f"Finding · {f['id']} ({f.get('audit_id', '')})", "detail": f"{f['title']} ({f.get('policy_clause', '')})"}
                                    for f in (res_data.get("findings") or [])[:4]
                                ]
                            elif fc.name == "get_siem_alerts" and isinstance(res_data, dict):
                                cites = [
                                    {"code": f"SIEM · {a['alert_id']}", "detail": f"{a['asset']} — {a['summary']}"}
                                    for a in (res_data.get("alerts") or [])[:3]
                                ]
                            elif fc.name == "get_compliance_matrix" and isinstance(res_data, dict):
                                cites = [
                                    {"code": f"Compliance · {m['standard']}", "detail": f"{m['compliance_pct']}% compliant ({m['passed']}/{m['total_controls']} passed)"}
                                    for m in (res_data.get("matrix") or [])[:4]
                                ]
                            await ws.send_json({"type": "tool_result", "tool": fc.name, "summary": "Completed via MCP", "citations": cites})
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
