"use client";

import { useState } from "react";
import { KeyRound, X } from "lucide-react";
import type { ProviderStatus } from "@/lib/types";

interface SettingsModalProps {
  open: boolean;
  status: ProviderStatus | null;
  onClose: () => void;
  onSave: (payload: {
    llm_provider?: string;
    openai_api_key?: string;
    gemini_api_key?: string;
    ollama_base_url?: string;
    chat_model?: string;
  }) => Promise<void>;
}

export function SettingsModal({ open, status, onClose, onSave }: SettingsModalProps) {
  const [provider, setProvider] = useState(status?.configured_mode || "auto");
  const [openaiKey, setOpenaiKey] = useState("");
  const [geminiKey, setGeminiKey] = useState("");
  const [ollamaUrl, setOllamaUrl] = useState(status?.ollama_base_url || "http://localhost:11434");
  const [chatModel, setChatModel] = useState("");
  const [saving, setSaving] = useState(false);

  if (!open) return null;

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    try {
      await onSave({
        llm_provider: provider,
        openai_api_key: openaiKey.trim() || undefined,
        gemini_api_key: geminiKey.trim() || undefined,
        ollama_base_url: ollamaUrl.trim() || undefined,
        chat_model: chatModel.trim() || undefined,
      });
      onClose();
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
      <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-[#0d1320] p-5 shadow-2xl">
        <div className="mb-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <KeyRound className="h-4 w-4 text-indigo-400" />
            <h2 className="text-sm font-semibold text-slate-100">LLM & Embedding Provider</h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded p-1 text-slate-400 hover:bg-slate-800 hover:text-slate-100"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleSave} className="space-y-3 text-xs">
          <div>
            <label className="mb-1 block text-slate-400">Provider Mode</label>
            <select
              value={provider}
              onChange={(e) => setProvider(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 focus:border-indigo-500 focus:outline-none"
            >
              <option value="auto">Auto (use configured key, else Local Grounded)</option>
              <option value="openai">OpenAI (gpt-4o-mini + text-embedding-3-small)</option>
              <option value="gemini">Google Gemini (gemini-2.5-flash + text-embedding-004)</option>
              <option value="ollama">Local Ollama</option>
              <option value="local_extractive">Local Grounded Mode (Zero API key)</option>
            </select>
          </div>

          <div>
            <label className="mb-1 block text-slate-400">
              OpenAI API Key {status?.has_openai_key ? "(configured)" : ""}
            </label>
            <input
              type="password"
              value={openaiKey}
              onChange={(e) => setOpenaiKey(e.target.value)}
              placeholder="sk-..."
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 placeholder:text-slate-600 focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1 block text-slate-400">
              Gemini API Key {status?.has_gemini_key ? "(configured)" : ""}
            </label>
            <input
              type="password"
              value={geminiKey}
              onChange={(e) => setGeminiKey(e.target.value)}
              placeholder="AIza..."
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 placeholder:text-slate-600 focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1 block text-slate-400">Ollama Base URL</label>
            <input
              type="text"
              value={ollamaUrl}
              onChange={(e) => setOllamaUrl(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1 block text-slate-400">Override Chat Model (optional)</label>
            <input
              type="text"
              value={chatModel}
              onChange={(e) => setChatModel(e.target.value)}
              placeholder={status?.chat_model || "Default model"}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 placeholder:text-slate-600 focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg px-3 py-1.5 text-slate-400 hover:text-slate-200"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-indigo-600 px-4 py-1.5 font-semibold text-white hover:bg-indigo-500 disabled:opacity-50"
            >
              {saving ? "Saving..." : "Apply Settings"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
