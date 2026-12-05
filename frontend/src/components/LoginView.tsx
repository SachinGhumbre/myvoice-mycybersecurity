"use client";

import React, { useEffect, useState } from "react";
import { buildApiHeaders } from "@/lib/apiHeaders";
import {
  BadgeCheck,
  Building2,
  ClipboardCheck,
  Globe,
  Landmark,
  Lock,
  Mic,
  ShieldCheck,
  UserCheck,
  Users,
} from "lucide-react";
import type { Lang } from "@/lib/i18n";

export interface AuthUser {
  id: number;
  username: string;
  name: string;
  email: string;
  role: string;
  tenant_id: string;
  is_admin: boolean;
  can_approve: boolean;
  permissions: string[];
  active: boolean;
}

interface DemoAccount {
  username: string;
  password: string;
  name: string;
  email: string;
  role: string;
  tenant_id: string;
  department_name: string;
  is_admin: boolean;
  can_approve: boolean;
}

interface LoginViewProps {
  apiBase: string;
  lang: Lang;
  setLang: (l: Lang) => void;
  onLoggedIn: (token: string, user: AuthUser) => void;
}

const LOGIN_TEXT: Record<
  Lang,
  {
    subtitle: string;
    b1Title: string;
    b1Desc: string;
    b2Title: string;
    b2Desc: string;
    b3Title: string;
    b3Desc: string;
    footerNote: string;
    signInTitle: string;
    signInSub: string;
    usernameLabel: string;
    usernamePh: string;
    passwordLabel: string;
    passwordPh: string;
    signInBtn: string;
    signingInBtn: string;
    demoDivider: string;
    invalidErr: string;
    connErr: string;
  }
> = {
  en: {
    subtitle: "Your Auditor Friend · Officer Voice Console",
    b1Title: "Gemini Live Native Audio:",
    b1Desc: "Speak naturally in English, Hinglish, Hindi, or Marathi with mid-sentence barge-in.",
    b2Title: "Strict Department Isolation:",
    b2Desc: "Each logged-in officer sees ONLY their department’s live SQLite audit database; cross-department queries are politely denied.",
    b3Title: "RBAC + Officer Approval Gate:",
    b3Desc: "Admin-only user management (with access to all departments) and CISO/Dept Head sign-off before any ticket is created.",
    footerNote: "CERT-In 2022 · MeitY GIGW 3.0 · DPDP Act 2023 · Zero-Trust RBAC",
    signInTitle: "Officer Sign In (RBAC)",
    signInSub: "Sign in with your department credentials or click any verified demo account below to test RBAC & department isolation.",
    usernameLabel: "Username",
    usernamePh: "e.g. admin, ciso_meity, ciso_mohfw, ciso_morth",
    passwordLabel: "Password",
    passwordPh: "Enter password",
    signInBtn: "Sign In to Officer Console",
    signingInBtn: "Verifying RBAC Session…",
    demoDivider: "1-Click Department & Role Test Accounts",
    invalidErr: "Invalid username or password.",
    connErr: "Cannot connect to backend API at ",
  },
  hi: {
    subtitle: "आपका ऑडिटर फ्रेंड · अधिकारी वॉइस कंसोल",
    b1Title: "Gemini Live नेटिव ऑडियो:",
    b1Desc: "अंग्रेज़ी, हिंग्लिश, हिन्दी या मराठी में सहज रूप से बोलें और बीच में रोककर भी प्रश्न पूछें।",
    b2Title: "सख्त विभाग आइसोलेशन (Tenant Isolation):",
    b2Desc: "प्रत्येक लॉग-इन अधिकारी केवल अपने विभाग का लाइव ऑडिट डेटाबेस देखता है; अन्य विभाग के प्रश्न विनम्रता से अस्वीकार किए जाते हैं।",
    b3Title: "RBAC + अधिकारी अनुमोदन द्वार (HITL):",
    b3Desc: "सिस्टम एडमिन के पास सभी विभागों व यूज़र प्रबंधन का अधिकार है, और कोई भी टिकट CISO/विभाग प्रमुख की स्वीकृति के बाद ही बनता है।",
    footerNote: "CERT-In 2022 · MeitY GIGW 3.0 · DPDP Act 2023 · ज़ीरो-ट्रस्ट RBAC",
    signInTitle: "अधिकारी लॉग-इन (RBAC)",
    signInSub: "अपने विभाग के यूज़रनेम व पासवर्ड से लॉग-इन करें या RBAC और विभाग सुरक्षा जांचने के लिए नीचे किसी भी डेमो खाते पर क्लिक करें।",
    usernameLabel: "यूज़रनेम (Username)",
    usernamePh: "उदा. admin, ciso_meity, ciso_mohfw, ciso_morth",
    passwordLabel: "पासवर्ड (Password)",
    passwordPh: "पासवर्ड दर्ज करें",
    signInBtn: "अधिकारी कंसोल में लॉग-इन करें",
    signingInBtn: "RBAC सत्र की जांच हो रही है…",
    demoDivider: "1-क्लिक विभाग और भूमिका परीक्षण खाते",
    invalidErr: "अमान्य यूज़रनेम या पासवर्ड।",
    connErr: "बैकएंड API से कनेक्ट नहीं हो सका: ",
  },
  mr: {
    subtitle: "तुमचा ऑडिटर फ्रेंड · अधिकारी व्हॉईस कन्सोल",
    b1Title: "Gemini Live नेटिव्ह ऑडिओ:",
    b1Desc: "इंग्रजी, हिंग्लिश, हिंदी किंवा मराठीत सहज बोला आणि मध्येच थांबवून पुढील प्रश्न विचारा.",
    b2Title: "कठोर विभाग आयसोलेशन (Tenant Isolation):",
    b2Desc: "प्रत्येक लॉग-इन अधिकारी फक्त स्वतःच्या विभागाचा लाइव्ह ऑडिट डेटाबेस पाहू शकतो; इतर विभागांचे प्रश्न नम्रपणे नाकारले जातात.",
    b3Title: "RBAC + अधिकारी मान्यता द्वार (HITL):",
    b3Desc: "सिस्टम अ‍ॅडमिनकडे सर्व विभागांचा प्रवेश व युजर व्यवस्थापन आहे, आणि कोणतेही तिकीट CISO/विभाग प्रमुखाच्या मंजुरीनंतरच तयार होते.",
    footerNote: "CERT-In 2022 · MeitY GIGW 3.0 · DPDP Act 2023 · झिरो-ट्रस्ट RBAC",
    signInTitle: "अधिकारी लॉग-इन (RBAC)",
    signInSub: "तुमच्या विभागाच्या युजरनेम आणि पासवर्डने लॉग-इन करा किंवा RBAC व विभाग सुरक्षा तपासण्यासाठी खालील कोणत्याही डेमो खात्यावर क्लिक करा.",
    usernameLabel: "युजरनेम (Username)",
    usernamePh: "उदा. admin, ciso_meity, ciso_mohfw, ciso_morth",
    passwordLabel: "पासवर्ड (Password)",
    passwordPh: "पासवर्ड प्रविष्ट करा",
    signInBtn: "अधिकारी कन्सोलमध्ये लॉग-इन करा",
    signingInBtn: "RBAC सत्र तपासत आहे…",
    demoDivider: "1-क्लिक विभाग व भूमिका चाचणी खाती",
    invalidErr: "अवैध युजरनेम किंवा पासवर्ड.",
    connErr: "बॅकएंड API शी संपर्क साधता आला नाही: ",
  },
};

const ROLE_ICON: Record<string, React.ReactNode> = {
  Admin: <ShieldCheck className="w-4 h-4 text-amber-600" />,
  CISO: <BadgeCheck className="w-4 h-4 text-blue-700" />,
  "Department Head": <Landmark className="w-4 h-4 text-indigo-700" />,
  "IT Officer": <UserCheck className="w-4 h-4 text-emerald-700" />,
  Auditor: <ClipboardCheck className="w-4 h-4 text-teal-700" />,
};

const DEFAULT_GOI_DEMOS: DemoAccount[] = [
  { username: "admin", password: "admin@123", name: "System Administrator", email: "admin@nic.in", role: "Admin", tenant_id: "MEITY", department_name: "All 3 GoI Ministries + RBAC Admin", is_admin: true, can_approve: true },
  { username: "ciso_meity", password: "ciso@123", name: "Rajesh Kulkarni", email: "rajesh.kulkarni@meity.gov.in", role: "CISO", tenant_id: "MEITY", department_name: "MeitY · Electronics & IT", is_admin: false, can_approve: true },
  { username: "officer_meity", password: "officer@123", name: "Amit Patil", email: "amit.patil@meity.gov.in", role: "IT Officer", tenant_id: "MEITY", department_name: "MeitY · Electronics & IT", is_admin: false, can_approve: false },
  { username: "head_meity", password: "head@123", name: "Sunita Joshi", email: "sunita.joshi@meity.gov.in", role: "Department Head", tenant_id: "MEITY", department_name: "MeitY · Electronics & IT", is_admin: false, can_approve: true },
  { username: "auditor_meity", password: "audit@123", name: "Vikram Rao (CISA)", email: "vikram.rao@cert-in.org.in", role: "Auditor", tenant_id: "MEITY", department_name: "MeitY · Electronics & IT", is_admin: false, can_approve: false },
  { username: "ciso_mohfw", password: "health@123", name: "Dr. Meera Deshmukh", email: "meera.deshmukh@mohfw.gov.in", role: "CISO", tenant_id: "MOHFW", department_name: "MoHFW · Health & Family Welfare", is_admin: false, can_approve: true },
  { username: "ciso_morth", password: "trans@123", name: "Sanjay Deshpande", email: "sanjay.deshpande@morth.gov.in", role: "CISO", tenant_id: "MORTH", department_name: "MoRTH · Road Transport & Highways", is_admin: false, can_approve: true },
];

export function LoginView({ apiBase, lang, setLang, onLoggedIn }: LoginViewProps) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [demos, setDemos] = useState<DemoAccount[]>(DEFAULT_GOI_DEMOS);

  const t = LOGIN_TEXT[lang];

  useEffect(() => {
    fetch(`${apiBase}/api/auth/demo-accounts`, { headers: buildApiHeaders() })
      .then((r) => r.json())
      .then((d) => {
        if (d.accounts?.length) setDemos(d.accounts);
      })
      .catch(() => {});
  }, [apiBase]);

  const submitLogin = async (u: string, p: string) => {
    setBusy(true);
    setError("");
    try {
      const res = await fetch(`${apiBase}/api/auth/login`, {
        method: "POST",
        headers: buildApiHeaders({ json: true }),
        body: JSON.stringify({ username: u, password: p }),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.detail || t.invalidErr);
        return;
      }
      onLoggedIn(data.token, data.user);
    } catch {
      setError(t.connErr + apiBase);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-100 flex flex-col">
      <div className="h-1.5 bg-gradient-to-r from-orange-500 via-white to-emerald-600" />

      <div className="flex-1 max-w-5xl w-full mx-auto px-4 py-8 flex flex-col justify-center">
        {/* Language Dropdown */}
        <div className="flex justify-end mb-4">
          <div className="inline-flex items-center gap-2 bg-white border border-slate-300 rounded-lg px-3 py-1.5 text-xs shadow-xs">
            <Globe className="w-4 h-4 text-blue-700" />
            <select
              aria-label="Select Language"
              value={lang}
              onChange={(e) => setLang(e.target.value as Lang)}
              className="bg-transparent font-semibold text-slate-800 focus:outline-none cursor-pointer"
            >
              <option value="en">English (India)</option>
              <option value="hi">हिन्दी (Hindi)</option>
              <option value="mr">मराठी (Marathi)</option>
            </select>
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 shadow-xl overflow-hidden grid md:grid-cols-5">
          {/* Left Hero Column */}
          <div className="md:col-span-2 bg-gradient-to-b from-[#071529] via-[#0F274A] to-[#081932] text-white p-7 flex flex-col justify-between">
            <div>
              <div className="flex items-center gap-3.5 mb-5">
                <div className="relative w-16 h-16 rounded-2xl bg-gradient-to-br from-sky-500/25 via-blue-600/30 to-emerald-500/25 border border-sky-400/50 flex items-center justify-center shadow-lg shrink-0">
                  <ShieldCheck className="w-8 h-8 text-sky-300" />
                  <span className="absolute -bottom-1.5 -right-1.5 w-7 h-7 rounded-full bg-emerald-500 border-2 border-[#081932] flex items-center justify-center shadow">
                    <Mic className="w-3.5 h-3.5 text-white" />
                  </span>
                </div>
                <div>
                  <h1 className="text-xl font-extrabold tracking-tight leading-tight">
                    MyVoice MyCyberSecurity
                  </h1>
                  <p className="text-xs text-sky-300 mt-0.5">{t.subtitle}</p>
                </div>
              </div>

              <div className="h-1 rounded bg-gradient-to-r from-sky-400 to-emerald-400 mb-5" />

              <ul className="space-y-3.5 text-xs text-sky-100 leading-relaxed">
                <li className="flex items-start gap-2.5">
                  <Mic className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                  <span>
                    <strong>{t.b1Title}</strong> {t.b1Desc}
                  </span>
                </li>
                <li className="flex items-start gap-2.5">
                  <Building2 className="w-4 h-4 text-sky-400 shrink-0 mt-0.5" />
                  <span>
                    <strong>{t.b2Title}</strong> {t.b2Desc}
                  </span>
                </li>
                <li className="flex items-start gap-2.5">
                  <ShieldCheck className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
                  <span>
                    <strong>{t.b3Title}</strong> {t.b3Desc}
                  </span>
                </li>
              </ul>
            </div>

            <div className="mt-6 pt-4 border-t border-white/15 text-[11px] text-slate-300">
              {t.footerNote}
            </div>
          </div>

          {/* Right Login & Demo User Picker */}
          <div className="md:col-span-3 p-7">
            <h2 className="text-xl font-extrabold text-navy-900 flex items-center gap-2">
              <Lock className="w-5 h-5 text-blue-700" /> {t.signInTitle}
            </h2>
            <p className="text-xs text-slate-600 mt-1">{t.signInSub}</p>

            {error && (
              <div className="mt-3 rounded-lg bg-red-50 border border-red-200 px-3 py-2 text-xs font-semibold text-red-800">
                {error}
              </div>
            )}

            <form
              onSubmit={(e) => {
                e.preventDefault();
                submitLogin(username, password);
              }}
              className="mt-4 space-y-3"
            >
              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">{t.usernameLabel}</label>
                <input
                  type="text"
                  required
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder={t.usernamePh}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:outline-none focus:border-blue-600"
                />
              </div>
              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">{t.passwordLabel}</label>
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder={t.passwordPh}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:outline-none focus:border-blue-600"
                />
              </div>
              <button
                type="submit"
                disabled={busy}
                className="w-full bg-navy-900 hover:bg-blue-800 disabled:opacity-50 text-white font-bold py-2.5 rounded-lg text-sm transition"
              >
                {busy ? t.signingInBtn : t.signInBtn}
              </button>
            </form>

            <div className="my-4 flex items-center gap-2 text-[11px] font-bold uppercase tracking-wider text-slate-500">
              <span className="h-px flex-1 bg-slate-200" />
              <span>{t.demoDivider}</span>
              <span className="h-px flex-1 bg-slate-200" />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {demos.map((d) => (
                <button
                  key={d.username}
                  type="button"
                  disabled={busy}
                  onClick={() => submitLogin(d.username, d.password)}
                  className="flex items-start gap-2.5 rounded-xl border border-slate-200 hover:border-blue-500 hover:bg-blue-50/60 px-3 py-2 text-left transition"
                >
                  <span className="mt-0.5 shrink-0">{ROLE_ICON[d.role] ?? <Users className="w-4 h-4" />}</span>
                  <div className="min-w-0 flex-1">
                    <div className="text-xs font-bold text-slate-900 truncate">
                      {d.name}{" "}
                      <span className="text-[10px] font-semibold text-blue-700">({d.role})</span>
                    </div>
                    <div className="text-[11px] text-slate-600 truncate">
                      {d.is_admin ? "All 3 GoI Ministries + RBAC Admin" : `${d.tenant_id} · ${d.department_name}`}
                    </div>
                    <div className="text-[10px] font-mono text-slate-400">
                      {d.username} / {d.password}
                    </div>
                  </div>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
