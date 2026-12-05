"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  Activity,
  BookOpen,
  CheckCircle2,
  ClipboardList,
  FileText,
  Globe,
  Hand,
  Lock,
  LogOut,
  Mic,
  MicOff,
  Monitor,
  PhoneCall,
  PhoneOff,
  Send,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Smartphone,
  Sparkles,
  Ticket,
  Users,
  Volume2,
  VolumeX,
  XCircle,
  Zap,
} from "lucide-react";
import { buildApiHeaders } from "@/lib/apiHeaders";
import { I18N, type Lang } from "@/lib/i18n";
import { VoiceAvatar, type AvatarState } from "@/components/VoiceAvatar";
import { RoiMetricsBar, type RoiMetricsData } from "@/components/RoiMetricsBar";
import { CostSummaryCard } from "@/components/CostSummaryCard";
import { LoginView, type AuthUser } from "@/components/LoginView";
import { AdminRbacPanel } from "@/components/AdminRbacPanel";
import { useGeminiLive } from "@/hooks/useGeminiLive";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8090";

interface Connector {
  id: string;
  label: string;
  access_mode: string;
  healthy: boolean;
  mode: string;
  tools: string[];
}

interface AuditRecord {
  audit_id: string;
  tenant_id?: string;
  system: string;
  standard: string;
  status: string;
  open_ncs: number;
  critical_ncs: number;
  lead_auditor: string;
  audit_date: string;
}

interface KPI {
  label: string;
  value: string;
  tone: "red" | "amber" | "blue" | "green";
}

interface AgentStep {
  agent: string;
  status: string;
  detail: string;
}

interface Citation {
  code: string;
  detail: string;
}

interface ApprovalItem {
  id: number;
  created_at: string;
  tenant_id: string;
  requested_by: string;
  requested_role: string;
  action_title: string;
  action_summary: string;
  status: string;
  decided_by?: string;
}

interface AuditLogItem {
  id: number;
  timestamp: string;
  tenant_id: string;
  user_name: string;
  user_role: string;
  action_type: string;
  query_text: string;
  status: string;
}

interface TicketItem {
  ticket_id: string;
  finding_id: string;
  title: string;
  priority: string;
  assignee: string;
  status: string;
  approved_by: string;
}

interface KnowledgeItem {
  id: number;
  created_at: string;
  author_name: string;
  author_role: string;
  category: string;
  title: string;
  note: string;
}

interface ChatTurn {
  id: number;
  query: string;
  spoken_answer: string;
  engine: string;
  latency_ms?: number;
  lang: Lang;
  kpis: KPI[];
  remediation_steps: string[];
  citations: Citation[];
  agent_trace: AgentStep[];
  mcp_calls: string[];
  approval_proposal?: ApprovalItem | null;
  data_preview?: Record<string, unknown>[];
}

interface DeptPrompt {
  text: string;
  tag: "Own Dept" | "All Depts" | "Hinglish" | "Action" | "KB Capture" | "Cross-Dept Deny Test";
}

const DEPT_PROMPTS: Record<string, DeptPrompt[]> = {
  ADMIN_ALL: [
    { text: "Give me a summary of all open critical findings across MeitY, MoHFW, and MoRTH.", tag: "All Depts" },
    { text: "DigiLocker API Gateway ka overdue critical NC-14 simple Hinglish mein samjhao.", tag: "Hinglish" },
    { text: "Explain NC-H04 on National e-Hospital Portal (MoHFW) and how to fix it.", tag: "All Depts" },
    { text: "What are the critical findings on NHAI Highway ANPR cameras (NC-T01) in MoRTH?", tag: "All Depts" },
    { text: "List all active SIEM alerts across MeitY, MoHFW, and MoRTH.", tag: "All Depts" },
    { text: "Note that Government of India CERT-In compliance review is scheduled for Friday 4 PM.", tag: "KB Capture" },
  ],
  MEITY: [
    { text: "Tell me all unresolved critical cybersecurity audit findings for MeitY.", tag: "Own Dept" },
    { text: "DigiLocker National API Gateway ka overdue critical NC-14 simple Hinglish mein samjhao.", tag: "Hinglish" },
    { text: "Who are the assigned CERT-In auditors and which MeitY portals can be audited?", tag: "Own Dept" },
    { text: "What active SIEM alerts do we have on DigiLocker and UMANG right now?", tag: "Own Dept" },
    { text: "Note that NIC NDC team scheduled TLS 1.3 upgrade for UMANG portal tonight at 11 PM.", tag: "KB Capture" },
    { text: "Create high-priority ServiceNow tickets for the 3 overdue MeitY findings.", tag: "Action" },
    { text: "Show me National e-Hospital findings (NC-H04) for Ministry of Health (MoHFW).", tag: "Cross-Dept Deny Test" },
  ],
  MOHFW: [
    { text: "Tell me all unresolved critical cybersecurity audit findings for Ministry of Health (MoHFW).", tag: "Own Dept" },
    { text: "Explain NC-H04 on National e-Hospital Portal in simple Hinglish and how to fix it.", tag: "Hinglish" },
    { text: "Show MoHFW compliance matrix across CERT-In, DPDP Health, and NCIIPC.", tag: "Own Dept" },
    { text: "What active SIEM alerts do we have for e-Hospital and ABDM Ayushman Exchange?", tag: "Own Dept" },
    { text: "Note that MoHFW National Health IT Cell enabled AES-256 KMS keys in staging.", tag: "KB Capture" },
    { text: "Create high-priority ServiceNow tickets for our overdue MoHFW findings.", tag: "Action" },
    { text: "Show me DigiLocker API findings and NC-14 for MeitY.", tag: "Cross-Dept Deny Test" },
  ],
  MORTH: [
    { text: "Tell me all unresolved critical cybersecurity audit findings for Ministry of Road Transport (MoRTH).", tag: "Own Dept" },
    { text: "NHAI Highway ANPR camera wala critical NC-T01 simple Hinglish mein samjhao.", tag: "Hinglish" },
    { text: "What active SIEM alerts do we have on ANPR cameras and Parivahan e-Challan?", tag: "Own Dept" },
    { text: "Who are the assigned auditors for Parivahan Sewa and NETC FASTag?", tag: "Own Dept" },
    { text: "Note that NHAI Field Unit rotated passwords on 6 of 14 highway ANPR cameras.", tag: "KB Capture" },
    { text: "Create high-priority ServiceNow tickets for our overdue MoRTH findings.", tag: "Action" },
    { text: "Show me National e-Hospital findings (NC-H04) for MoHFW.", tag: "Cross-Dept Deny Test" },
  ],
};

const WELCOME_TEXT: Record<Lang, (fullName: string) => string> = {
  en: (name) =>
    `Welcome, ${name}! I am your Auditor Friend AI. How may I assist you today?`,
  hi: (name) =>
    `स्वागत है, ${name}! मैं आपका ऑडिटर फ्रेंड एआई हूँ। आज मैं आपकी किस प्रकार सहायता कर सकता हूँ?`,
  mr: (name) =>
    `स्वागत आहे, ${name}! मी तुमचा ऑडिटर फ्रेंड एआय आहे. आज मी तुम्हाला कशी मदत करू शकतो?`,
};

const TABLE_COL_ORDER = [
  "id",
  "audit_id",
  "ticket_id",
  "alert_id",
  "entity_id",
  "standard",
  "system",
  "title",
  "name",
  "asset",
  "severity",
  "priority",
  "status",
  "compliance_pct",
  "passed",
  "failed",
  "days_open",
  "open_ncs",
  "policy_clause",
  "owner",
  "assignee",
  "lead_auditor",
  "summary",
  "note",
];

function formatColLabel(key: string): string {
  return key
    .replace(/_/g, " ")
    .replace(/\bpct\b/i, "%")
    .replace(/\bncs\b/i, "NCs")
    .replace(/\bid\b/i, "ID")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

function getTableColumns(rows: Record<string, unknown>[]): string[] {
  if (!rows.length) return [];
  const sample = rows[0];
  const hidden = new Set(["fix_steps", "plain_en", "overdue_30d", "internet_facing", "approval_token", "tenant_id"]);
  const keys = Object.keys(sample).filter(
    (k) => !hidden.has(k) && (typeof sample[k] !== "object" || sample[k] === null)
  );
  keys.sort((a, b) => {
    const ia = TABLE_COL_ORDER.indexOf(a);
    const ib = TABLE_COL_ORDER.indexOf(b);
    return (ia === -1 ? 999 : ia) - (ib === -1 ? 999 : ib);
  });
  return keys.slice(0, 6);
}

export default function OfficerVoiceConsole() {
  const [token, setToken] = useState<string | null>(null);
  const [authUser, setAuthUser] = useState<AuthUser | null>(null);
  const [authChecked, setAuthChecked] = useState(false);
  const [activeTab, setActiveTab] = useState<"console" | "admin">("console");
  const [lang, setLang] = useState<Lang>("en");
  const [viewMode, setViewMode] = useState<"desktop" | "mobile">("desktop");
  const [ttsEnabled, setTtsEnabled] = useState(true);
  const [geminiActive, setGeminiActive] = useState(false);
  const [textModelName, setTextModelName] = useState("gemini-3-flash-preview");
  const [liveModelName, setLiveModelName] = useState("gemini-live-2.5-flash-native-audio");
  const [connectors, setConnectors] = useState<Connector[]>([]);
  const [audits, setAudits] = useState<AuditRecord[]>([]);
  const [approvals, setApprovals] = useState<ApprovalItem[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLogItem[]>([]);
  const [tickets, setTickets] = useState<TicketItem[]>([]);
  const [knowledgeItems, setKnowledgeItems] = useState<KnowledgeItem[]>([]);
  const [metrics, setMetrics] = useState<RoiMetricsData | null>(null);
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [inputText, setInputText] = useState("");
  const [loading, setLoading] = useState(false);
  const [listening, setListening] = useState(false);
  const [speakingRest, setSpeakingRest] = useState(false);
  const [interruptedRest, setInterruptedRest] = useState(false);
  const [statusBanner, setStatusBanner] = useState<string | null>(null);
  const [welcomeCaption, setWelcomeCaption] = useState<string>("");
  const welcomedUserRef = useRef<string | null>(null);

  const recognitionRef = useRef<unknown>(null);
  const mediaRecRef = useRef<MediaRecorder | null>(null);
  const audioElRef = useRef<HTMLAudioElement | null>(null);

  const dict = I18N[lang];

  // Restore saved RBAC session on load
  useEffect(() => {
    const saved = typeof window !== "undefined" ? localStorage.getItem("mv_auth_token") : null;
    if (!saved) {
      setAuthChecked(true);
      return;
    }
    fetch(`${API_BASE}/api/auth/me`, {
      headers: buildApiHeaders({ token: saved }),
    })
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (d?.user) {
          setToken(saved);
          setAuthUser(d.user);
        } else {
          localStorage.removeItem("mv_auth_token");
        }
      })
      .catch(() => {})
      .finally(() => setAuthChecked(true));
  }, []);

  const handleLoggedIn = (newToken: string, user: AuthUser) => {
    localStorage.setItem("mv_auth_token", newToken);
    setToken(newToken);
    setAuthUser(user);
    setActiveTab("console");
    setTurns([]);
    setStatusBanner(null);
  };

  const stopRestSpeech = useCallback(() => {
    if (audioElRef.current) {
      audioElRef.current.pause();
      audioElRef.current = null;
    }
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    setSpeakingRest(false);
  }, []);

  const stopListening = useCallback(() => {
    if (recognitionRef.current) {
      try {
        (recognitionRef.current as { stop: () => void }).stop();
      } catch {
        /* ignore */
      }
      recognitionRef.current = null;
    }
    if (mediaRecRef.current && mediaRecRef.current.state !== "inactive") {
      try {
        mediaRecRef.current.stop();
      } catch {
        /* ignore */
      }
    }
    setListening(false);
  }, []);

  const handleLogout = () => {
    stopListening();
    stopRestSpeech();
    localStorage.removeItem("mv_auth_token");
    setToken(null);
    setAuthUser(null);
    setTurns([]);
    setActiveTab("console");
  };

  const loadDashboard = useCallback(async (user: AuthUser, authToken: string) => {
    try {
      const headers = buildApiHeaders({ token: authToken });
      const [hRes, cRes, dRes, mRes] = await Promise.all([
        fetch(`${API_BASE}/api/health`),
        fetch(`${API_BASE}/api/connectors`, { headers }),
        fetch(`${API_BASE}/api/dashboard`, { headers }),
        fetch(`${API_BASE}/api/metrics`, { headers }),
      ]);
      if (hRes.ok) {
        const h = await hRes.json();
        setGeminiActive(Boolean(h.gemini_configured));
        if (h.text_model) setTextModelName(h.text_model);
        if (h.live_audio_model) setLiveModelName(h.live_audio_model);
      }
      if (cRes.ok) setConnectors((await cRes.json()).connectors || []);
      if (dRes.ok) {
        const d = await dRes.json();
        setAudits(d.audits || []);
        setApprovals(d.approvals || []);
        setAuditLogs(d.audit_logs || []);
        setTickets(d.tickets || []);
        setKnowledgeItems(d.captured_knowledge || []);
      }
      if (mRes.ok) setMetrics(await mRes.json());
    } catch {
      /* backend starting */
    }
  }, []);

  useEffect(() => {
    if (authUser && token) {
      loadDashboard(authUser, token);
    }
  }, [authUser, token, loadDashboard]);

  const live = useGeminiLive({
    apiBase: API_BASE,
    tenantId: authUser?.tenant_id || "MEITY",
    userName: authUser?.name || "Officer",
    userRole: authUser?.role || "CISO",
    lang,
    token: token || undefined,
    onToolCompleted: () => {
      if (authUser && token) loadDashboard(authUser, token);
    },
  });

  const handleInterrupt = useCallback(() => {
    if (live.connected) {
      live.interrupt();
    } else {
      stopRestSpeech();
      setInterruptedRest(true);
      setTimeout(() => setInterruptedRest(false), 800);
    }
  }, [live, stopRestSpeech]);

  const speakTokenRef = useRef<number>(0);

  const speakText = useCallback(
    async (text: string, spokenLang: Lang) => {
      if (!ttsEnabled || typeof window === "undefined") return;
      const myToken = ++speakTokenRef.current;
      stopRestSpeech();
      setSpeakingRest(true);
      try {
        const res = await fetch(`${API_BASE}/api/voice/tts`, {
          method: "POST",
          headers: buildApiHeaders({ json: true }),
          body: JSON.stringify({ text, lang: spokenLang }),
        });
        if (myToken !== speakTokenRef.current) return;
        if (res.ok) {
          const d = await res.json();
          if (myToken !== speakTokenRef.current) return;
          if (d.audio_base64) {
            const mime = d.mime_type || "audio/mpeg";
            const audio = new Audio(`data:${mime};base64,${d.audio_base64}`);
            audio.playbackRate = 1.0;
            audioElRef.current = audio;
            audio.onended = () => setSpeakingRest(false);
            audio.onerror = () => setSpeakingRest(false);
            await audio.play().catch(() => setSpeakingRest(false));
            return;
          }
        }
      } catch {
        /* fallback to Web Speech API */
      }
      if (myToken !== speakTokenRef.current) return;
      if ("speechSynthesis" in window) {
        window.speechSynthesis.cancel();
        const u = new SpeechSynthesisUtterance(text);
        const targetLocale = spokenLang === "hi" ? "hi-IN" : spokenLang === "mr" ? "mr-IN" : "en-IN";
        u.lang = targetLocale;
        const voices = window.speechSynthesis.getVoices();
        const indianVoice =
          voices.find((v) => v.lang.toLowerCase() === targetLocale.toLowerCase()) ||
          voices.find((v) => v.lang.toLowerCase().startsWith(spokenLang) && v.lang.toLowerCase().includes("in")) ||
          voices.find((v) => /india|prabhat|neerja|madhur|manohar|heera|ravi/i.test(v.name));
        if (indianVoice) u.voice = indianVoice;
        u.rate = 0.96;
        u.onend = () => setSpeakingRest(false);
        u.onerror = () => setSpeakingRest(false);
        window.speechSynthesis.speak(u);
      } else {
        setSpeakingRest(false);
      }
    },
    [stopRestSpeech, ttsEnabled]
  );

  // One-time Welcome Message on login (speaks user's FULL name — never pronounces role in brackets)
  useEffect(() => {
    if (!authUser) {
      welcomedUserRef.current = null;
      setWelcomeCaption("");
      return;
    }
    const cleanFullName = authUser.name.replace(/\s*\([^)]*\)/g, "").trim();
    const msg = WELCOME_TEXT[lang](cleanFullName);
    setWelcomeCaption(msg);
    const welcomeKey = `${authUser.username}:${lang}`;
    if (welcomedUserRef.current !== welcomeKey && turns.length === 0) {
      welcomedUserRef.current = welcomeKey;
      speakText(msg, lang);
    }
  }, [authUser, lang, speakText, turns.length]);

  const submitQuery = useCallback(
    async (qText: string, overrideLang?: Lang) => {
      if (!authUser || !token) return;
      const cleaned = qText.trim();
      if (!cleaned || cleaned.length < 2 || loading) return;
      const useLang = overrideLang || lang;
      stopRestSpeech();
      setLoading(true);
      setInputText("");
      setStatusBanner(null);

      try {
        const historyPayload = turns
          .slice(0, 4)
          .reverse()
          .map((t) => ({ query: t.query, answer: t.spoken_answer }));

        const res = await fetch(`${API_BASE}/api/query`, {
          method: "POST",
          headers: buildApiHeaders({ token, json: true }),
          body: JSON.stringify({
            query: cleaned,
            tenant_id: authUser.tenant_id,
            user_name: authUser.name,
            user_role: authUser.role,
            lang: useLang,
            history: historyPayload,
          }),
        });
        const data = await res.json();
        const respLang: Lang =
          data.detected_lang === "hi" || data.detected_lang === "mr" || data.detected_lang === "en"
            ? data.detected_lang
            : useLang;
        const turn: ChatTurn = {
          id: data.query_id || Date.now(),
          query: cleaned,
          spoken_answer: data.spoken_answer || "No response.",
          engine: data.engine || "deterministic-grounded",
          latency_ms: data.latency_ms,
          lang: respLang,
          kpis: data.kpis || [],
          remediation_steps: data.remediation_steps || [],
          citations: data.citations || [],
          agent_trace: data.agent_trace || [],
          mcp_calls: data.mcp_calls || [],
          approval_proposal: data.approval_proposal || null,
          data_preview: Array.isArray(data.data_preview) ? data.data_preview : [],
        };
        setTurns((prev) => [turn, ...prev]);
        speakText(turn.spoken_answer, respLang);
        await loadDashboard(authUser, token);
      } catch {
        setStatusBanner("Could not reach backend orchestrator at " + API_BASE);
      } finally {
        setLoading(false);
      }
    },
    [authUser, lang, loadDashboard, loading, speakText, stopRestSpeech, token, turns]
  );

  // Explicit Speak / Stop microphone toggle (NEVER triggers unsolicited answers!)
  const toggleMic = async () => {
    if (typeof window === "undefined") return;
    if (speakingRest) handleInterrupt();
    if (listening) {
      stopListening();
      return;
    }

    if (geminiActive && navigator.mediaDevices?.getUserMedia && typeof MediaRecorder !== "undefined") {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
        });
        const chunks: BlobPart[] = [];
        const mr = new MediaRecorder(stream);
        mr.ondataavailable = (ev) => {
          if (ev.data.size > 0) chunks.push(ev.data);
        };
        mr.onstop = async () => {
          stream.getTracks().forEach((tr) => tr.stop());
          setListening(false);
          const blob = new Blob(chunks, { type: mr.mimeType || "audio/webm" });
          if (blob.size < 800) {
            setStatusBanner(null);
            return;
          }
          setStatusBanner("Transcribing your voice…");
          try {
            const fd = new FormData();
            fd.append("audio", blob, "voice.webm");
            fd.append("lang", lang);
            const r = await fetch(`${API_BASE}/api/voice/stt`, { method: "POST", headers: buildApiHeaders({ token }), body: fd });
            const d = await r.json();
            setStatusBanner(null);
            const cleanTx = (d.transcript || "").trim();
            if (cleanTx.length >= 2) {
              submitQuery(cleanTx, lang);
            } else {
              setStatusBanner("No clear speech detected — click Speak to try again or type your question.");
            }
          } catch {
            setStatusBanner("Audio transcription failed — please try again.");
          }
        };
        mediaRecRef.current = mr;
        setListening(true);
        setStatusBanner("Recording your question… Click Stop when finished speaking.");
        mr.start();
        return;
      } catch {
        /* fall through to browser SpeechRecognition */
      }
    }

    const SpeechRec =
      (window as unknown as Record<string, unknown>).SpeechRecognition ||
      (window as unknown as Record<string, unknown>).webkitSpeechRecognition;
    if (!SpeechRec) {
      setStatusBanner("Browser Speech Recognition unavailable — use Live Audio, quick prompts, or type below.");
      return;
    }
    const rec = new (SpeechRec as new () => {
      lang: string;
      interimResults: boolean;
      onresult: (ev: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void;
      onerror: () => void;
      onend: () => void;
      start: () => void;
      stop: () => void;
    })();
    rec.lang = lang === "hi" ? "hi-IN" : lang === "mr" ? "mr-IN" : "en-IN";
    rec.interimResults = false;
    rec.onresult = (ev) => {
      const transcript = (ev.results[0]?.[0]?.transcript || "").trim();
      setListening(false);
      if (transcript.length >= 2) submitQuery(transcript, lang);
    };
    rec.onerror = () => setListening(false);
    rec.onend = () => setListening(false);
    recognitionRef.current = rec;
    setListening(true);
    setStatusBanner("Listening… Speak your question clearly.");
    rec.start();
  };

  const handleApproval = async (approvalId: number, action: "approve" | "reject") => {
    if (!authUser || !token) return;
    setStatusBanner(null);
    try {
      const res = await fetch(`${API_BASE}/api/approvals/${approvalId}/${action}`, {
        method: "POST",
        headers: buildApiHeaders({ token, json: true }),
        body: JSON.stringify({
          decided_by: authUser.name,
          decided_role: authUser.role,
          tenant_id: authUser.tenant_id,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        setStatusBanner(data.detail || "Action denied by RBAC policy.");
        return;
      }
      setStatusBanner(
        action === "approve"
          ? `Approval #${approvalId} executed — ${data.created_tickets?.length ?? 0} live ServiceNow/Jira ticket(s) created & saved to SQLite DB.`
          : `Approval #${approvalId} rejected and logged.`
      );
      await loadDashboard(authUser, token);
    } catch {
      setStatusBanner("Failed to process approval.");
    }
  };

  if (!authChecked) {
    return (
      <div className="min-h-screen bg-slate-100 flex items-center justify-center text-sm font-semibold text-slate-600">
        Verifying RBAC session…
      </div>
    );
  }

  if (!authUser || !token) {
    return <LoginView apiBase={API_BASE} lang={lang} setLang={setLang} onLoggedIn={handleLoggedIn} />;
  }

  const isAdmin = authUser.is_admin || authUser.role === "Admin";
  const latestTurn = turns[0];
  const pendingApproval = approvals.find((a) => a.status === "pending");
  const deptPrompts: DeptPrompt[] =
    lang === "hi" || lang === "mr"
      ? dict.quickPrompts.map((text, idx) => ({
          text,
          tag: idx === 4 ? "KB Capture" : idx === 5 ? "Action" : "Own Dept",
        }))
      : isAdmin
      ? DEPT_PROMPTS.ADMIN_ALL
      : DEPT_PROMPTS[authUser.tenant_id] || DEPT_PROMPTS.MEITY;

  const effectiveAvatarState: AvatarState = live.connected
    ? live.avatarState
    : interruptedRest
    ? "interrupted"
    : speakingRest
    ? "speaking"
    : loading
    ? "thinking"
    : listening
    ? "listening"
    : "idle";

  const activeLatencyMs = live.connected ? live.liveLatencyMs : latestTurn?.latency_ms ?? null;

  const activeModelLabel = live.connected
    ? `Vertex AI Live · ${live.liveModel}`
    : geminiActive
    ? `Vertex AI · ${textModelName} · Live SQLite Audit DB`
    : "Grounded SQLite Audit Engine";

  return (
    <div className="min-h-screen flex flex-col bg-slate-100">
      {/* Top Civic Navy Header (30% larger, language dropdown, Admin-only RBAC tab) */}
      <header className="bg-navy-900 text-white px-6 py-5 flex flex-wrap items-center justify-between gap-4 shadow-lg border-b border-sky-500/25">
        <div className="flex items-center gap-3.5">
          <span className="h-3.5 w-3.5 rounded-full bg-emerald-400 animate-pulse shrink-0" />
          <div>
            <h1 className="text-xl font-extrabold tracking-tight leading-snug">{dict.appTitle}</h1>
            <p className="text-xs text-sky-300 mt-0.5">{dict.appSubtitle}</p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5 text-xs">
          {/* Native Gemini Live Audio Toggle */}
          <button
            onClick={() => (live.connected ? live.disconnect() : live.connect())}
            disabled={live.connecting}
            className={`flex items-center gap-1.5 px-3.5 py-2 rounded-lg font-bold transition shadow-sm ${
              live.connected
                ? "bg-rose-600 hover:bg-rose-500 text-white"
                : "bg-emerald-600 hover:bg-emerald-500 text-white"
            }`}
          >
            {live.connected ? <PhoneOff className="w-4 h-4" /> : <PhoneCall className="w-4 h-4" />}
            <span>
              {live.connecting ? "Connecting Live…" : live.connected ? dict.stopLiveBtn : dict.startLiveBtn}
            </span>
          </button>

          {/* Admin-Only RBAC User Management Tab */}
          {isAdmin && (
            <button
              onClick={() => setActiveTab((t) => (t === "admin" ? "console" : "admin"))}
              className={`flex items-center gap-1.5 px-3.5 py-2 rounded-lg font-bold border transition ${
                activeTab === "admin"
                  ? "bg-amber-500 text-slate-950 border-amber-400"
                  : "bg-navy-800 hover:bg-navy-700 text-amber-300 border-amber-400/50"
              }`}
            >
              <Users className="w-4 h-4" />
              <span>{activeTab === "admin" ? "Back to Voice Console" : "RBAC User Admin"}</span>
            </button>
          )}

          {/* Language Dropdown */}
          <div className="flex items-center gap-1.5 bg-navy-800 border border-slate-600 rounded-lg px-2.5 py-2">
            <Globe className="w-4 h-4 text-sky-300 shrink-0" />
            <select
              aria-label="Select Language"
              value={lang}
              onChange={(e) => setLang(e.target.value as Lang)}
              className="bg-navy-800 text-white font-semibold focus:outline-none cursor-pointer"
            >
              <option value="en">English (India)</option>
              <option value="hi">हिन्दी (Hindi)</option>
              <option value="mr">मराठी (Marathi)</option>
            </select>
          </div>

          <button
            onClick={() => setTtsEnabled((v) => !v)}
            className="flex items-center gap-1.5 bg-navy-800 border border-slate-600 rounded-lg px-3 py-2 hover:bg-navy-700"
          >
            {ttsEnabled ? (
              <Volume2 className="w-4 h-4 text-emerald-400" />
            ) : (
              <VolumeX className="w-4 h-4 text-slate-400" />
            )}
            <span>{ttsEnabled ? dict.voiceOn : dict.muted}</span>
          </button>

          {activeTab === "console" && (
            <button
              onClick={() => setViewMode((m) => (m === "desktop" ? "mobile" : "desktop"))}
              className="flex items-center gap-1.5 bg-blue-600 hover:bg-blue-500 rounded-lg px-3 py-2 font-semibold"
            >
              {viewMode === "desktop" ? <Smartphone className="w-4 h-4" /> : <Monitor className="w-4 h-4" />}
              <span>{viewMode === "desktop" ? dict.mobileView : dict.desktopView}</span>
            </button>
          )}

          {/* Authenticated User Badge + Logout */}
          <div className="flex items-center gap-2 bg-navy-800/90 border border-sky-400/40 rounded-lg px-3 py-1.5">
            <div className="leading-tight">
              <div className="font-bold text-white">{authUser.name}</div>
              <div className="text-[10px] text-sky-300 font-semibold">
                {isAdmin ? "ALL DEPTS" : authUser.tenant_id} · {authUser.role}
              </div>
            </div>
            <button
              onClick={() => {
                if (live.connected) live.disconnect();
                handleLogout();
              }}
              className="p-1.5 rounded-md hover:bg-rose-600/80 text-slate-300 hover:text-white transition"
              title="Sign Out"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </header>

      {/* Live Business Impact, Latency & Unit Economics Bar */}
      <RoiMetricsBar metrics={metrics} latestLatencyMs={activeLatencyMs} />

      {/* Centered Status / Notification Banner */}
      {(statusBanner || live.liveError) && (
        <div className="relative bg-amber-50 border-b border-amber-200 px-10 py-2.5 text-xs font-semibold text-amber-900 flex items-center justify-center text-center">
          <span>{live.liveError || statusBanner}</span>
          <button
            onClick={() => setStatusBanner(null)}
            className="absolute right-5 text-amber-700 hover:text-amber-950 font-bold"
            aria-label="Dismiss notification"
          >
            ✕
          </button>
        </div>
      )}

      {/* ADMIN-ONLY RBAC USER MANAGEMENT VIEW */}
      {activeTab === "admin" && isAdmin ? (
        <AdminRbacPanel apiBase={API_BASE} token={token} />
      ) : viewMode === "mobile" ? (
        /* MOBILE FIELD COMPANION VIEW */
        <main className="flex-1 flex items-center justify-center p-6">
          <div className="w-[380px] min-h-[670px] border-[6px] border-slate-900 rounded-[36px] bg-white shadow-2xl overflow-hidden flex flex-col">
            <div className="bg-navy-900 text-white p-4 text-center">
              <div className="font-bold text-sm">{dict.mobileTitle}</div>
              <div className="text-[11px] text-sky-300">
                {authUser.name} · {isAdmin ? "ALL DEPTS" : authUser.tenant_id} ({authUser.role})
              </div>
            </div>
            <div className="p-3.5 flex-1 flex flex-col gap-3 bg-slate-50">
              <VoiceAvatar
                state={effectiveAvatarState}
                liveConnected={live.connected}
                modelLabel={live.connected ? liveModelName : textModelName}
                latencyMs={activeLatencyMs}
                compact
              />
              <div className="flex items-center justify-center gap-3">
                <button
                  onClick={toggleMic}
                  className={`w-16 h-16 rounded-full flex flex-col items-center justify-center text-white font-bold text-[11px] shadow-lg transition ${
                    listening
                      ? "bg-red-600 ring-4 ring-red-200 animate-pulse"
                      : "bg-gradient-to-br from-sky-400 via-blue-600 to-navy-900 ring-4 ring-blue-100"
                  }`}
                >
                  {listening ? <MicOff className="w-5 h-5 mb-0.5" /> : <Mic className="w-5 h-5 mb-0.5" />}
                  {listening ? dict.mobileStop : dict.mobileSpeak}
                </button>
                {(speakingRest || live.avatarState === "speaking") && (
                  <button
                    onClick={handleInterrupt}
                    className="px-3 py-2 rounded-xl bg-rose-600 text-white text-xs font-bold flex items-center gap-1 shadow"
                  >
                    <Hand className="w-3.5 h-3.5" /> {dict.interruptBtn}
                  </button>
                )}
              </div>
              <div className="space-y-2">
                {deptPrompts.slice(0, 4).map((p) => (
                  <button
                    key={p.text}
                    onClick={() => submitQuery(p.text, lang)}
                    className="w-full text-left bg-white border border-slate-200 hover:border-blue-400 rounded-xl px-3 py-2 text-xs font-medium text-slate-800 shadow-sm"
                  >
                    “{p.text}”
                  </button>
                ))}
              </div>
              {latestTurn && (
                <div className="mt-auto bg-white border border-blue-200 rounded-xl p-3 text-xs text-slate-800 shadow-sm">
                  <div className="flex items-center justify-between font-bold text-blue-700 mb-1">
                    <span>
                      {dict.voiceSummary} (#{latestTurn.id})
                    </span>
                    {latestTurn.latency_ms !== undefined && (
                      <span className="text-[10px] text-emerald-700">{latestTurn.latency_ms} ms</span>
                    )}
                  </div>
                  <p className="leading-relaxed">{latestTurn.spoken_answer}</p>
                </div>
              )}
            </div>
          </div>
        </main>
      ) : (
        /* DESKTOP 3-PANEL OFFICER VOICE CONSOLE */
        <main className="flex-1 grid grid-cols-1 lg:grid-cols-12 gap-4 p-4 max-w-[1600px] w-full mx-auto">
          {/* LEFT RAIL: Department Audits (Live SQLite DB) + 5 MCP Connectors + Captured Field KB */}
          <aside className="lg:col-span-3 space-y-4">
            <section className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
              <h2 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-3 flex items-center gap-1.5">
                <ClipboardList className="w-4 h-4 text-blue-600" />{" "}
                {isAdmin ? "ALL Departments Audits" : `${authUser.tenant_id} Audits`} ({audits.length})
              </h2>
              <div className="space-y-2 max-h-64 overflow-y-auto pr-0.5">
                {audits.map((a) => (
                  <div key={a.audit_id} className="bg-slate-50 border border-slate-200 rounded-lg px-3 py-2 text-xs">
                    <div className="flex items-center justify-between gap-1 font-bold text-slate-900">
                      <span>
                        {a.audit_id}
                        {isAdmin && a.tenant_id ? ` · ${a.tenant_id}` : ""}
                      </span>
                      <span
                        className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
                          a.status === "NON_COMPLY"
                            ? "bg-red-100 text-red-700"
                            : a.status === "COMPLY"
                            ? "bg-emerald-100 text-emerald-700"
                            : "bg-amber-100 text-amber-800"
                        }`}
                      >
                        {a.status}
                      </span>
                    </div>
                    <div className="font-semibold text-slate-700 mt-0.5">{a.system}</div>
                    <div className="text-[10px] text-slate-500 mt-0.5">
                      {a.open_ncs} open NCs · {a.lead_auditor}
                    </div>
                  </div>
                ))}
              </div>
            </section>

            <section className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
              <h2 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-3 flex items-center gap-1.5">
                <ShieldCheck className="w-4 h-4 text-blue-600" /> {dict.connectedSystems}
              </h2>
              <div className="space-y-2">
                {connectors.map((c) => (
                  <div
                    key={c.id}
                    className="flex items-center justify-between bg-slate-50 border border-slate-200/80 rounded-lg px-3 py-2 text-xs"
                  >
                    <div>
                      <div className="font-semibold text-slate-900">{c.label}</div>
                      <div className="text-[10px] text-slate-500">
                        {c.tools.length} tools · {c.mode}
                      </div>
                    </div>
                    <span
                      className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                        c.access_mode === "Approval-Gated"
                          ? "bg-amber-100 text-amber-800"
                          : "bg-emerald-100 text-emerald-800"
                      }`}
                    >
                      ● {c.access_mode === "Approval-Gated" ? "Gated" : "Read"}
                    </span>
                  </div>
                ))}
              </div>
            </section>

            <section className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
              <h2 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2 flex items-center gap-1.5">
                <BookOpen className="w-4 h-4 text-teal-600" /> {dict.capturedKbTitle} ({knowledgeItems.length})
              </h2>
              {knowledgeItems.length === 0 ? (
                <p className="text-xs text-slate-500">{dict.capturedKbEmpty}</p>
              ) : (
                <div className="space-y-1.5 max-h-36 overflow-y-auto text-[11px]">
                  {knowledgeItems.slice(0, 5).map((kb) => (
                    <div key={kb.id} className="bg-teal-50/70 border border-teal-200 rounded-lg px-2.5 py-1.5">
                      <div className="font-bold text-teal-900">
                        KB-#{kb.id} · {kb.title}
                      </div>
                      <div className="text-slate-700 line-clamp-2">{kb.note}</div>
                    </div>
                  ))}
                </div>
              )}
            </section>

            {/* Live AI & GCP Cost Summary (Real Metered Telemetry) */}
            <CostSummaryCard costSummary={metrics?.cost_summary ?? null} />
          </aside>

          {/* CENTER CONSOLE: BIG HUMAN AVATAR -> SPEAK/STOP + ASK BAR DIRECTLY BELOW -> PROMPTS -> RESPONSES */}
          <section className="lg:col-span-6 flex flex-col gap-3">
            {/* BIG Centered Human Avatar ("Your Auditor Friend") with Live Spoken Captions & Audit Citations */}
            <VoiceAvatar
              state={effectiveAvatarState}
              liveConnected={live.connected}
              modelLabel={activeModelLabel}
              latencyMs={activeLatencyMs}
              spokenText={live.connected ? live.outputTranscript : latestTurn?.spoken_answer || welcomeCaption}
              citations={live.connected ? live.liveCitations : latestTurn?.citations || []}
              subtitle={
                live.connected
                  ? live.inputTranscript || "Speak naturally — interrupt me mid-sentence anytime."
                  : `Signed in as ${authUser.name} · ${
                      isAdmin ? "Global Access to All Departments" : `Scoped strictly to ${authUser.tenant_id} Audit DB`
                    }`
              }
            />

            {/* SPEAK / STOP + ASK INPUT BAR DIRECTLY BELOW YOUR AUDITOR FRIEND */}
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (live.connected) {
                  live.sendTextTurn(inputText);
                  setInputText("");
                } else {
                  submitQuery(inputText, lang);
                }
              }}
              className="bg-navy-900 text-white rounded-xl p-3 flex items-center gap-2.5 shadow-lg border border-sky-500/30"
            >
              <button
                type="button"
                onClick={toggleMic}
                className={`px-3.5 py-2.5 rounded-lg text-xs font-bold flex items-center gap-1.5 transition shrink-0 ${
                  listening ? "bg-red-600 hover:bg-red-500 animate-pulse" : "bg-blue-600 hover:bg-blue-500"
                }`}
                title={listening ? "Stop Recording" : "Speak Your Question"}
              >
                {listening ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
                <span>{listening ? dict.mobileStop : dict.mobileSpeak}</span>
              </button>

              {(speakingRest || live.avatarState === "speaking") && (
                <button
                  type="button"
                  onClick={handleInterrupt}
                  className="bg-rose-600 hover:bg-rose-500 px-3 py-2.5 rounded-lg text-xs font-bold flex items-center gap-1 shrink-0"
                  title="Stop Speaking / Interrupt"
                >
                  <Hand className="w-3.5 h-3.5" />
                  <span className="hidden sm:inline">{dict.interruptBtn}</span>
                </button>
              )}

              <input
                type="text"
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
                placeholder={listening ? dict.listeningPlaceholder : dict.inputPlaceholder}
                className="flex-1 bg-navy-800 border border-slate-600 rounded-lg px-3.5 py-2.5 text-xs text-white placeholder-slate-400 focus:outline-none focus:border-sky-400"
              />

              <button
                type="submit"
                disabled={loading}
                className="bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 px-4 py-2.5 rounded-lg text-xs font-bold flex items-center gap-1.5 shrink-0"
              >
                <Send className="w-3.5 h-3.5" />
                <span>{loading ? dict.thinkingBtn : dict.askBtn}</span>
              </button>
            </form>

            {/* Live Gemini Audio Session Transcript, Multimodal Screen-Share & Agentic UI Table */}
            {live.connected && (
              <div className="bg-emerald-950 text-emerald-50 rounded-xl border border-emerald-500/40 p-3 text-xs space-y-2.5 shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-bold flex items-center gap-1.5 text-emerald-300">
                    <Sparkles className="w-3.5 h-3.5" /> Gemini Live Native Audio (Semantic VAD · Charon)
                    {live.liveTokens > 0 && (
                      <span className="text-[10px] bg-emerald-800/80 text-emerald-200 px-1.5 py-0.5 rounded">
                        {live.liveTokens} tokens
                      </span>
                    )}
                  </span>
                  <div className="flex items-center gap-1.5">
                    <button
                      onClick={live.sendScreenFrame}
                      className="bg-sky-600 hover:bg-sky-500 text-white px-2.5 py-1 rounded-md font-bold flex items-center gap-1 text-[11px]"
                      title="Share a live screen or document snapshot to Gemini Live Vision"
                    >
                      <Monitor className="w-3 h-3" /> Share Screen
                    </button>
                    <button
                      onClick={handleInterrupt}
                      className="bg-rose-600 hover:bg-rose-500 text-white px-2.5 py-1 rounded-md font-bold flex items-center gap-1 text-[11px]"
                    >
                      <Hand className="w-3 h-3" /> {dict.interruptBtn}
                    </button>
                  </div>
                </div>
                {live.inputTranscript && (
                  <div className="bg-emerald-900/60 rounded-lg px-2.5 py-1.5">
                    <strong className="text-emerald-300">Officer (Live):</strong> {live.inputTranscript}
                  </div>
                )}
                {live.outputTranscript && (
                  <div className="bg-navy-900/70 rounded-lg px-2.5 py-1.5">
                    <strong className="text-sky-300">Your Auditor Friend (Live):</strong> {live.outputTranscript}
                  </div>
                )}
                {live.toolEvents.length > 0 && (
                  <div className="flex flex-wrap gap-1.5">
                    {live.toolEvents.map((ev, idx) => (
                      <span
                        key={idx}
                        className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-sky-500/20 text-sky-200 border border-sky-400/30"
                      >
                        MCP: {ev.tool} ({ev.status})
                      </span>
                    ))}
                  </div>
                )}
                {live.liveTableRows.length > 0 && (() => {
                  const cols = getTableColumns(live.liveTableRows);
                  if (!cols.length) return null;
                  return (
                    <div className="rounded-lg bg-white text-slate-900 overflow-x-auto border border-emerald-400/40">
                      <div className="bg-slate-100 px-3 py-1.5 text-[10px] font-extrabold uppercase text-navy-900 border-b border-slate-200">
                        Live Agentic UI · {live.liveTableTitle}
                      </div>
                      <table className="w-full text-left border-collapse text-[11px]">
                        <thead>
                          <tr className="bg-slate-50 border-b border-slate-200 text-slate-600 text-[10px] uppercase">
                            {cols.map((c) => (
                              <th key={c} className="px-2.5 py-1.5 font-bold whitespace-nowrap">
                                {formatColLabel(c)}
                              </th>
                            ))}
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-200">
                          {live.liveTableRows.slice(0, 6).map((row, rIdx) => (
                            <tr key={rIdx}>
                              {cols.map((c) => (
                                <td key={c} className="px-2.5 py-1.5 align-top">
                                  {c === "compliance_pct"
                                    ? `${row[c]}%`
                                    : c === "days_open"
                                    ? `${row[c]}d`
                                    : String(row[c] ?? "—")}
                                </td>
                              ))}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  );
                })()}
              </div>
            )}

            {/* Department-Specific Test Prompts */}
            <div className="bg-white rounded-xl border border-slate-200 p-3 shadow-sm">
              <div className="text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-2">
                {dict.quickPromptsTitle} — {isAdmin ? "ALL DEPARTMENTS (Admin)" : `${authUser.tenant_id} (${authUser.role})`}
              </div>
              <div className="flex flex-wrap gap-1.5">
                {deptPrompts.map((p) => (
                  <button
                    key={p.text}
                    disabled={loading}
                    onClick={() => (live.connected ? live.sendTextTurn(p.text) : submitQuery(p.text, lang))}
                    className={`text-left text-xs rounded-lg px-2.5 py-1.5 font-medium border transition ${
                      p.tag === "Cross-Dept Deny Test"
                        ? "bg-rose-50 hover:bg-rose-100 border-rose-200 text-rose-800"
                        : "bg-slate-50 hover:bg-blue-50 border-slate-200 hover:border-blue-300 text-slate-700"
                    }`}
                  >
                    <span className="text-[10px] font-bold uppercase mr-1.5 opacity-75">[{p.tag}]</span>
                    {p.text}
                  </button>
                ))}
              </div>
            </div>

            {/* Conversation Feed */}
            <div className="flex-1 space-y-3 overflow-y-auto max-h-[480px] pr-1">
              {turns.length === 0 ? (
                <div className="bg-white rounded-xl border border-dashed border-slate-300 p-6 text-center text-slate-500">
                  <Shield className="w-8 h-8 mx-auto text-blue-600 mb-2" />
                  <h3 className="text-sm font-bold text-slate-800">{dict.readyTitle}</h3>
                  <p className="text-xs mt-1 max-w-md mx-auto">
                    Click <strong>Speak</strong> above to ask your question and click <strong>Stop</strong> when done, or pick any prompt above. All answers are fetched live from your SQLite Audit Database.
                  </p>
                </div>
              ) : (
                turns.map((t) => (
                  <div key={t.id} className="space-y-2.5 bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
                    <div className="bg-blue-50 border border-blue-200 rounded-lg px-3.5 py-2 text-xs text-blue-950">
                      <span className="font-bold">
                        {dict.officerLabel} ({authUser.role} · {isAdmin ? "ALL DEPTS" : authUser.tenant_id}):
                      </span>{" "}
                      “{t.query}”
                    </div>

                    <div className="text-sm text-slate-800 leading-relaxed">
                      <div className="flex flex-wrap items-center justify-between gap-2 mb-1">
                        <span className="text-xs font-bold text-navy-900 flex items-center gap-1.5">
                          <span>
                            Your Auditor Friend (Query #{t.id} · {t.engine})
                          </span>
                          {t.latency_ms !== undefined && (
                            <span className="inline-flex items-center gap-0.5 text-[10px] font-bold bg-emerald-50 text-emerald-700 border border-emerald-200 px-1.5 py-0.5 rounded">
                              <Zap className="w-2.5 h-2.5" /> {t.latency_ms} ms
                            </span>
                          )}
                        </span>
                        <div className="flex items-center gap-2">
                          {speakingRest && (
                            <button
                              onClick={handleInterrupt}
                              className="text-[11px] text-rose-600 hover:underline flex items-center gap-1 font-bold"
                            >
                              <Hand className="w-3 h-3" /> {dict.interruptBtn}
                            </button>
                          )}
                          <button
                            onClick={() => speakText(t.spoken_answer, t.lang)}
                            className="text-[11px] text-blue-600 hover:underline flex items-center gap-1 font-semibold"
                          >
                            <Volume2 className="w-3.5 h-3.5" /> {dict.replayVoice}
                          </button>
                        </div>
                      </div>
                      <p>{t.spoken_answer}</p>
                    </div>

                    {/* Structured Tabular View of Live Audit / Finding / SIEM / Matrix / Ticket Records */}
                    {t.data_preview && t.data_preview.length > 0 && (() => {
                      const cols = getTableColumns(t.data_preview);
                      if (!cols.length) return null;
                      return (
                        <div className="overflow-x-auto rounded-lg border border-slate-200">
                          <table className="w-full text-left border-collapse text-[11px]">
                            <thead>
                              <tr className="bg-slate-100 border-b border-slate-200 text-slate-600 uppercase text-[10px]">
                                {cols.map((col) => (
                                  <th key={col} className="px-2.5 py-2 font-bold whitespace-nowrap">
                                    {formatColLabel(col)}
                                  </th>
                                ))}
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-slate-200 bg-white">
                              {t.data_preview.slice(0, 8).map((row, rIdx) => (
                                <tr key={rIdx} className="hover:bg-slate-50">
                                  {cols.map((col) => (
                                    <td key={col} className="px-2.5 py-1.5 text-slate-700 align-top">
                                      {col === "compliance_pct"
                                        ? `${row[col]}%`
                                        : col === "days_open"
                                        ? `${row[col]}d`
                                        : String(row[col] ?? "—")}
                                    </td>
                                  ))}
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      );
                    })()}

                    {t.citations.length > 0 && (
                      <div className="bg-sky-50/70 border border-sky-200 rounded-lg p-2.5 text-xs">
                        <div className="font-bold text-navy-900 mb-1.5 flex items-center gap-1 text-[11px] uppercase tracking-wider">
                          <FileText className="w-3.5 h-3.5 text-blue-600" /> Audit Documents &amp; Policy References
                        </div>
                        <ul className="space-y-1 text-[11px] text-slate-700">
                          {t.citations.map((c, idx) => (
                            <li key={idx}>
                              <strong className="text-navy-900">{c.code}:</strong> {c.detail}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {t.kpis.length > 0 && (
                      <div className="grid grid-cols-3 gap-2.5">
                        {t.kpis.map((k) => (
                          <div key={k.label} className="rounded-lg border border-slate-200 bg-slate-50 p-2.5 text-center">
                            <div
                              className={`text-xl font-extrabold ${
                                k.tone === "red"
                                  ? "text-red-600"
                                  : k.tone === "amber"
                                  ? "text-amber-600"
                                  : k.tone === "green"
                                  ? "text-emerald-600"
                                  : "text-blue-700"
                              }`}
                            >
                              {k.value}
                            </div>
                            <div className="text-[11px] font-semibold text-slate-600">{k.label}</div>
                          </div>
                        ))}
                      </div>
                    )}

                    {t.remediation_steps.length > 0 && (
                      <div className="bg-emerald-50 border border-emerald-200 rounded-lg p-3 text-xs text-emerald-950">
                        <div className="font-bold text-emerald-800 mb-1">{dict.remediationTitle}</div>
                        <ol className="list-decimal ml-4 space-y-1">
                          {t.remediation_steps.map((step, i) => (
                            <li key={i}>{step}</li>
                          ))}
                        </ol>
                      </div>
                    )}

                    {t.agent_trace.length > 0 && (
                      <div className="bg-slate-50 border border-slate-200 rounded-lg p-2.5 text-[11px] text-slate-700">
                        <div className="font-bold text-slate-600 mb-1">{dict.agentTraceTitle}</div>
                        <div className="space-y-1">
                          {t.agent_trace.map((st, idx) => (
                            <div key={idx} className="flex items-start gap-1.5">
                              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 shrink-0 mt-0.5" />
                              <span>
                                <strong>{st.agent}:</strong> {st.detail}
                              </span>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                ))
              )}
            </div>
          </section>

          {/* RIGHT RAIL */}
          <aside className="lg:col-span-3 space-y-4">
            <section className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
              <h2 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2.5 flex items-center gap-1.5">
                <FileText className="w-4 h-4 text-blue-600" /> {dict.citationsTitle}
              </h2>
              {(live.connected && live.liveCitations.length > 0
                ? live.liveCitations
                : latestTurn?.citations || []
              ).length > 0 ? (
                <ul className="space-y-1.5 text-xs text-slate-700">
                  {(live.connected && live.liveCitations.length > 0
                    ? live.liveCitations
                    : latestTurn?.citations || []
                  ).map((c, idx) => (
                    <li key={idx} className="bg-slate-50 border border-slate-200 rounded-lg px-2.5 py-1.5">
                      <strong className="text-navy-900">{c.code}:</strong> {c.detail}
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-xs text-slate-500">{dict.citationsEmpty}</p>
              )}
            </section>

            <section className="bg-amber-50 rounded-xl border-2 border-amber-300 p-4 shadow-sm">
              <h2 className="text-xs font-bold uppercase tracking-wider text-amber-900 mb-2 flex items-center gap-1.5">
                <ShieldAlert className="w-4 h-4 text-amber-700" /> {dict.approvalTitle}
              </h2>
              {pendingApproval ? (
                <div className="space-y-2.5 text-xs text-amber-950">
                  <div className="font-bold">{pendingApproval.action_title}</div>
                  <p className="text-amber-900">{pendingApproval.action_summary}</p>
                  <div className="text-[11px] text-amber-800">
                    {dict.requestedBy}: {pendingApproval.requested_by} ({pendingApproval.requested_role})
                  </div>
                  <div className="flex gap-2 pt-1">
                    <button
                      onClick={() => handleApproval(pendingApproval.id, "approve")}
                      className="flex-1 bg-emerald-600 hover:bg-emerald-500 text-white font-bold py-1.5 rounded-lg flex items-center justify-center gap-1"
                    >
                      <CheckCircle2 className="w-3.5 h-3.5" /> {dict.approveBtn}
                    </button>
                    <button
                      onClick={() => handleApproval(pendingApproval.id, "reject")}
                      className="flex-1 bg-slate-200 hover:bg-slate-300 text-slate-800 font-bold py-1.5 rounded-lg flex items-center justify-center gap-1"
                    >
                      <XCircle className="w-3.5 h-3.5" /> {dict.cancelBtn}
                    </button>
                  </div>
                </div>
              ) : (
                <p className="text-xs text-amber-900">{dict.approvalEmpty}</p>
              )}
            </section>

            <section className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
              <h2 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2 flex items-center gap-1.5">
                <Ticket className="w-4 h-4 text-emerald-600" /> {dict.ticketsTitle} ({tickets.length})
              </h2>
              <div className="space-y-1.5 max-h-36 overflow-y-auto text-xs">
                {tickets.map((tk) => (
                  <div key={tk.ticket_id} className="bg-slate-50 border border-slate-200 rounded-lg px-2.5 py-1.5">
                    <div className="flex justify-between font-bold text-navy-900">
                      <span>
                        {tk.ticket_id} · {tk.finding_id}
                      </span>
                      <span className="text-emerald-700">{tk.status}</span>
                    </div>
                    <div className="text-[11px] text-slate-600 truncate">{tk.title}</div>
                  </div>
                ))}
              </div>
            </section>

            <section className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
              <h2 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2 flex items-center gap-1.5">
                <Activity className="w-4 h-4 text-slate-700" /> {dict.auditTrailTitle}
              </h2>
              <div className="space-y-1.5 max-h-40 overflow-y-auto text-[11px]">
                {auditLogs.length === 0 ? (
                  <p className="text-slate-500">{dict.auditTrailEmpty}</p>
                ) : (
                  auditLogs.slice(0, 6).map((lg) => (
                    <div key={lg.id} className="bg-slate-50 border border-slate-200 rounded-lg px-2.5 py-1.5">
                      <div className="flex justify-between font-bold text-slate-800">
                        <span>
                          #{lg.id} · {lg.action_type}
                        </span>
                        <span
                          className={
                            lg.status === "DENIED"
                              ? "text-red-600"
                              : lg.status === "APPROVED"
                              ? "text-emerald-600"
                              : "text-blue-700"
                          }
                        >
                          {lg.status}
                        </span>
                      </div>
                      <div className="text-slate-600 truncate">
                        {lg.user_name} ({lg.user_role}) · {lg.timestamp}
                      </div>
                    </div>
                  ))
                )}
              </div>
              <div className="mt-2 pt-2 border-t border-slate-100 flex items-center gap-1 text-[10px] font-semibold text-slate-500">
                <Lock className="w-3 h-3 text-emerald-600" /> {dict.zeroMasterNote}
              </div>
            </section>
          </aside>
        </main>
      )}
    </div>
  );
}
