"use client";

import React, { useEffect, useState } from "react";
import { FileText, Radio, ShieldCheck, Sparkles, Zap } from "lucide-react";

export type AvatarState = "idle" | "listening" | "thinking" | "speaking" | "interrupted";

interface CitationChip {
  code: string;
  detail: string;
}

interface VoiceAvatarProps {
  state: AvatarState;
  liveConnected: boolean;
  modelLabel: string;
  latencyMs: number | null;
  spokenText?: string;
  citations?: CitationChip[];
  subtitle?: string;
  compact?: boolean;
}

const STATE_META: Record<
  AvatarState,
  { label: string; ring: string; badge: string; barColor: string; glowShadow: string }
> = {
  idle: {
    label: "Standby · Ready for Your Question",
    ring: "ring-sky-400/50",
    badge: "bg-slate-800/90 text-sky-300 border-sky-500/40",
    barColor: "bg-sky-400/55",
    glowShadow: "shadow-[0_0_28px_rgba(56,189,248,0.35)]",
  },
  listening: {
    label: "Recording · Click Stop When Done",
    ring: "ring-emerald-400 animate-pulse",
    badge: "bg-emerald-950/90 text-emerald-300 border-emerald-400/50",
    barColor: "bg-emerald-400",
    glowShadow: "shadow-[0_0_38px_rgba(52,211,153,0.6)]",
  },
  thinking: {
    label: "Querying Audit Database & Security Systems…",
    ring: "ring-amber-400 animate-pulse",
    badge: "bg-amber-950/90 text-amber-300 border-amber-400/50",
    barColor: "bg-amber-400",
    glowShadow: "shadow-[0_0_36px_rgba(251,191,36,0.55)]",
  },
  speaking: {
    label: "Speaking · Grounded Voice Response",
    ring: "ring-cyan-300 animate-pulse",
    badge: "bg-cyan-950/90 text-cyan-200 border-cyan-400/50",
    barColor: "bg-cyan-300",
    glowShadow: "shadow-[0_0_44px_rgba(34,211,238,0.65)]",
  },
  interrupted: {
    label: "Interrupted · Ready for Next Question",
    ring: "ring-rose-400 animate-ping",
    badge: "bg-rose-950/90 text-rose-200 border-rose-400/50",
    barColor: "bg-rose-400",
    glowShadow: "shadow-[0_0_38px_rgba(251,113,133,0.65)]",
  },
};

export function VoiceAvatar({
  state,
  liveConnected,
  modelLabel,
  latencyMs,
  spokenText,
  citations = [],
  subtitle,
  compact = false,
}: VoiceAvatarProps) {
  const meta = STATE_META[state];
  const activeAnim = state === "listening" || state === "speaking" || state === "thinking";
  const [visibleWords, setVisibleWords] = useState<number>(9999);

  // Reveal spoken text progressively word-by-word while avatar is speaking
  useEffect(() => {
    if (!spokenText) {
      setVisibleWords(0);
      return;
    }
    const words = spokenText.trim().split(/\s+/);
    if (liveConnected || state !== "speaking") {
      setVisibleWords(words.length);
      return;
    }
    setVisibleWords(1);
    const interval = window.setInterval(() => {
      setVisibleWords((prev) => {
        if (prev >= words.length) {
          window.clearInterval(interval);
          return words.length;
        }
        return prev + 1;
      });
    }, 135);
    return () => window.clearInterval(interval);
  }, [spokenText, state, liveConnected]);

  const displayedCaption = spokenText
    ? state === "speaking" && !liveConnected
      ? spokenText.trim().split(/\s+/).slice(0, visibleWords).join(" ")
      : spokenText.trim()
    : "";

  if (compact) {
    return (
      <div className="rounded-2xl bg-gradient-to-b from-[#0A192F] via-[#10294F] to-[#0A192F] text-white border border-sky-500/30 p-4 flex flex-col items-center text-center shadow-lg">
        <div className="relative w-24 h-24 mb-2.5 flex items-center justify-center">
          <span
            className={`absolute -inset-1.5 rounded-full border-2 border-sky-400/40 ${
              activeAnim ? "animate-ping opacity-40" : "opacity-25"
            }`}
          />
          <img
            src="/kavach-avatar.jpg"
            alt="Your Auditor Friend"
            className={`w-24 h-24 rounded-full object-cover object-top ring-4 ${meta.ring} ${meta.glowShadow}`}
          />
        </div>
        <div className="text-sm font-extrabold tracking-tight flex items-center gap-1.5">
          <ShieldCheck className="w-4 h-4 text-sky-400" /> Your Auditor Friend
        </div>
        <span className={`mt-1 text-[10px] font-bold px-2.5 py-0.5 rounded-full border ${meta.badge}`}>
          {meta.label}
        </span>
      </div>
    );
  }

  return (
    <div className="relative overflow-hidden rounded-2xl bg-gradient-to-b from-[#071529] via-[#0F274A] to-[#081932] text-white border border-sky-500/35 px-6 py-5 shadow-xl">
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_50%_30%,rgba(56,189,248,0.18),transparent_62%)]" />

      <div className="relative flex flex-col items-center text-center">
        {/* Top Live Status Pills */}
        <div className="flex flex-wrap items-center justify-center gap-2 mb-3">
          <span className={`text-[11px] font-bold px-3 py-0.5 rounded-full border ${meta.badge}`}>
            {meta.label}
          </span>
          {liveConnected && (
            <span className="text-[11px] font-bold px-2.5 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-400/40 flex items-center gap-1">
              <Radio className="w-3 h-3 animate-pulse" /> GEMINI LIVE AUDIO
            </span>
          )}
          {latencyMs !== null && (
            <span className="text-[11px] font-bold px-2.5 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300 border border-emerald-400/30 flex items-center gap-1">
              <Zap className="w-3 h-3" /> {latencyMs} ms
            </span>
          )}
        </div>

        {/* BIG Centered Photorealistic Human Officer Avatar */}
        <div className="relative w-40 h-40 flex items-center justify-center mb-3">
          <span
            className={`absolute -inset-2.5 rounded-full border-2 ${
              state === "speaking"
                ? "border-cyan-400/75 animate-ping"
                : state === "listening"
                ? "border-emerald-400/75 animate-ping"
                : state === "interrupted"
                ? "border-rose-400/80 animate-ping"
                : "border-sky-400/25"
            }`}
            style={{ animationDuration: "2.1s" }}
          />
          <img
            src="/kavach-avatar.jpg"
            alt="Your Auditor Friend — Human Cybersecurity Officer"
            className={`relative w-40 h-40 rounded-full object-cover object-top ring-4 ${meta.ring} ${meta.glowShadow} transition-all duration-300`}
          />
          <span
            className={`absolute bottom-2 right-2 w-4 h-4 rounded-full border-2 border-[#081932] ${
              state === "listening"
                ? "bg-emerald-400 animate-pulse"
                : state === "speaking"
                ? "bg-cyan-400 animate-pulse"
                : state === "thinking"
                ? "bg-amber-400 animate-pulse"
                : "bg-sky-400"
            }`}
          />
        </div>

        {/* Title & Model Subtitle */}
        <h2 className="text-xl font-extrabold tracking-tight flex items-center gap-2">
          <ShieldCheck className="w-5 h-5 text-sky-400" />
          Your Auditor Friend
        </h2>

        <div className="mt-1 flex items-center justify-center gap-1.5 text-xs text-sky-200/90">
          <Sparkles className="w-3.5 h-3.5 text-sky-400 shrink-0" />
          <span>{modelLabel}</span>
        </div>

        {/* Centered 11-Bar Live Voice Equalizer */}
        <div className="mt-3 flex items-end justify-center gap-1.5 h-7">
          {[10, 18, 14, 24, 16, 28, 18, 24, 14, 18, 10].map((h, idx) => (
            <span
              key={idx}
              style={{
                height: activeAnim ? `${h}px` : "6px",
                animationDelay: `${idx * 0.08}s`,
              }}
              className={`w-1.5 rounded-full transition-all duration-200 ${meta.barColor} ${
                activeAnim ? "wave-bar" : ""
              }`}
            />
          ))}
        </div>

        {displayedCaption ? (
          <div className="mt-3 w-full max-w-2xl rounded-xl bg-slate-950/75 border border-sky-400/30 px-4 py-3 text-left shadow-inner">
            <div className="flex items-center justify-between text-[10px] font-bold uppercase tracking-wider text-sky-300 mb-1">
              <span>{state === "speaking" ? "Live Spoken Response (Text Sync)" : "Last Spoken Response"}</span>
              {state === "speaking" && <span className="text-emerald-300 animate-pulse">● Speaking</span>}
            </div>
            <p className="text-xs sm:text-sm text-white leading-relaxed max-h-56 overflow-y-auto whitespace-pre-wrap pr-1">
              {displayedCaption}
              {state === "speaking" && !liveConnected && (
                <span className="inline-block w-1.5 h-3.5 bg-cyan-300 ml-1 align-middle animate-pulse" />
              )}
            </p>
            {citations.length > 0 && (
              <div className="mt-2.5 pt-2 border-t border-white/10 flex flex-wrap gap-1.5">
                {citations.slice(0, 4).map((c, idx) => (
                  <span
                    key={idx}
                    title={c.detail}
                    className="inline-flex items-center gap-1 rounded-md bg-sky-500/15 border border-sky-400/35 px-2 py-0.5 text-[10px] font-semibold text-sky-200"
                  >
                    <FileText className="w-3 h-3 text-sky-400 shrink-0" />
                    <span className="font-bold text-white">{c.code}</span>
                  </span>
                ))}
              </div>
            )}
          </div>
        ) : (
          subtitle && <p className="mt-2 text-xs text-slate-300 max-w-xl line-clamp-2">{subtitle}</p>
        )}
      </div>
    </div>
  );
}
