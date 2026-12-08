"use client";

import { useCallback, useEffect, useState } from "react";
import { Activity, Cpu, Database, Settings, Sparkles } from "lucide-react";
import { ChatPanel } from "@/components/ChatPanel";
import { FitMatrix } from "@/components/FitMatrix";
import { SettingsModal } from "@/components/SettingsModal";
import { Sidebar } from "@/components/Sidebar";
import { TraceDrawer } from "@/components/TraceDrawer";
import {
  deleteJob,
  fetchDocumentsOverview,
  fetchProviderSettings,
  loadSampleWorkspace,
  pasteJobText,
  streamChatQuery,
  updateProviderSettings,
  uploadJobFile,
  uploadResume,
} from "@/lib/api";
import type { ChatTurn, DocumentsOverview, ProviderStatus, RagTrace } from "@/lib/types";

export default function HomePage() {
  const [overview, setOverview] = useState<DocumentsOverview>({
    resume: null,
    jobs: [],
    fit_summaries: [],
  });
  const [selectedJobId, setSelectedJobId] = useState<string | null>(null);
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [streaming, setStreaming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [traceOpen, setTraceOpen] = useState(true);
  const [activeTrace, setActiveTrace] = useState<RagTrace | null>(null);

  const [providerStatus, setProviderStatus] = useState<ProviderStatus | null>(null);
  const [settingsOpen, setSettingsOpen] = useState(false);

  const refresh = useCallback(async () => {
    try {
      const [docs, status] = await Promise.all([
        fetchDocumentsOverview(),
        fetchProviderSettings(),
      ]);
      setOverview(docs);
      setProviderStatus(status);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to connect to backend API.");
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  async function runDocAction(fn: () => Promise<void>) {
    setBusy(true);
    setError(null);
    try {
      await fn();
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Action failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleSend(query: string) {
    const userTurn: ChatTurn = {
      id: `u_${Date.now()}`,
      role: "user",
      content: query,
    };
    const assistantId = `a_${Date.now() + 1}`;
    const assistantTurn: ChatTurn = {
      id: assistantId,
      role: "assistant",
      content: "",
    };

    const history = turns.slice(-6).map((t) => ({ role: t.role, content: t.content }));
    setTurns((prev) => [...prev, userTurn, assistantTurn]);
    setStreaming(true);
    setError(null);

    try {
      await streamChatQuery({
        query,
        targetJobId: selectedJobId,
        history,
        onToken: (token) => {
          setTurns((prev) =>
            prev.map((t) => (t.id === assistantId ? { ...t, content: t.content + token } : t))
          );
        },
        onTrace: (trace) => {
          setActiveTrace(trace);
          setTurns((prev) =>
            prev.map((t) => (t.id === assistantId ? { ...t, trace } : t))
          );
        },
      });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Streaming chat failed";
      setError(msg);
      setTurns((prev) =>
        prev.map((t) =>
          t.id === assistantId ? { ...t, content: `Error: ${msg}` } : t
        )
      );
    } finally {
      setStreaming(false);
    }
  }

  return (
    <div className="flex h-screen flex-col overflow-hidden bg-[#090d16] text-slate-100">
      {/* Header */}
      <header className="flex h-14 shrink-0 items-center justify-between border-b border-slate-800/80 bg-[#0b101b] px-5">
        <div className="flex items-center gap-3">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-600/20 text-indigo-400 ring-1 ring-indigo-500/40">
            <Sparkles className="h-4 w-4" />
          </div>
          <div>
            <h1 className="text-sm font-semibold tracking-tight text-slate-100">
              Career Intelligence Assistant
            </h1>
            <p className="text-[11px] text-slate-400">
              Metadata-Scoped Hybrid RAG • Resume vs. Multi-JD Analysis
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          <button
            type="button"
            disabled={busy}
            onClick={() =>
              void runDocAction(async () => {
                await loadSampleWorkspace();
              })
            }
            className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-3 py-1.5 text-xs font-medium text-emerald-300 transition hover:bg-emerald-500/20 disabled:opacity-50"
          >
            <Database className="h-3.5 w-3.5" />
            Load Sample Demo
          </button>

          <button
            type="button"
            onClick={() => setSettingsOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800/70 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:border-indigo-500/50"
          >
            <Cpu className="h-3.5 w-3.5 text-indigo-400" />
            <span>{providerStatus?.active_provider || "auto"}</span>
            <Settings className="h-3 w-3 text-slate-400" />
          </button>

          <button
            type="button"
            onClick={() => setTraceOpen((v) => !v)}
            className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
              traceOpen
                ? "border-indigo-500/50 bg-indigo-500/15 text-indigo-200"
                : "border-slate-700 bg-slate-800/70 text-slate-300 hover:border-slate-600"
            }`}
          >
            <Activity className="h-3.5 w-3.5" />
            Trace
          </button>
        </div>
      </header>

      {error && (
        <div className="border-b border-rose-500/30 bg-rose-950/50 px-5 py-2 text-xs text-rose-200">
          {error}
        </div>
      )}

      {/* Main 3-Panel Body */}
      <div className="flex min-h-0 flex-1">
        <Sidebar
          resume={overview.resume}
          jobs={overview.jobs}
          fitSummaries={overview.fit_summaries}
          selectedJobId={selectedJobId}
          onSelectJob={setSelectedJobId}
          onUploadResume={(f) => runDocAction(() => uploadResume(f))}
          onUploadJobFile={(f, title) => runDocAction(() => uploadJobFile(f, title))}
          onPasteJob={(title, text) => runDocAction(() => pasteJobText(title, text))}
          onDeleteJob={(jid) =>
            runDocAction(async () => {
              await deleteJob(jid);
              if (selectedJobId === jid) setSelectedJobId(null);
            })
          }
          busy={busy}
        />

        <main className="flex min-w-0 flex-1 flex-col">
          <FitMatrix
            fitSummaries={overview.fit_summaries}
            selectedJobId={selectedJobId}
            onSelectJob={(jid) => setSelectedJobId(jid)}
          />
          <ChatPanel
            turns={turns}
            streaming={streaming}
            jobs={overview.jobs}
            selectedJobId={selectedJobId}
            onSend={handleSend}
            onInspectTrace={(trace) => {
              setActiveTrace(trace);
              setTraceOpen(true);
            }}
          />
        </main>

        <TraceDrawer
          trace={activeTrace}
          open={traceOpen}
          onClose={() => setTraceOpen(false)}
        />
      </div>

      <SettingsModal
        open={settingsOpen}
        status={providerStatus}
        onClose={() => setSettingsOpen(false)}
        onSave={async (payload) => {
          const updated = await updateProviderSettings(payload);
          setProviderStatus(updated);
        }}
      />
    </div>
  );
}
