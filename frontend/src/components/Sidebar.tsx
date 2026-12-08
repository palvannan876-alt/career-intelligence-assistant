"use client";

import { useRef, useState } from "react";
import { Briefcase, FileText, Layers, Plus, Trash2, Upload } from "lucide-react";
import type { DocumentInfo, FitSummary } from "@/lib/types";

interface SidebarProps {
  resume: DocumentInfo | null;
  jobs: DocumentInfo[];
  fitSummaries: FitSummary[];
  selectedJobId: string | null;
  onSelectJob: (jobId: string | null) => void;
  onUploadResume: (file: File) => Promise<void>;
  onUploadJobFile: (file: File, title?: string) => Promise<void>;
  onPasteJob: (title: string, text: string) => Promise<void>;
  onDeleteJob: (jobId: string) => Promise<void>;
  busy: boolean;
}

export function Sidebar({
  resume,
  jobs,
  fitSummaries,
  selectedJobId,
  onSelectJob,
  onUploadResume,
  onUploadJobFile,
  onPasteJob,
  onDeleteJob,
  busy,
}: SidebarProps) {
  const resumeInputRef = useRef<HTMLInputElement>(null);
  const jobInputRef = useRef<HTMLInputElement>(null);

  const [showPaste, setShowPaste] = useState(false);
  const [pasteTitle, setPasteTitle] = useState("");
  const [pasteText, setPasteText] = useState("");

  const fitByJob = new Map(fitSummaries.map((f) => [f.job_id, f]));

  async function handlePasteSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!pasteTitle.trim() || pasteText.trim().length < 20) return;
    await onPasteJob(pasteTitle.trim(), pasteText.trim());
    setPasteTitle("");
    setPasteText("");
    setShowPaste(false);
  }

  return (
    <aside className="flex h-full w-80 shrink-0 flex-col border-r border-slate-800/80 bg-[#0d1320]">
      {/* Resume Section */}
      <div className="border-b border-slate-800/80 p-4">
        <div className="mb-2.5 flex items-center justify-between">
          <span className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
            <FileText className="h-3.5 w-3.5 text-indigo-400" />
            Candidate Resume
          </span>
          <button
            type="button"
            disabled={busy}
            onClick={() => resumeInputRef.current?.click()}
            className="inline-flex items-center gap-1 rounded-md border border-slate-700 bg-slate-800/80 px-2.5 py-1 text-xs font-medium text-slate-200 transition hover:border-indigo-500/60 hover:bg-slate-800 disabled:opacity-50"
          >
            <Upload className="h-3 w-3" />
            {resume ? "Replace" : "Upload"}
          </button>
          <input
            ref={resumeInputRef}
            type="file"
            accept=".pdf,.docx,.txt,.md"
            className="hidden"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) void onUploadResume(f);
              e.target.value = "";
            }}
          />
        </div>

        {resume ? (
          <div className="rounded-lg border border-indigo-500/30 bg-indigo-950/20 p-3">
            <div className="truncate text-sm font-medium text-slate-100">{resume.filename}</div>
            <div className="mt-1 flex items-center gap-2 text-xs text-slate-400">
              <span>{resume.word_count} words</span>
              <span>•</span>
              <span>{resume.chunk_count} chunks</span>
            </div>
            {resume.skills.length > 0 && (
              <div className="mt-2.5 flex flex-wrap gap-1">
                {resume.skills.slice(0, 8).map((skill) => (
                  <span
                    key={skill}
                    className="rounded bg-slate-800/90 px-1.5 py-0.5 text-[11px] text-indigo-200"
                  >
                    {skill}
                  </span>
                ))}
                {resume.skills.length > 8 && (
                  <span className="px-1 text-[11px] text-slate-400">
                    +{resume.skills.length - 8}
                  </span>
                )}
              </div>
            )}
          </div>
        ) : (
          <button
            type="button"
            disabled={busy}
            onClick={() => resumeInputRef.current?.click()}
            className="flex w-full flex-col items-center justify-center rounded-lg border border-dashed border-slate-700 bg-slate-900/40 px-4 py-5 text-center transition hover:border-indigo-500/60 hover:bg-slate-900/70"
          >
            <Upload className="mb-1.5 h-5 w-5 text-slate-400" />
            <span className="text-xs font-medium text-slate-200">Upload Resume</span>
            <span className="mt-0.5 text-[11px] text-slate-500">PDF, DOCX, TXT, MD</span>
          </button>
        )}
      </div>

      {/* Job Postings Section */}
      <div className="flex min-h-0 flex-1 flex-col p-4">
        <div className="mb-2.5 flex items-center justify-between">
          <span className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
            <Briefcase className="h-3.5 w-3.5 text-emerald-400" />
            Job Postings ({jobs.length})
          </span>
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              disabled={busy}
              onClick={() => jobInputRef.current?.click()}
              title="Upload JD file"
              className="inline-flex items-center gap-1 rounded-md border border-slate-700 bg-slate-800/80 px-2 py-1 text-xs text-slate-200 transition hover:border-emerald-500/60 disabled:opacity-50"
            >
              <Upload className="h-3 w-3" />
              File
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => setShowPaste((v) => !v)}
              title="Paste JD text"
              className="inline-flex items-center gap-1 rounded-md border border-slate-700 bg-slate-800/80 px-2 py-1 text-xs text-slate-200 transition hover:border-emerald-500/60 disabled:opacity-50"
            >
              <Plus className="h-3 w-3" />
              Paste
            </button>
            <input
              ref={jobInputRef}
              type="file"
              accept=".pdf,.docx,.txt,.md"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) void onUploadJobFile(f);
                e.target.value = "";
              }}
            />
          </div>
        </div>

        {showPaste && (
          <form
            onSubmit={handlePasteSubmit}
            className="mb-3 space-y-2 rounded-lg border border-slate-700 bg-slate-900/90 p-2.5"
          >
            <input
              type="text"
              placeholder="Role title (e.g. FDE AI Engineer)"
              value={pasteTitle}
              onChange={(e) => setPasteTitle(e.target.value)}
              className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-100 placeholder:text-slate-500 focus:border-indigo-500 focus:outline-none"
              required
            />
            <textarea
              rows={4}
              placeholder="Paste job description text (min 20 chars)..."
              value={pasteText}
              onChange={(e) => setPasteText(e.target.value)}
              className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-100 placeholder:text-slate-500 focus:border-indigo-500 focus:outline-none"
              required
            />
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowPaste(false)}
                className="rounded px-2 py-1 text-xs text-slate-400 hover:text-slate-200"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={busy}
                className="rounded bg-indigo-600 px-2.5 py-1 text-xs font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
              >
                Add Job
              </button>
            </div>
          </form>
        )}

        <div className="flex-1 space-y-2 overflow-y-auto pr-1">
          {jobs.length > 0 && (
            <button
              type="button"
              onClick={() => onSelectJob(null)}
              className={`flex w-full items-center justify-between rounded-lg border px-3 py-2 text-left text-xs transition ${
                selectedJobId === null
                  ? "border-indigo-500/60 bg-indigo-950/40 text-indigo-100"
                  : "border-slate-800 bg-slate-900/40 text-slate-300 hover:border-slate-700"
              }`}
            >
              <span className="flex items-center gap-2 font-medium">
                <Layers className="h-3.5 w-3.5 text-indigo-400" />
                Compare All Jobs
              </span>
              <span className="text-[11px] text-slate-400">{jobs.length} active</span>
            </button>
          )}

          {jobs.map((job) => {
            const jid = job.job_id || job.doc_id;
            const fit = fitByJob.get(jid);
            const score = fit?.match_score ?? 0;
            const isSelected = selectedJobId === jid;
            const badgeColor =
              score >= 75
                ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/30"
                : score >= 50
                  ? "bg-amber-500/15 text-amber-300 border-amber-500/30"
                  : "bg-rose-500/15 text-rose-300 border-rose-500/30";

            return (
              <div
                key={jid}
                className={`group rounded-lg border p-2.5 transition ${
                  isSelected
                    ? "border-indigo-500/60 bg-indigo-950/30"
                    : "border-slate-800 bg-slate-900/40 hover:border-slate-700"
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <button
                    type="button"
                    onClick={() => onSelectJob(jid)}
                    className="min-w-0 flex-1 text-left"
                  >
                    <div className="truncate text-xs font-semibold text-slate-100">
                      {job.job_label || job.filename}
                    </div>
                    <div className="mt-1 flex items-center gap-2 text-[11px] text-slate-400">
                      <span>{job.word_count} words</span>
                      <span>•</span>
                      <span>{job.chunk_count} chunks</span>
                    </div>
                  </button>
                  <div className="flex items-center gap-1.5">
                    {resume && (
                      <span className={`rounded border px-1.5 py-0.5 text-[11px] font-semibold ${badgeColor}`}>
                        {score}%
                      </span>
                    )}
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => void onDeleteJob(jid)}
                      title="Remove job"
                      className="rounded p-1 text-slate-500 opacity-0 transition hover:bg-slate-800 hover:text-rose-400 group-hover:opacity-100"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              </div>
            );
          })}

          {jobs.length === 0 && (
            <div className="rounded-lg border border-dashed border-slate-800 px-3 py-6 text-center text-xs text-slate-500">
              No job postings yet. Upload or paste one, or click <strong className="text-slate-300">Load Sample Demo</strong> above.
            </div>
          )}
        </div>
      </div>
    </aside>
  );
}
