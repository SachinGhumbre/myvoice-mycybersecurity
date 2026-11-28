"use client";

import React from "react";
import { Clock, Coins, Gauge, Globe2, Server, ShieldCheck } from "lucide-react";

export interface RoiMetricsData {
  queries_resolved: number;
  knowledge_captured: number;
  avg_latency_ms: number;
  live_audio_target_ms: number;
  manual_lookup_minutes: number;
  ai_resolution_seconds: number;
  minutes_saved_total: number;
  time_reduction_pct: number;
  cost_per_query_inr: number;
  manual_cost_per_query_inr: number;
  monthly_cloud_run_cost_inr: string;
  grounding_accuracy_pct: number;
  task_completion_rate_pct: number;
  languages_supported: string[];
}

interface RoiMetricsBarProps {
  metrics: RoiMetricsData | null;
  latestLatencyMs: number | null;
}

export function RoiMetricsBar({ metrics, latestLatencyMs }: RoiMetricsBarProps) {
  const displayLatency = latestLatencyMs ?? metrics?.avg_latency_ms ?? 480;
  const minsSaved = metrics ? metrics.minutes_saved_total : 0;
  const queries = metrics ? metrics.queries_resolved : 0;

  return (
    <div className="bg-white border-b border-slate-200 px-5 py-2 shadow-xs">
      <div className="max-w-[1600px] mx-auto grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-2.5 text-xs">
        <div className="flex items-center gap-2 bg-slate-50 border border-slate-200/80 rounded-lg px-2.5 py-1.5">
          <Gauge className="w-4 h-4 text-emerald-600 shrink-0" />
          <div className="min-w-0">
            <div className="text-[10px] font-semibold text-slate-500 uppercase">Response Latency</div>
            <div className="font-extrabold text-slate-900 truncate">
              {displayLatency} ms <span className="text-[10px] font-semibold text-emerald-700">(Live)</span>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2 bg-slate-50 border border-slate-200/80 rounded-lg px-2.5 py-1.5">
          <Clock className="w-4 h-4 text-blue-600 shrink-0" />
          <div className="min-w-0">
            <div className="text-[10px] font-semibold text-slate-500 uppercase">Time Saved</div>
            <div className="font-extrabold text-slate-900 truncate">
              {minsSaved} min <span className="text-[10px] font-semibold text-blue-700">(18m→15s)</span>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2 bg-slate-50 border border-slate-200/80 rounded-lg px-2.5 py-1.5">
          <Coins className="w-4 h-4 text-amber-600 shrink-0" />
          <div className="min-w-0">
            <div className="text-[10px] font-semibold text-slate-500 uppercase">Unit Economics</div>
            <div className="font-extrabold text-slate-900 truncate">
              ₹{metrics?.cost_per_query_inr ?? 0.12}/q{" "}
              <span className="text-[10px] font-semibold text-slate-500">vs ₹450</span>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2 bg-slate-50 border border-slate-200/80 rounded-lg px-2.5 py-1.5">
          <Server className="w-4 h-4 text-indigo-600 shrink-0" />
          <div className="min-w-0">
            <div className="text-[10px] font-semibold text-slate-500 uppercase">Cloud Run Cost</div>
            <div className="font-extrabold text-slate-900 truncate">
              {metrics?.monthly_cloud_run_cost_inr ?? "₹2,500–₹7,500"}/mo
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2 bg-slate-50 border border-slate-200/80 rounded-lg px-2.5 py-1.5">
          <ShieldCheck className="w-4 h-4 text-emerald-700 shrink-0" />
          <div className="min-w-0">
            <div className="text-[10px] font-semibold text-slate-500 uppercase">Grounding · Audit</div>
            <div className="font-extrabold text-slate-900 truncate">
              {metrics?.grounding_accuracy_pct ?? 100}% · {queries} logged
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2 bg-slate-50 border border-slate-200/80 rounded-lg px-2.5 py-1.5">
          <Globe2 className="w-4 h-4 text-sky-600 shrink-0" />
          <div className="min-w-0">
            <div className="text-[10px] font-semibold text-slate-500 uppercase">Languages</div>
            <div className="font-extrabold text-slate-900 truncate">EN · Hinglish · हिं · मर</div>
          </div>
        </div>
      </div>
    </div>
  );
}
