"use client";

import React from "react";
import { Coins, Cpu } from "lucide-react";

export interface CostSummaryData {
  total_questions_answered: number;
  total_sessions: number;
  prompt_tokens_total: number;
  output_tokens_total: number;
  total_tokens_used: number;
  avg_tokens_per_question: number;
  avg_tokens_per_session: number;
  total_ai_cost_inr: number;
  avg_ai_cost_per_question_inr: number;
  total_gcp_other_cost_inr: number;
  avg_gcp_other_cost_per_question_inr: number;
  total_combined_cost_inr: number;
  total_combined_cost_usd: number;
  avg_combined_cost_per_question_inr: number;
  tts_paid_calls: number;
  tts_free_calls: number;
  usd_to_inr: number;
}

interface CostSummaryCardProps {
  costSummary: CostSummaryData | null;
}

export function CostSummaryCard({ costSummary }: CostSummaryCardProps) {
  const cs = costSummary;
  const fmtInr = (v: number | undefined) => `₹${(v ?? 0).toFixed(4)}`;
  const fmtInt = (v: number | undefined) => (v ?? 0).toLocaleString("en-IN");

  return (
    <section className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
      <div className="bg-gradient-to-r from-navy-900 to-slate-800 px-3.5 py-2.5 flex items-center justify-between">
        <h2 className="text-[11px] font-bold uppercase tracking-wider text-white flex items-center gap-1.5">
          <Coins className="w-3.5 h-3.5 text-amber-400" /> Live Cost Summary
        </h2>
        <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-200 border border-emerald-400/30">
          ● Metered
        </span>
      </div>

      <div className="p-3">
        <table className="w-full text-[11px] border-collapse">
          <tbody className="divide-y divide-slate-100">
            <tr>
              <td className="py-1.5 text-slate-600 font-medium">Questions Answered</td>
              <td className="py-1.5 text-right font-bold text-slate-900">
                {fmtInt(cs?.total_questions_answered)}
                <span className="text-[10px] font-normal text-slate-500 ml-1">
                  ({fmtInt(cs?.total_sessions)} sess)
                </span>
              </td>
            </tr>
            <tr>
              <td className="py-1.5 text-slate-600 font-medium">Avg AI Cost / Question</td>
              <td className="py-1.5 text-right font-bold text-blue-700">
                {fmtInr(cs?.avg_ai_cost_per_question_inr)}
              </td>
            </tr>
            <tr>
              <td className="py-1.5 text-slate-600 font-medium">Avg GCP Services / Question</td>
              <td className="py-1.5 text-right font-bold text-indigo-700">
                {fmtInr(cs?.avg_gcp_other_cost_per_question_inr)}
              </td>
            </tr>
            <tr className="bg-emerald-50/70">
              <td className="py-1.5 px-1.5 text-emerald-950 font-bold rounded-l">Total GCP + AI Cost</td>
              <td className="py-1.5 px-1.5 text-right font-extrabold text-emerald-800 rounded-r">
                ₹{(cs?.total_combined_cost_inr ?? 0).toFixed(4)}
                <span className="block text-[9.5px] font-semibold text-emerald-700">
                  (${(cs?.total_combined_cost_usd ?? 0).toFixed(5)} · AI ₹{(cs?.total_ai_cost_inr ?? 0).toFixed(3)} + GCP ₹{(cs?.total_gcp_other_cost_inr ?? 0).toFixed(3)})
                </span>
              </td>
            </tr>
            <tr>
              <td className="py-1.5 text-slate-600 font-medium">Tokens Used Overall</td>
              <td className="py-1.5 text-right font-bold text-slate-900">
                {fmtInt(cs?.total_tokens_used)}
                <span className="block text-[9.5px] font-normal text-slate-500">
                  In {fmtInt(cs?.prompt_tokens_total)} · Out {fmtInt(cs?.output_tokens_total)}
                </span>
              </td>
            </tr>
            <tr>
              <td className="py-1.5 text-slate-600 font-medium">Avg Tokens / Session</td>
              <td className="py-1.5 text-right font-bold text-slate-900">
                {fmtInt(cs?.avg_tokens_per_session)}
                <span className="text-[10px] font-normal text-slate-500 ml-1">
                  ({fmtInt(cs?.avg_tokens_per_question)}/q)
                </span>
              </td>
            </tr>
          </tbody>
        </table>

        <div className="mt-2 pt-2 border-t border-slate-100 flex items-center justify-between text-[9.5px] text-slate-500">
          <span className="flex items-center gap-1 font-medium">
            <Cpu className="w-3 h-3 text-sky-600" /> Vertex AI + Cloud Run · $1=₹{cs?.usd_to_inr ?? 93}
          </span>
          <span>
            TTS: {cs?.tts_paid_calls ?? 0} cloud / {cs?.tts_free_calls ?? 0} free
          </span>
        </div>
      </div>
    </section>
  );
}
