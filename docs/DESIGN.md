# Design Doc: MyVoice MyCyberSecurity
> **Tagline:** *Your Voice. Your Cybersecurity. Your Control.*  
> **Hackathon:** Build with Google Gemini (Category: *Voice-Powered Enterprise Knowledge & Decision Agent*)  
> **Team:** VANGUARD · **Leader:** Sachin Ghumbre  
> **Target Deadline:** 1 Dec 2026 (Live Cloud Run Deployment + 2-Min Demo Video)  
> **Selected Approach:** **Approach C — Full Microservice MCP Mesh + Google Cloud STT/TTS + 3-Panel Voice War Room Console**  
> **Status:** Approved in `gstack-office-hours` (Builder Mode) → Ready for `gstack-autoplan` & Implementation

---

## 1. Problem & Product Definition
Government cybersecurity and audit information is scattered across disconnected portals, databases, and lengthy PDF reports (Audit/GRC, Vulnerability/SIEM, Policy Repositories, Asset/Role Matrices, and Ticketing tools). Officers—CISOs, IT Officers, Auditors, Department Heads, Technical Leads, and non-security teams—lose hours switching portals and struggle to interpret technical Non-Compliances (NCs) and required fix steps.

**MyVoice MyCyberSecurity** is a **standalone, voice-first multi-agent AI assistant** (*not* a voice-triggered security scanner). It connects via governed **Model Context Protocol (MCP)** microservices to an organization's existing cybersecurity ecosystem, letting officers speak naturally in **English, Hindi, or Marathi** to investigate findings, policies, auditable entities, assigned auditors, role/compliance matrices, understand NCs with step-by-step fix guidance, and initiate **officer-approved** remediation tickets.

**Strict Scope Constraint:** 100% standalone product powered by realistic, rich sample multi-department government datasets (**Maharashtra Govt Dept A** & **Dept B** for live tenant isolation proof)—zero dependency on SecureNation AI Auditor.

---

## 2. System Architecture (Approach C — MCP Microservice Mesh + Cloud STT/TTS)

```text
[Government Officer — Web Console / Mobile View]
        │  (Voice Mic / Audio Stream / Spoken Replies)
        ▼
[Voice Pipeline: Google Cloud STT & TTS (+ Browser Web Speech Fallback)]
        │  (Transcribed Prompt + SSO/RBAC Role & Tenant Token)
        ▼
[Core Orchestrator — FastAPI + Gemini 2.5 Supervisor + 6 Specialist Agents]
  ├── Security Audit Agent      (audits, findings, open NCs, status)
  ├── Compliance Agent          (CERT-In/MeitY/GIGW/DPDP rules, compliance matrix)
  ├── Risk Intelligence Agent   (severity, overdue SLAs, public-facing impact)
  ├── Remediation Agent         (plain-language NC explanation + step-by-step fixes)
  ├── Evidence & Docs Agent     (policy PDFs, reports, citations)
  └── Workflow Agent            (HITL-gated ticket creation & follow-ups)
        │
        ▼
[Secure Integration & RBAC Gateway]
  • Explicit tenant isolation (Dept A vs Dept B — zero cross-tenant leakage)
  • Scoped read-only queries by default (zero master DB credentials)
  • Human-in-the-Loop (HITL) Approval Gate for any write action
  • Immutable Audit Log (every query, MCP call, citation & approval recorded)
        │  (JSON-RPC 2.0 over HTTP / MCP Protocol)
        ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    5 Independent MCP Microservices                      │
├─────────────────┬─────────────────┬──────────────────┬──────────────────┤
│ 1. mcp-audit    │ 2. mcp-vuln     │ 3. mcp-policy    │ 4. mcp-gov-rbac  │
│ (Port 8101)     │ (Port 8102)     │ (Port 8103)      │ (Port 8104)      │
│ Audit/GRC DB    │ SIEM & Vulns    │ Policies & Docs  │ Auditors & Roles │
├─────────────────┴─────────────────┴──────────────────┴──────────────────┤
│ 5. mcp-ticketing (Port 8105) — ServiceNow / Jira Tickets (HITL-Gated)   │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Security & Governance Design Principles
1. **Explicit Connector Registry:** Each department explicitly connects approved MCP endpoints—no unrestricted access.
2. **Identity-Scoped RBAC:** Logged-in user's role (`Admin`, `CISO`, `IT Officer`, `Department Head`, `Auditor`) & Ministry tenant (`MEITY`, `MOHFW`, `MORTH`) are passed on every MCP call; cross-ministry requests are hard-denied (`403`) and logged.
3. **Enterprise DDoS & Cost Guardrails (`security.py`):** Mandatory `X-API-Key` on `/api/*` & `/ws/live`, strict CORS locked to Cloud Run frontend, per-IP sliding-window rate limits (`120/min` general, `35/min` AI, `20/min` login), daily global Gemini/TTS cost caps (`600/day` with ₹0 fallback), max `4` concurrent WebSockets, and Cloud Run `--max-instances=2`.
4. **Live Cost Telemetry (`CostSummaryCard.tsx`):** SQLite-persisted metering of questions answered, Vertex AI tokens, Gemini AI cost, Cloud Run/TTS cost, and avg tokens per session in ₹ INR & $ USD (`$1 = ₹93`).
3. **Read-Only First:** MCP query tools only execute scoped read-only lookups; no raw SQL or master credentials exist.
4. **Officer Approval Gate (HITL):** Write tools (`create_remediation_ticket`, `escalate_overdue_nc`) return a structured `pending_approval` proposal—execution occurs **only** after explicit officer click/voice confirmation (`POST /api/approvals/{id}/approve`).
5. **Zero Guesswork / Grounded Citations:** Every spoken & written answer cites exact finding IDs, policy clauses (e.g., `CERT-In Sec 4.2`, `MeitY GIGW 3.0`), and source MCP server names.
6. **100% Audit Trail:** Every voice query, activated agent, MCP tool call, citation, and approval decision is persisted in SQLite (`audit_logs` table) and visible live in the UI.

---

## 4. Live 2-Minute Demo Script & "Whoa" Moments (Target: Dec 1)
1. **Role & Tenant Context (`0:00–0:20`):** Sign in as **CISO — Maharashtra Dept A** on the 3-panel Officer Voice Console (showing all 5 MCP microservices green & connected).
2. **Spoken Multi-System Investigation (`0:20–0:55`):** Click Mic (or 1-click prompt): *"Tell me all unresolved critical cybersecurity audit findings for our department."*
   - Live UI highlights **Supervisor → Audit + Risk + Compliance + Remediation Agents** fanning out across `mcp-audit`, `mcp-vuln`, and `mcp-policy`.
   - Grounded TTS voice speaks back: *"There are 8 unresolved critical findings. 3 are overdue by more than 30 days, 2 relate to API security, and 1 affects a public-facing portal..."* with live KPI cards (`8 Open Critical`, `3 Overdue >30d`, `100% Policy Cited`) and exact clause citations.
3. **Plain-Language NC Explanation + Hindi/Marathi Toggle (`0:55–1:25`):** Ask *"Explain NC-14 in simple language and how to resolve it"* → Switch to **Hindi / Marathi** to show instant plain-language translation + step-by-step fix guidance.
4. **Voice-to-Approval Ticket Action + Audit Log (`1:25–1:50`):** Say *"Create high-priority tickets for the 3 overdue findings"* → **Officer Approval Card** appears → Click **Approve** → Live tickets created in `mcp-ticketing`, Audit Log updates with permanent Query ID, and switch briefly to **Dept B** to prove strict tenant isolation!
5. **Mobile CISO View (`1:50–2:00`):** Toggle to Mobile CISO Companion view showing responsive voice orb & quick prompts.

---

## 5. Tech Stack & Deployment Architecture
- **MCP Microservices (5 services):** Python 3.11 + FastAPI JSON-RPC 2.0 MCP servers (`mcp-services/`), each independently containerized with `/health`, `/mcp/tools`, and `/mcp/call` endpoints.
- **Core Orchestrator (`backend/`):** Python 3.11 + FastAPI, Google Gemini 2.5 Flash (`google-genai` SDK) with deterministic grounded fallback when API key is absent, Google Cloud Speech-to-Text (`google-cloud-speech`) & Text-to-Speech (`google-cloud-texttospeech`) with automatic browser Web Speech API fallback, SQLite state/audit DB.
- **Frontend (`frontend/`):** Next.js 14 (App Router), TypeScript, Tailwind CSS — 3-panel Officer Voice Console, live waveform, 6-agent execution trace, citations rail, Officer Approval modal, Audit Log drawer, EN/HI/MR toggle, Tenant/Role switcher, and Mobile View toggle.
- **Orchestration & Deploy:** `docker-compose.yml` (runs all 7 containers locally: 5 MCP servers + Core Backend + Next.js Frontend) + `deploy/deploy-gcp.sh` for turnkey **Google Cloud Run (`asia-south1` Mumbai)** deployment.

---

## 6. Verification Plan (for `gstack-qa` & `gstack-review`)
- **Automated Backend + MCP Tests (`pytest`):** Verify all 5 MCP microservices, tenant isolation (`Dept A` cannot access `Dept B`), RBAC checks, 6-agent routing, HITL approval lifecycle (pending → approved → ticket created), and immutable audit logging.
- **Frontend Typecheck & Build:** `npx tsc --noEmit` (0 errors) + `npm run build` (clean production build).
- **Live Browser QA (`gstack-qa` / Playwright):** Verify voice query flow, 6-agent trace, KPI cards, Hindi/Marathi switch, Approval Gate ticket creation, tenant isolation switch, and Mobile view with zero console errors.
- **Live Cloud Run Health + 2-Min Recorded Demo Video:** Deploy to `asia-south1` and record a crisp 2-minute 1080p walkthrough video.
