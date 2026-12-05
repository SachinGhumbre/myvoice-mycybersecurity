# MyVoice MyCyberSecurity — Your Auditor Friend

> **Build with Google Gemini: Voice & Conversational AI Challenge (India)**  
> **Theme:** Voice-Powered Enterprise Knowledge & Decision Agent  
> **Tagline:** *Your Voice. Your Cybersecurity. Your Control.*  
> **Live Web Voice Console (Google Cloud Run · Mumbai `asia-south1`):** https://myvoice-frontend-xwf5yfdaoq-el.a.run.app  
> **Live Backend API & Docs:** https://myvoice-backend-xwf5yfdaoq-el.a.run.app/docs  
> **Live Health & Security Guardrails:** https://myvoice-backend-xwf5yfdaoq-el.a.run.app/api/health

**MyVoice MyCyberSecurity** is a **standalone, enterprise-grade, voice-first multi-agent cybersecurity intelligence & decision platform** built for Indian government CISOs, IT Officers, Department Heads, and Field Security Engineers. It combines **Vertex AI Gemini Live Native Audio (`gemini-live-2.5-flash-native-audio`)**, **Gemini 3 Flash (`gemini-3-flash-preview`)**, **Explicit System Instructions**, a **Live SQLite Audit Database**, **Zero-Trust RBAC with Admin User Management**, and **5 Model Context Protocol (MCP) Microservices**.

---

## 1. Executive Summary & Problem Statement

### Target User & Physical Setting
- **Users:** Government CISOs, Department Heads, IT Officers, Empanelled Auditors (CERT-In / CISA), and System Administrators across Government of India Ministries (`MEITY` Ministry of Electronics & IT, `MOHFW` Ministry of Health & Family Welfare, `MORTH` Ministry of Road Transport & Highways).
- **Setting:** On the move — district review meetings, field inspections, server rooms, and regional offices where pausing to type English search queries across 5 disconnected security portals is impractical.

### Operational Friction Solved
Cybersecurity audit reports, non-compliances (NCs), SIEM alerts, Indian regulatory policies (**CERT-In Directions 2022, MeitY GIGW 3.0, DPDP Act 2023, ISO 27001**), RBAC governance matrices, and ServiceNow/Jira remediation tickets sit in separate English-only tools. Officers lose **18+ minutes per query** gathering context, translating findings for regional teams, and manually raising tickets.

### Commercial Viability & Measurable ROI
Tracked live in the top **ROI Metrics Bar** and `GET /api/metrics`:

| Metric | Manual Workflow | MyVoice MyCyberSecurity | Measurable Impact |
| :--- | :--- | :--- | :--- |
| **Lookup & Triage Time** | 18 minutes / query | **15 seconds** (~480 ms live audio) | **98.6% faster** |
| **Cost per Resolved Query** | ~₹450 (officer time) | **₹0.12 / query** (Vertex AI) | **99.97% cost savings** |
| **Monthly Cloud Cost** | Dedicated VM stack | **₹2,500 – ₹7,500 / mo** (Cloud Run) | Scale-to-zero economics |
| **Grounding & Auditability** | Manual cross-checking | **100% DB/MCP-grounded** + Audit Trail | Zero hallucination |
| **Language Coverage** | English-only portals | **English, Hinglish, हिन्दी, मराठी** | Vernacular field reach |

---

## 2. End-to-End Architecture

```mermaid
flowchart LR
    U["Government Officer<br/>(Web & Mobile Console)"] -->|"Speak/Stop + Gemini Live WS (/ws/live)<br/>EN / Hinglish / HI / MR"| FE["Next.js 14 Frontend (Cloud Run)<br/>Your Auditor Friend Avatar<br/>X-API-Key + RBAC + Anti-Overlap Audio"]
    FE -->|"HTTPS + X-API-Key + Bearer / WSS"| SEC["Security & DDoS Shield (security.py)<br/>Per-IP Rate Limits · Strict CORS<br/>Payload Caps · Daily AI/TTS Quotas<br/>WS Concurrency Cap (Max 4)"]
    SEC --> API["FastAPI Orchestrator (Cloud Run)<br/>RBAC Auth · Tenant Guardrail<br/>Explicit System Instructions"]
    API -->|"Native Audio-to-Audio<br/>us-central1"| LIVE["Vertex AI Gemini Live<br/>gemini-live-2.5-flash-native-audio"]
    API -->|"Grounded Reasoning<br/>global"| FLASH["Vertex AI Gemini 3 Flash<br/>gemini-3-flash-preview → 2.5 Flash"]
    API -->|"Studio Indian Voices<br/>en-IN / hi-IN / mr-IN"| VOICE["4-Tier Indian Voice Engine<br/>Chirp 3 HD (0.96x) → Gemini 2.5 TTS<br/>→ edge-tts Indian Neural (₹0)"]
    API --> DB[("Live SQLite Audit DB<br/>audits · findings · siem · tickets<br/>users · approvals · captured_kb")]
    API -->|"Read-Only MCP"| M1["mcp-audit-grc (8101)"]
    API -->|"Read-Only MCP"| M2["mcp-vuln-siem (8102)"]
    API -->|"Read-Only MCP"| M3["mcp-policy-docs (8103)"]
    API -->|"Read-Only MCP"| M4["mcp-gov-rbac (8104)"]
    API -->|"HITL Approval-Gated MCP"| M5["mcp-ticketing (8105)<br/>ServiceNow / Jira"]
```

### 2.1 Indian-Style Voice Quality & Security/DDoS Hardening Architecture (v2.2)

- **4-Tier Studio Indian Voice Pipeline ([`voice.py`](backend/app/voice.py)):**
  1. **Tier 1 — Google Cloud Chirp 3 HD Generative Indian Voices:** `en-IN-Chirp3-HD-Charon`, `hi-IN-Chirp3-HD-Charon`, `mr-IN-Chirp3-HD-Charon` tuned to a natural warm Indian officer cadence (`speaking_rate=0.96`, `audio/mpeg`).
  2. **Tier 2 — Gemini 2.5 Flash Native TTS:** `gemini-2.5-flash-preview-tts` (`voice=Charon`) with native Indian English, Hindi, and Marathi prosody.
  3. **Tier 3 — Zero-Cost Neural Indian Fallback (`edge-tts`):** `en-IN-PrabhatNeural`, `hi-IN-MadhurNeural`, `mr-IN-ManoharNeural` — automatically engaged if paid daily/hourly TTS caps are reached (zero service disruption, ₹0 cost).
  4. **Tier 4 — Indian Browser SpeechSynthesis Fallback:** Explicitly selects `en-IN`/`hi-IN`/`mr-IN` Indian voices with monotonic anti-overlap audio tokens (`audio.playbackRate = 1.0`).
- **DDoS, Abuse & Cloud Cost Protection ([`security.py`](backend/app/security.py)):**
  - **Mandatory `X-API-Key` Gate** on all `/api/*` and `/ws/live` routes (only `/api/health` is public).
  - **Strict CORS** locked exclusively to the deployed `myvoice-frontend` Cloud Run origin.
  - **Per-IP Sliding-Window Rate Limits (HTTP `429` + `Retry-After`):** `120 req/min` general API, `35 req/min` AI queries, `40 req/min` voice TTS/STT, `20 req/min` login brute-force protection.
  - **Soft Cost Guardrails:** `120 calls/hr/IP` and `600 calls/day` global caps on paid Gemini & Cloud TTS — gracefully falling back to ₹0 deterministic grounded responses and ₹0 `edge-tts` Indian neural voices.
  - **WebSocket & Infra Bounds:** Max `4` concurrent `/ws/live` sessions globally (`2/IP`), `256 KB` JSON / `10 MB` audio upload limits, non-root Docker container, HSTS/CSP/X-Frame headers, and Cloud Run `--max-instances=2` + `--concurrency=40`.

---

## 3. Functional Sequence Diagrams

### 3.1 Real-Time Voice Q&A, Cross-Language Retrieval & Mid-Sentence Barge-In (Gemini Live)
```mermaid
sequenceDiagram
    actor Officer as Government Officer (EN / Hinglish / HI / MR)
    participant UI as Next.js Console (Your Auditor Friend)
    participant API as FastAPI Live Bridge (/ws/live)
    participant Live as Vertex AI Gemini Live (us-central1)
    participant MCP as 5 MCP Services + SQLite Audit DB

    Officer->>UI: Clicks "Start Live Audio" & speaks in Hinglish/Hindi/Marathi
    UI->>API: Opens WebSocket (/ws/live?token=...) & streams 16kHz PCM audio
    API->>Live: Connects with System Instructions + 7 MCP Tool Declarations
    Live-->>API: Requests live tool call (e.g., get_open_findings / get_nc_details)
    API->>MCP: Queries tenant-scoped live SQLite Audit DB & MCP connectors
    MCP-->>API: Returns verified findings, SIEM alerts & English policy clauses
    API->>Live: Sends FunctionResponse with grounded records
    Live-->>API: Streams 24kHz native audio answer in Officer's language + transcript
    API-->>UI: Forwards audio chunks + measured latency (ms)
    UI-->>Officer: Plays natural voice response & animates avatar

    opt Mid-Sentence Interruption (Barge-In)
        Officer->>UI: Clicks "Interrupt" or speaks mid-sentence
        UI->>UI: Immediately halts queued audio playback
        Live-->>UI: Emits interrupted signal & listens to new question
    end
```

### 3.2 Zero-Trust RBAC Login, Department Isolation & Admin Governance
```mermaid
sequenceDiagram
    actor User as Officer / System Admin
    participant UI as Login & Console UI
    participant API as FastAPI RBAC Guardrail
    participant DB as SQLite (users · sessions · audits · audit_logs)

    User->>UI: Enters username/password (or clicks 1-Click Demo Account)
    UI->>API: POST /api/auth/login
    API->>DB: Verifies salted SHA-256 hash & creates session token
    DB-->>API: Returns user role, tenant_id, is_admin, can_approve
    API-->>UI: Issues Bearer token (stored in session)

    alt Own Ministry Question (e.g., MeitY CISO asks about NC-14)
        User->>UI: Asks question for MEITY
        UI->>API: POST /api/query (X-API-Key + Authorization: Bearer token)
        API->>DB: Fetches ONLY MEITY rows + logs audit event + meters AI/GCP cost
        API-->>UI: Grounded spoken & visual response
    else Cross-Ministry Attempt (e.g., MeitY CISO asks about MoHFW / NC-B04)
        User->>UI: Asks about e-Hospital / MOHFW
        UI->>API: POST /api/query (X-API-Key + Authorization: Bearer token)
        API->>DB: Logs TENANT_DENIED in immutable audit_logs
        API-->>UI: Politely denies access citing Zero-Trust Ministry Isolation
    else System Admin (admin)
        User->>UI: Opens "RBAC User Admin" tab or queries MEITY / MOHFW / MORTH
        UI->>API: GET/POST/PATCH/DELETE /api/admin/users (403 for non-admins)
        API->>DB: Manages users & reads audits across ALL ministries
        API-->>UI: Full multi-ministry visibility & RBAC management
    end
```

### 3.3 Grounded Action Execution with Officer Approval Gate (HITL Ticketing)
```mermaid
sequenceDiagram
    actor Officer as IT Officer / CISO
    participant UI as Officer Voice Console
    participant API as FastAPI Workflow Agent
    participant DB as SQLite (pending_approvals · tickets · audit_logs)
    participant Ticketing as mcp-ticketing (ServiceNow / Jira)

    Officer->>UI: Speaks "Create high-priority ServiceNow tickets for overdue findings"
    UI->>API: POST /api/query
    API->>DB: Reads overdue Critical NCs & inserts PENDING approval request
    API-->>UI: Spoken read-back of Finding IDs + displays Approval Gate card

    alt Unauthorized Role (IT Officer / Auditor) or Wrong Department
        Officer->>UI: Clicks Approve
        UI->>API: POST /api/approvals/{id}/approve
        API-->>UI: 403 Forbidden (CISO / Dept Head / Admin required)
    else Authorized Approver (CISO / Dept Head / Admin)
        Officer->>UI: Reviews details & clicks Approve
        UI->>API: POST /api/approvals/{id}/approve
        API->>API: Mints one-time HITL-* approval token
        API->>Ticketing: Calls create_remediation_ticket (X-Approval-Token)
        Ticketing-->>API: Returns created SNOW-44xx ticket(s)
        API->>DB: Persists tickets to SQLite + logs APPROVAL_EXECUTED
        API-->>UI: Updates Department Tickets & Immutable Audit Trail
    end
```

### 3.4 Voice Knowledge Capture (Bonus Extension)
```mermaid
sequenceDiagram
    actor Officer as Field / Security Officer
    participant UI as Officer Voice Console
    participant API as FastAPI Evidence & Docs Agent
    participant DB as SQLite (captured_knowledge · audit_logs)

    Officer->>UI: Speaks "Note that NIC team scheduled TLS 1.3 upgrade tonight at 11 PM"
    UI->>API: POST /api/query (or live tool capture_field_knowledge)
    API->>DB: Structures & saves entry as KB-#id scoped to department tenant
    API->>DB: Logs VOICE_KB:CAPTURE in audit_logs
    API-->>UI: Spoken confirmation with KB-#id + updates Captured Field KB panel
    Note over Officer,DB: All authorized officers in the department can now query this field note by voice!
```

---

## 4. Google Cloud & Gemini Services Used (Where, Why & Benefits)

| Google Service / Model | Where Used in Codebase | Why Used | Enterprise & Hackathon Benefits |
| :--- | :--- | :--- | :--- |
| **Vertex AI — Gemini Live Native Audio** (`gemini-live-2.5-flash-native-audio`, `us-central1`) | [live_bridge.py](backend/app/live_bridge.py) (`/ws/live`), [useGeminiLive.ts](frontend/src/hooks/useGeminiLive.ts) | Direct speech-to-speech WebSocket streaming without cascading STT→LLM→TTS hops | Sub-second voice latency, natural turn-taking, mid-sentence **barge-in interruptions**, and live MCP tool calling |
| **Vertex AI — Gemini 3 Flash** (`gemini-3-flash-preview`, `global`) | [agents.py](backend/app/agents.py) (`_gemini_answer`), [voice.py](backend/app/voice.py) | Fast, grounded multi-source reasoning & multimodal voice transcription across Indic languages | High-accuracy **English, Hinglish, Hindi & Marathi** synthesis over English policies at **₹0.12 / query** |
| **Gemini Explicit System Instructions** (`GenerateContentConfig` & `LiveConnectConfig`) | [system_instructions.py](backend/app/system_instructions.py), [agents.py](backend/app/agents.py), [live_bridge.py](backend/app/live_bridge.py) | Enforces sovereign government persona, citations, read-back confirmation, and tenant boundaries at model level | Prevents hallucination, guarantees concise 2–4 sentence spoken cadence, and reinforces Zero-Trust RBAC |
| **Google Cloud Speech-to-Text & Text-to-Speech APIs** | [voice.py](backend/app/voice.py) (`/api/voice/stt`, `/api/voice/tts`) | Enterprise Indian-accent speech recognition & natural Indian voices (`en-IN`, `hi-IN`, `mr-IN`) | Reliable voice input/output fallback for noisy field environments and Speak/Stop mode |
| **Google Cloud Run** (`asia-south1`, Mumbai) | [deploy-gcp.sh](deploy/deploy-gcp.sh) (`--timeout=3600`, `--session-affinity`) | Serverless container hosting for FastAPI orchestrator, WebSockets, and Next.js console | Indian data residency, scale-to-zero cost efficiency (**₹2,500–₹7,500/mo**), and zero server ops |
| **Google Cloud Build & Artifact Registry** | [deploy-gcp.sh](deploy/deploy-gcp.sh) (`gcloud run deploy --source`) | Automated container builds directly from source into private GCP registries | Reproducible CI/CD builds with zero manual Docker image pushing |
| **Google Cloud IAM & ADC** | [docker-compose.yml](docker-compose.yml), [agents.py](backend/app/agents.py) | Keyless Workload Identity / Application Default Credentials for Vertex AI | **Zero hardcoded API keys** in production; draws seamlessly from GCP billing credits (`stable-ring-515218-r3`) |

---

## 5. Key Enterprise Capabilities

- **Photorealistic Human Voice Avatar (`Your Auditor Friend`):** Centered hero officer portrait with live state rings (`idle`, `listening`, `thinking`, `speaking`, `interrupted`), 11-bar acoustic equalizer, and per-turn latency badge (`ms`).
- **Dual Voice Modes:**
  - **Speak / Stop Mode:** Controlled voice recording with Gemini Audio STT + Indian Neural TTS (`edge-tts` / Cloud TTS) — never triggers unsolicited answers.
  - **Gemini Live Native Audio (`/ws/live`):** Real-time 16kHz PCM streaming to Vertex AI `gemini-live-2.5-flash-native-audio` with 7 live MCP tools and instant **Interrupt (Barge-In)** support.
- **Full Multilingual UI & Cross-Language Retrieval:** Language dropdown (`English`, `हिन्दी`, `मराठी`) translates both the **Login Page** and **Officer Console**, while Gemini synthesizes English audit/policy records into the officer's spoken language (including code-switched **Hinglish**).
- **Zero-Trust RBAC & 3-Department Tenant Isolation:**
  - Officers are authenticated via `POST /api/auth/login` (Bearer token) and locked server-side to their department's live SQLite records.
  - Asking about another department (by department name, portal keyword, Finding ID, or Audit ID) is politely denied and logged as `TENANT_DENIED`.
  - **System Admin (`admin`)** has global access across all 3 departments and exclusive access to the **RBAC User Admin** panel (`403 Forbidden` for all non-admins).
- **Officer Approval Gate (Human-in-the-Loop):** Ticket creation pauses for explicit CISO, Department Head, or Admin approval, minting a one-time `HITL-*` token and persisting newly created tickets to SQLite.
- **Voice Knowledge Capture (Bonus):** Spoken field updates (*"Note that NIC team scheduled TLS 1.3 upgrade tonight at 11 PM"*) are indexed into `captured_knowledge` (`KB-#id`) and immediately searchable by authorized ministry staff.
- **Live AI & GCP Cost Summary ([CostSummaryCard.tsx](frontend/src/components/CostSummaryCard.tsx)):** Real-time SQLite-persisted cost telemetry table in the Left Sidebar metering actual **Questions Answered**, **Avg AI Cost / Question** (Vertex AI Gemini `usage_metadata` at `$1 = ₹93`), **Avg GCP Services / Question** (Cloud Run compute + Cloud TTS Chirp 3 HD), **Total GCP + AI Cost (`₹ INR` & `$ USD`)**, **Tokens Used Overall (In/Out)**, and **Avg Tokens / Session**.

---

## 6. Test Accounts (RBAC & Government of India Ministry Isolation)

| Username | Password | Role | Ministry Access | Can Approve Tickets? | RBAC Admin Panel? |
| :--- | :--- | :--- | :--- | :---: | :---: |
| `admin` | `admin@123` | **Admin** | **ALL Ministries** (`MEITY`, `MOHFW`, `MORTH`) | Yes | **Yes (Admin Only)** |
| `ciso_meity` | `ciso@123` | CISO | `MEITY` (Electronics & IT) | Yes | No |
| `officer_meity` | `officer@123` | IT Officer | `MEITY` (Electronics & IT) | No (Propose Only) | No |
| `head_meity` | `head@123` | Department Head | `MEITY` (Electronics & IT) | Yes | No |
| `auditor_meity` | `audit@123` | Auditor | `MEITY` (Read-Only) | No | No |
| `ciso_mohfw` | `health@123` | CISO | `MOHFW` (Health & e-Hospital) | Yes | No |
| `ciso_morth` | `trans@123` | CISO | `MORTH` (Road Transport & Highways) | Yes | No |

---

## 7. API & WebSocket Reference

| Method & Path | Auth / Scope | Purpose |
| :--- | :--- | :--- |
| `POST /api/auth/login` | Public | Authenticate RBAC user and issue Bearer session token |
| `GET /api/auth/me` | Bearer Token | Validate active session and return user + tenant metadata |
| `GET /api/admin/users` | **Admin Only (403)** | List all RBAC users and departments |
| `POST /api/admin/users` | **Admin Only (403)** | Create new officer account in SQLite |
| `PATCH /api/admin/users/{id}` | **Admin Only (403)** | Update officer role, department scope, or active status |
| `DELETE /api/admin/users/{id}` | **Admin Only (403)** | Delete non-admin user and revoke sessions |
| `GET /api/dashboard` | Bearer / Tenant | Fetch live SQLite audits, approvals, tickets, logs, captured KB |
| `POST /api/query` | Bearer / Tenant | Run grounded multi-agent query with System Instructions & latency |
| `WS /ws/live` | Token / Tenant | Bidirectional Gemini Live Native Audio + 7 live MCP tools |
| `POST /api/approvals/{id}/approve` | CISO / Dept Head / Admin | Execute HITL-approved ServiceNow/Jira ticket creation |
| `GET / POST /api/knowledge` | Bearer / Tenant | List or capture field observations into Department Knowledge Base |
| `GET /api/metrics` | Bearer / Tenant | Live ROI metrics (latency, time saved, cost/query, Cloud Run cost) |
| `POST /api/voice/stt` & `/tts` | Public | Gemini Audio STT & Neural Indian Voice TTS (`EN/HI/MR`) |
| `GET /api/health` | Public | Service health, Vertex AI models, and 5 MCP connector statuses |

---

## 8. Local Deployment with Docker (Recommended)

### Prerequisites
1. Docker Desktop installed and running.
2. Google Cloud Application Default Credentials configured locally (so Vertex AI uses your GCP credits):
   ```powershell
   gcloud auth application-default login
   ```
3. Verify `backend/.env` has your GCP project configured (`VERTEX_PROJECT=stable-ring-515218-r3`, `USE_VERTEX_AI=true`).

### Start All 7 Microservices Locally
```powershell
cd C:\Users\sachi\google-startup\MyVoice-MyCyberSecurity
docker compose up --build
```

- **Officer Voice Console (Web + Mobile View):** `http://localhost:3001`
- **Backend API & Interactive Swagger Docs:** `http://localhost:8090/docs`
- **Gemini Live Audio WebSocket:** `ws://localhost:8090/ws/live`
- **5 Independent MCP Microservices:** Ports `8101` – `8105`

---

## 9. Live Google Cloud Run Deployment (`asia-south1`, Mumbai)

Deployed as standalone Cloud Run services on Google Cloud (`stable-ring-515218-r3`, Mumbai `asia-south1`) with `--max-instances=2`, `--concurrency=40`, mandatory `X-API-Key`, strict CORS, and Vertex AI Workload Identity:

- **Web Voice Console (`myvoice-frontend`):** https://myvoice-frontend-xwf5yfdaoq-el.a.run.app
- **Backend API & Swagger Docs (`myvoice-backend`):** https://myvoice-backend-xwf5yfdaoq-el.a.run.app/docs
- **Health & Live Security Guardrails:** https://myvoice-backend-xwf5yfdaoq-el.a.run.app/api/health

Re-deploy anytime using the hardened PowerShell script [`deploy/deploy-gcp.ps1`](deploy/deploy-gcp.ps1):

```powershell
.\deploy\deploy-gcp.ps1 -ProjectId "stable-ring-515218-r3" -Region "asia-south1"
```

---

## 10. Quality Assurance & Enterprise Sign-Off

See [`docs/GSTACK_ENTERPRISE_REVIEW.md`](docs/GSTACK_ENTERPRISE_REVIEW.md) for the complete CEO, Product Owner, Designer, CTO, CISO, Cloud Architect, and QA Lead readiness review.

```bash
# Run full backend QA suite (10 automated tests)
cd backend
pytest -v

# Run frontend TypeScript, ESLint, and production build checks
cd frontend
npx tsc --noEmit && npm run lint && npm run build
```

---

## 11. Repository Structure

```text
MyVoice-MyCyberSecurity/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI Orchestrator, RBAC Auth, Admin APIs, /ws/live
│   │   ├── security.py              # DDoS Rate Limiters, X-API-Key, Cost Quotas, WS Cap, Strict CORS
│   │   ├── agents.py                # Multi-Agent Supervisor, Cross-Tenant Guardrail, DB Grounding
│   │   ├── live_bridge.py           # Vertex AI Gemini Live Native Audio WebSocket Bridge
│   │   ├── system_instructions.py   # Centralized Enterprise System Instructions
│   │   ├── db.py                    # SQLite Audit DB, Users/Sessions, HITL Approvals, Field KB
│   │   ├── mcp_client.py            # 5-MCP HTTP Mesh + In-Process Parity Client
│   │   └── voice.py                 # 4-Tier Indian Voice Engine (Chirp 3 HD / Gemini TTS / edge-tts)
│   └── tests/test_api.py            # 10-Test Automated Security, RBAC & Multi-Dept Suite
├── mcp-services/                    # 5 Independent MCP Microservices (Ports 8101–8105)
├── frontend/
│   ├── public/kavach-avatar.jpg     # Photorealistic Human Officer Portrait
│   └── src/
│       ├── app/page.tsx             # Officer Voice Console (Desktop + Mobile)
│       ├── components/              # VoiceAvatar, LoginView, AdminRbacPanel, RoiMetricsBar, CostSummaryCard
│       ├── hooks/useGeminiLive.ts   # 16kHz PCM Capture + 24kHz Playback + Barge-In Hook
│       └── lib/                     # i18n.ts (EN / HI / MR) & apiHeaders.ts (X-API-Key + Bearer)
├── deploy/deploy-gcp.ps1            # Hardened Cloud Run Deploy (--max-instances=2, X-API-Key, CORS)
├── docs/GSTACK_ENTERPRISE_REVIEW.md # Multi-Role gstack Enterprise Readiness Sign-Off
└── docker-compose.yml               # 7-Container Local Mesh with Healthchecks
```
