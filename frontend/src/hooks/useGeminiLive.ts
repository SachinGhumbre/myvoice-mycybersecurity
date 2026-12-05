"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import type { AvatarState } from "@/components/VoiceAvatar";
import { API_KEY } from "@/lib/apiHeaders";
import type { Lang } from "@/lib/i18n";

export interface LiveToolEvent {
  tool: string;
  status: "running" | "done";
  ts: string;
}

export interface LiveCitation {
  code: string;
  detail: string;
}

interface UseGeminiLiveOptions {
  apiBase: string;
  tenantId: string;
  userName: string;
  userRole: string;
  lang: Lang;
  token?: string;
  onToolCompleted?: () => void;
}

function float32ToPcm16Base64(float32: Float32Array): string {
  const buf = new ArrayBuffer(float32.length * 2);
  const view = new DataView(buf);
  for (let i = 0; i < float32.length; i++) {
    const s = Math.max(-1, Math.min(1, float32[i]));
    view.setInt16(i * 2, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  }
  const bytes = new Uint8Array(buf);
  let binary = "";
  const chunk = 0x8000;
  for (let i = 0; i < bytes.length; i += chunk) {
    binary += String.fromCharCode(...bytes.subarray(i, i + chunk));
  }
  return btoa(binary);
}

function pcm16Base64ToFloat32(b64: string): Float32Array {
  const binary = atob(b64);
  const len = binary.length;
  const bytes = new Uint8Array(len);
  for (let i = 0; i < len; i++) bytes[i] = binary.charCodeAt(i);
  const view = new DataView(bytes.buffer);
  const samples = new Float32Array(len / 2);
  for (let i = 0; i < samples.length; i++) {
    samples[i] = view.getInt16(i * 2, true) / 32768;
  }
  return samples;
}

export function useGeminiLive({
  apiBase,
  tenantId,
  userName,
  userRole,
  lang,
  token,
  onToolCompleted,
}: UseGeminiLiveOptions) {
  const [connected, setConnected] = useState(false);
  const [connecting, setConnecting] = useState(false);
  const [avatarState, setAvatarState] = useState<AvatarState>("idle");
  const [liveModel, setLiveModel] = useState<string>("gemini-live-2.5-flash-native-audio");
  const [liveLatencyMs, setLiveLatencyMs] = useState<number | null>(null);
  const [inputTranscript, setInputTranscript] = useState("");
  const [outputTranscript, setOutputTranscript] = useState("");
  const [toolEvents, setToolEvents] = useState<LiveToolEvent[]>([]);
  const [liveCitations, setLiveCitations] = useState<LiveCitation[]>([]);
  const [liveTableTitle, setLiveTableTitle] = useState<string>("");
  const [liveTableRows, setLiveTableRows] = useState<Record<string, unknown>[]>([]);
  const [liveTokens, setLiveTokens] = useState<number>(0);
  const [liveError, setLiveError] = useState<string | null>(null);
  const resumeHandleRef = useRef<string>("");

  const wsRef = useRef<WebSocket | null>(null);
  const micStreamRef = useRef<MediaStream | null>(null);
  const captureCtxRef = useRef<AudioContext | null>(null);
  const processorRef = useRef<ScriptProcessorNode | null>(null);
  const playCtxRef = useRef<AudioContext | null>(null);
  const nextPlayTimeRef = useRef<number>(0);
  const activeSourcesRef = useRef<AudioBufferSourceNode[]>([]);
  const onToolRef = useRef(onToolCompleted);
  onToolRef.current = onToolCompleted;

  const stopPlayback = useCallback(() => {
    activeSourcesRef.current.forEach((src) => {
      try {
        src.stop();
      } catch {
        /* already stopped */
      }
    });
    activeSourcesRef.current = [];
    if (playCtxRef.current) {
      nextPlayTimeRef.current = playCtxRef.current.currentTime;
    }
  }, []);

  const schedulePcmPlayback = useCallback((b64Pcm24k: string) => {
    if (!playCtxRef.current) {
      playCtxRef.current = new AudioContext({ sampleRate: 24000 });
      nextPlayTimeRef.current = playCtxRef.current.currentTime;
    }
    const ctx = playCtxRef.current;
    if (ctx.state === "suspended") {
      ctx.resume().catch(() => {});
    }
    const floatSamples = pcm16Base64ToFloat32(b64Pcm24k);
    const buffer = ctx.createBuffer(1, floatSamples.length, 24000);
    buffer.getChannelData(0).set(floatSamples);

    const src = ctx.createBufferSource();
    src.buffer = buffer;
    src.connect(ctx.destination);
    const startAt = Math.max(ctx.currentTime + 0.02, nextPlayTimeRef.current);
    src.start(startAt);
    nextPlayTimeRef.current = startAt + buffer.duration;
    activeSourcesRef.current.push(src);
    src.onended = () => {
      activeSourcesRef.current = activeSourcesRef.current.filter((s) => s !== src);
      if (activeSourcesRef.current.length === 0) {
        setAvatarState((prev) => (prev === "speaking" ? "listening" : prev));
      }
    };
  }, []);

  const disconnect = useCallback(() => {
    stopPlayback();
    if (processorRef.current) {
      processorRef.current.disconnect();
      processorRef.current = null;
    }
    if (captureCtxRef.current) {
      captureCtxRef.current.close().catch(() => {});
      captureCtxRef.current = null;
    }
    if (micStreamRef.current) {
      micStreamRef.current.getTracks().forEach((t) => t.stop());
      micStreamRef.current = null;
    }
    if (wsRef.current) {
      try {
        wsRef.current.close();
      } catch {
        /* ignore */
      }
      wsRef.current = null;
    }
    setConnected(false);
    setConnecting(false);
    setAvatarState("idle");
  }, [stopPlayback]);

  // Mid-sentence Barge-In / Interrupt
  const interrupt = useCallback(() => {
    stopPlayback();
    setAvatarState("interrupted");
    setTimeout(() => {
      setAvatarState((prev) => (prev === "interrupted" ? "listening" : prev));
    }, 900);
  }, [stopPlayback]);

  const sendTextTurn = useCallback((text: string) => {
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;
    stopPlayback();
    setInputTranscript(text);
    setOutputTranscript("");
    setAvatarState("thinking");
    wsRef.current.send(JSON.stringify({ type: "text_turn", text }));
  }, [stopPlayback]);

  // Multimodal Vision: capture a single screen/window JPEG frame and send to Gemini Live
  const sendScreenFrame = useCallback(async () => {
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;
    if (!navigator.mediaDevices?.getDisplayMedia) {
      setLiveError("Screen capture is not supported in this browser.");
      return;
    }
    try {
      const dispStream = await navigator.mediaDevices.getDisplayMedia({ video: true, audio: false });
      const video = document.createElement("video");
      video.srcObject = dispStream;
      await video.play();
      const canvas = document.createElement("canvas");
      const maxW = 1024;
      const scale = Math.min(1, maxW / (video.videoWidth || 1024));
      canvas.width = Math.round((video.videoWidth || 1024) * scale);
      canvas.height = Math.round((video.videoHeight || 576) * scale);
      const ctx = canvas.getContext("2d");
      ctx?.drawImage(video, 0, 0, canvas.width, canvas.height);
      dispStream.getTracks().forEach((t) => t.stop());
      const dataUrl = canvas.toDataURL("image/jpeg", 0.78);
      const b64 = dataUrl.split(",")[1];
      if (b64) {
        wsRef.current.send(JSON.stringify({ type: "image_frame", data: b64, mime_type: "image/jpeg" }));
        wsRef.current.send(
          JSON.stringify({
            type: "text_turn",
            text: "I just shared my screen with you. Please inspect what you see and advise on any security or compliance issues.",
          })
        );
        setAvatarState("thinking");
      }
    } catch {
      /* user cancelled screen picker */
    }
  }, []);

  const connect = useCallback(async () => {
    if (connected || connecting) return;
    setConnecting(true);
    setLiveError(null);
    setInputTranscript("");
    setOutputTranscript("");
    setToolEvents([]);

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          sampleRate: 16000,
          channelCount: 1,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      });
      micStreamRef.current = stream;

      const wsProto = apiBase.startsWith("https") ? "wss" : "ws";
      const host = apiBase.replace(/^https?:\/\//, "");
      const qs = new URLSearchParams({
        tenant_id: tenantId,
        user_name: userName,
        user_role: userRole,
        lang,
        token: token || "",
        api_key: API_KEY,
        resume_handle: resumeHandleRef.current,
      });
      const ws = new WebSocket(`${wsProto}://${host}/ws/live?${qs.toString()}`);
      wsRef.current = ws;

      ws.onopen = () => {
        // Start 16kHz PCM mic streaming
        const capCtx = new AudioContext({ sampleRate: 16000 });
        captureCtxRef.current = capCtx;
        const source = capCtx.createMediaStreamSource(stream);
        const proc = capCtx.createScriptProcessor(2048, 1, 1);
        processorRef.current = proc;
        proc.onaudioprocess = (ev) => {
          if (ws.readyState !== WebSocket.OPEN) return;
          const input = ev.inputBuffer.getChannelData(0);
          const b64 = float32ToPcm16Base64(input);
          ws.send(JSON.stringify({ type: "audio_chunk", data: b64 }));
        };
        source.connect(proc);
        proc.connect(capCtx.destination);
      };

      ws.onmessage = (ev) => {
        try {
          const msg = JSON.parse(ev.data);
          if (msg.type === "ready") {
            setConnected(true);
            setConnecting(false);
            setAvatarState("listening");
            if (msg.model) setLiveModel(msg.model);
          } else if (msg.type === "input_transcript") {
            setInputTranscript((prev) => (prev ? `${prev} ${msg.text}` : msg.text));
          } else if (msg.type === "output_transcript") {
            setOutputTranscript((prev) => `${prev}${msg.text}`);
          } else if (msg.type === "audio_out") {
            if (typeof msg.latency_ms === "number") {
              setLiveLatencyMs(msg.latency_ms);
            }
            setAvatarState("speaking");
            schedulePcmPlayback(msg.data);
          } else if (msg.type === "interrupted") {
            stopPlayback();
            setAvatarState("interrupted");
            setTimeout(() => setAvatarState("listening"), 800);
          } else if (msg.type === "tool_call") {
            setAvatarState("thinking");
            setToolEvents((prev) => [
              { tool: msg.tool, status: "running", ts: new Date().toLocaleTimeString() },
              ...prev.slice(0, 5),
            ]);
          } else if (msg.type === "tool_result") {
            setToolEvents((prev) =>
              prev.map((e, i) => (i === 0 && e.tool === msg.tool ? { ...e, status: "done" } : e))
            );
            if (Array.isArray(msg.citations) && msg.citations.length > 0) {
              setLiveCitations(msg.citations);
            }
            if (Array.isArray(msg.table_rows) && msg.table_rows.length > 0) {
              setLiveTableTitle(msg.table_title || msg.tool);
              setLiveTableRows(msg.table_rows);
            }
            onToolRef.current?.();
          } else if (msg.type === "usage") {
            if (typeof msg.total_tokens === "number") setLiveTokens(msg.total_tokens);
          } else if (msg.type === "session_handle" && msg.handle) {
            resumeHandleRef.current = msg.handle;
          } else if (msg.type === "turn_complete") {
            setOutputTranscript((prev) => prev.trim());
          } else if (msg.type === "error") {
            setLiveError(msg.message || "Gemini Live audio session error");
            disconnect();
          }
        } catch {
          /* ignore malformed frames */
        }
      };

      ws.onerror = () => {
        setLiveError("WebSocket connection to Gemini Live failed. Ensure backend is running.");
        disconnect();
      };

      ws.onclose = () => {
        setConnected(false);
        setConnecting(false);
        setAvatarState("idle");
      };
    } catch (err) {
      setLiveError(
        err instanceof Error
          ? `Microphone/Live Audio error: ${err.message}`
          : "Could not access microphone for Gemini Live Audio."
      );
      disconnect();
    }
  }, [apiBase, connected, connecting, disconnect, lang, schedulePcmPlayback, stopPlayback, tenantId, userName, userRole]);

  useEffect(() => {
    return () => {
      disconnect();
    };
  }, [disconnect]);

  return {
    connected,
    connecting,
    avatarState,
    liveModel,
    liveLatencyMs,
    inputTranscript,
    outputTranscript,
    toolEvents,
    liveCitations,
    liveTableTitle,
    liveTableRows,
    liveTokens,
    liveError,
    connect,
    disconnect,
    interrupt,
    sendTextTurn,
    sendScreenFrame,
  };
}
