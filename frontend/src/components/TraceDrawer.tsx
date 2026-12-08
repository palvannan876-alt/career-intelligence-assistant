"use client";

import { Activity, CheckCircle2, ShieldAlert, X } from "lucide-react";
import type { RagTrace } from "@/lib/types";

interface TraceDrawerProps {
  trace: RagTrace | null;
  open: boolean;
  onClose: () => void;
}

export function TraceDrawer({ trace, open, onClose }: TraceDrawerProps) {
  if (!open) return null;

  return (
    <aside className="flex h-full w-96 shrink-0 flex-col border-l border-slate-800/80 bg-[#0d1320]">
      <div className="flex items-center justify-between border-b border-slate-800/80 px-4 py-3">
        <div className="flex items-center gap-2">
          <Activity className="h-4 w-4 text-indigo-400" />
          <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-200">
            RAG Trace Inspector
          </h2>
        </div>
        <button
          type="button"
          onClick={onClose}
          className="rounded p-1 text-slate-400 hover:bg-slate-800 hover:text-slate-100"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {!trace ? (
        <div className="p-5 text-xs text-slate-500">
          Send a chat message to inspect metadata filters, hybrid retrieval scores, latency, and guardrail checks.
        </div>
      ) : (
        <div className="flex-1 space-y-4 overflow-y-auto p-4 text-xs">
          {/* Summary Metrics */}
          <div className="grid grid-cols-3 gap-2">
            <div className="rounded-lg border border-slate-800 bg-slate-900/70 p-2.5">
              <div className="text-[10px] text-slate-400">Retrieval</div>
              <div className="mt-0.5 font-semibold text-slate-100">{trace.retrieval_ms} ms</div>
            </div>
            <div className="rounded-lg border border-slate-800 bg-slate-900/70 p-2.5">
              <div className="text-[10px] text-slate-400">Generation</div>
              <div className="mt-0.5 font-semibold text-slate-100">{trace.llm_ms} ms</div>
            </div>
            <div className="rounded-lg border border-slate-800 bg-slate-900/70 p-2.5">
              <div className="text-[10px] text-slate-400">Tokens</div>
              <div className="mt-0.5 font-semibold text-slate-100">
                {trace.prompt_tokens + trace.completion_tokens}
              </div>
            </div>
          </div>

          <div className="space-y-1.5 rounded-lg border border-slate-800 bg-slate-900/50 p-3">
            <div className="flex justify-between">
              <span className="text-slate-400">Request ID</span>
              <span className="font-mono text-slate-200">{trace.request_id}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Intent</span>
              <span className="rounded bg-indigo-500/15 px-1.5 py-0.5 text-indigo-300">{trace.intent}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Job Scope Filter</span>
              <span className="font-medium text-emerald-300">
                {trace.resolved_job_ids.join(", ") || "none"}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Provider / Model</span>
              <span className="text-slate-200">
                {trace.provider} ({trace.model})
              </span>
            </div>
          </div>

          {/* Guardrails */}
          <div>
            <h3 className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Guardrail Checks
            </h3>
            <div className="space-y-1.5">
              {trace.guardrails.map((g) => (
                <div
                  key={g.name}
                  className="flex items-start gap-2 rounded-lg border border-slate-800 bg-slate-900/50 p-2.5"
                >
                  {g.passed ? (
                    <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-400" />
                  ) : (
                    <ShieldAlert className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-400" />
                  )}
                  <div>
                    <div className="font-medium text-slate-200">{g.name}</div>
                    <div className="text-[11px] text-slate-400">{g.detail}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Retrieved Chunks */}
          <div>
            <h3 className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Retrieved Chunks ({trace.chunks.length})
            </h3>
            <div className="space-y-2">
              {trace.chunks.map((c) => (
                <div
                  key={c.chunk_id}
                  className="rounded-lg border border-slate-800 bg-slate-900/60 p-2.5"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="truncate font-semibold text-indigo-300">
                      {c.doc_type === "resume" ? "Resume" : c.job_label || c.job_id} • {c.section}
                    </span>
                    <span className="shrink-0 rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-300">
                      RRF {c.rrf_score}
                    </span>
                  </div>
                  <div className="mt-1 flex gap-3 text-[10px] text-slate-400">
                    <span>Dense: {c.dense_score}</span>
                    <span>BM25: {c.bm25_score}</span>
                    <span>Page {c.page}</span>
                  </div>
                  <p className="mt-1.5 line-clamp-4 text-[11px] leading-relaxed text-slate-300">
                    {c.snippet}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </aside>
  );
}
