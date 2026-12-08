"use client";

import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Activity, Bot, Send, Sparkles, User } from "lucide-react";
import type { ChatTurn, DocumentInfo, RagTrace } from "@/lib/types";

interface ChatPanelProps {
  turns: ChatTurn[];
  streaming: boolean;
  jobs: DocumentInfo[];
  selectedJobId: string | null;
  onSend: (query: string) => Promise<void>;
  onInspectTrace: (trace: RagTrace) => void;
}

const STARTER_PROMPTS = [
  "What skills am I missing for Job #2?",
  "How does my experience align with Job #1?",
  "Compare my fit across all uploaded jobs",
  "Generate 5 targeted interview prep questions for my gaps in Job #2",
];

export function ChatPanel({
  turns,
  streaming,
  jobs,
  selectedJobId,
  onSend,
  onInspectTrace,
}: ChatPanelProps) {
  const [input, setInput] = useState("");
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [turns, streaming]);

  const activeJobLabel =
    selectedJobId === null
      ? "All Uploaded Jobs"
      : jobs.find((j) => j.job_id === selectedJobId)?.job_label || selectedJobId;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || streaming) return;
    setInput("");
    await onSend(trimmed);
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col bg-[#090d16]">
      <div className="flex-1 space-y-5 overflow-y-auto px-6 py-5">
        {turns.length === 0 ? (
          <div className="mx-auto mt-8 max-w-2xl rounded-2xl border border-slate-800/80 bg-[#0d1320] p-6 text-center">
            <div className="mx-auto mb-3 flex h-11 w-11 items-center justify-center rounded-xl bg-indigo-500/15 text-indigo-400">
              <Sparkles className="h-5 w-5" />
            </div>
            <h2 className="text-base font-semibold text-slate-100">
              Ask grounded questions about your resume & target roles
            </h2>
            <p className="mt-1.5 text-xs leading-relaxed text-slate-400">
              Every query runs metadata-scoped Hybrid Search (Dense Vectors + BM25 + RRF) across your
              resume and the targeted job posting, with live RAG trace observability.
            </p>
            <div className="mt-5 grid gap-2 text-left sm:grid-cols-2">
              {STARTER_PROMPTS.map((prompt) => (
                <button
                  key={prompt}
                  type="button"
                  disabled={streaming}
                  onClick={() => void onSend(prompt)}
                  className="rounded-xl border border-slate-800 bg-slate-900/70 px-3.5 py-2.5 text-xs text-slate-200 transition hover:border-indigo-500/50 hover:bg-slate-900"
                >
                  {prompt}
                </button>
              ))}
            </div>
          </div>
        ) : (
          turns.map((turn) => (
            <div
              key={turn.id}
              className={`mx-auto flex max-w-3xl gap-3 ${
                turn.role === "user" ? "justify-end" : "justify-start"
              }`}
            >
              {turn.role === "assistant" && (
                <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-indigo-500/20 text-indigo-300">
                  <Bot className="h-4 w-4" />
                </div>
              )}

              <div
                className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm ${
                  turn.role === "user"
                    ? "bg-indigo-600 text-white"
                    : "border border-slate-800 bg-[#0f1626] text-slate-200"
                }`}
              >
                {turn.role === "user" ? (
                  <p className="whitespace-pre-wrap">{turn.content}</p>
                ) : (
                  <div className="markdown-body text-sm">
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>
                      {turn.content || (streaming ? "_Retrieving & analyzing..._" : "")}
                    </ReactMarkdown>
                  </div>
                )}

                {turn.role === "assistant" && turn.trace && (
                  <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-slate-800/80 pt-2 text-[11px] text-slate-400">
                    <span>
                      Scope: <strong className="text-slate-300">{turn.trace.resolved_job_ids.join(", ") || "none"}</strong> •{" "}
                      {turn.trace.total_ms} ms • {turn.trace.provider}
                    </span>
                    <button
                      type="button"
                      onClick={() => onInspectTrace(turn.trace!)}
                      className="inline-flex items-center gap-1 rounded-md border border-indigo-500/30 bg-indigo-500/10 px-2 py-0.5 text-[11px] font-medium text-indigo-300 hover:bg-indigo-500/20"
                    >
                      <Activity className="h-3 w-3" />
                      Inspect RAG Trace ({turn.trace.chunks.length} chunks)
                    </button>
                  </div>
                )}
              </div>

              {turn.role === "user" && (
                <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-slate-800 text-slate-300">
                  <User className="h-4 w-4" />
                </div>
              )}
            </div>
          ))
        )}
        <div ref={endRef} />
      </div>

      {/* Composer */}
      <div className="border-t border-slate-800/80 bg-[#0b101b] px-6 py-3.5">
        <form onSubmit={handleSubmit} className="mx-auto max-w-3xl">
          <div className="mb-1.5 flex items-center justify-between text-[11px] text-slate-400">
            <span>
              Active filter: <strong className="text-indigo-300">{activeJobLabel}</strong>
            </span>
            <span>Mention &quot;Job #1&quot;, &quot;Job #2&quot;, or &quot;compare&quot; to override scope</span>
          </div>
          <div className="flex items-center gap-2 rounded-xl border border-slate-700/80 bg-[#0f1626] p-1.5 focus-within:border-indigo-500/70">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about skill gaps, experience alignment, or interview prep..."
              className="flex-1 bg-transparent px-2.5 py-1.5 text-sm text-slate-100 placeholder:text-slate-500 focus:outline-none"
            />
            <button
              type="submit"
              disabled={streaming || !input.trim()}
              className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-indigo-500 disabled:opacity-40"
            >
              <Send className="h-3.5 w-3.5" />
              {streaming ? "Thinking..." : "Ask"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
