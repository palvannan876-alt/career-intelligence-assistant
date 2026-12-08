"use client";

import { useState } from "react";
import { AlertTriangle, CheckCircle2, ChevronDown, ChevronUp, Sparkles } from "lucide-react";
import type { FitSummary } from "@/lib/types";

interface FitMatrixProps {
  fitSummaries: FitSummary[];
  selectedJobId: string | null;
  onSelectJob: (jobId: string) => void;
}

export function FitMatrix({ fitSummaries, selectedJobId, onSelectJob }: FitMatrixProps) {
  const [collapsed, setCollapsed] = useState(false);

  if (fitSummaries.length === 0) return null;

  const visible = selectedJobId
    ? fitSummaries.filter((f) => f.job_id === selectedJobId)
    : fitSummaries;

  return (
    <section className="shrink-0 border-b border-slate-800/80 bg-[#0b101b] px-5 py-3">
      <div className="flex items-center justify-between">
        <span className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-400">
          <Sparkles className="h-3.5 w-3.5 text-indigo-400" />
          Skill Fit & Gap Snapshot
        </span>
        <div className="flex items-center gap-3">
          <span className="text-[11px] text-slate-500">
            {selectedJobId ? "Scoped to selected role" : `Showing ${visible.length} roles`}
          </span>
          <button
            type="button"
            onClick={() => setCollapsed((v) => !v)}
            className="inline-flex items-center gap-1 rounded border border-slate-800 bg-slate-900/70 px-2 py-0.5 text-[11px] text-slate-300 hover:border-slate-700"
          >
            {collapsed ? (
              <>
                Expand <ChevronDown className="h-3 w-3" />
              </>
            ) : (
              <>
                Collapse <ChevronUp className="h-3 w-3" />
              </>
            )}
          </button>
        </div>
      </div>

      {!collapsed && (
        <div
          className={`mt-2.5 grid max-h-52 gap-2.5 overflow-y-auto pr-1 ${
            visible.length === 1 ? "grid-cols-1" : "grid-cols-1 md:grid-cols-3"
          }`}
        >
          {visible.map((fit) => {
            const barColor =
              fit.match_score >= 75
                ? "bg-emerald-500"
                : fit.match_score >= 50
                  ? "bg-amber-500"
                  : "bg-rose-500";

            return (
              <div
                key={fit.job_id}
                onClick={() => onSelectJob(fit.job_id)}
                className="cursor-pointer rounded-xl border border-slate-800 bg-slate-900/60 p-2.5 transition hover:border-indigo-500/40"
              >
                <div className="flex items-center justify-between gap-2">
                  <h3 className="truncate text-xs font-semibold text-slate-100">{fit.job_label}</h3>
                  <span className="shrink-0 text-xs font-bold text-slate-100">{fit.match_score}%</span>
                </div>

                <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
                  <div className={`h-full rounded-full ${barColor}`} style={{ width: `${fit.match_score}%` }} />
                </div>

                <p className="mt-1.5 line-clamp-2 text-[11px] text-slate-400">{fit.summary}</p>

                <div className="mt-2 flex flex-wrap gap-1">
                  {fit.matched_skills.slice(0, 4).map((s) => (
                    <span
                      key={`m-${s}`}
                      className="inline-flex items-center gap-1 rounded bg-emerald-500/10 px-1.5 py-0.5 text-[10px] text-emerald-300"
                    >
                      <CheckCircle2 className="h-2.5 w-2.5" />
                      {s}
                    </span>
                  ))}
                  {fit.missing_skills.slice(0, 3).map((s) => (
                    <span
                      key={`g-${s}`}
                      className="inline-flex items-center gap-1 rounded bg-rose-500/10 px-1.5 py-0.5 text-[10px] text-rose-300"
                    >
                      <AlertTriangle className="h-2.5 w-2.5" />
                      {s}
                    </span>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
