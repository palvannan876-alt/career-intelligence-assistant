import type { DocumentsOverview, ProviderStatus, RagTrace } from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

async function handleJson<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.detail) message = data.detail;
    } catch {
      // ignore non-JSON error
    }
    throw new Error(message);
  }
  return res.json() as Promise<T>;
}

export async function fetchDocumentsOverview(): Promise<DocumentsOverview> {
  const res = await fetch(`${API_BASE}/api/documents`, { cache: "no-store" });
  return handleJson<DocumentsOverview>(res);
}

export async function uploadResume(file: File): Promise<void> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${API_BASE}/api/documents/resume`, { method: "POST", body: form });
  await handleJson(res);
}

export async function uploadJobFile(file: File, title?: string): Promise<void> {
  const form = new FormData();
  form.append("file", file);
  if (title && title.trim()) {
    form.append("title", title.trim());
  }
  const res = await fetch(`${API_BASE}/api/documents/jobs/upload`, { method: "POST", body: form });
  await handleJson(res);
}

export async function pasteJobText(title: string, text: string): Promise<void> {
  const res = await fetch(`${API_BASE}/api/documents/jobs/paste`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title, text }),
  });
  await handleJson(res);
}

export async function deleteJob(jobId: string): Promise<void> {
  const res = await fetch(`${API_BASE}/api/documents/jobs/${encodeURIComponent(jobId)}`, {
    method: "DELETE",
  });
  await handleJson(res);
}

export async function loadSampleWorkspace(): Promise<DocumentsOverview> {
  const res = await fetch(`${API_BASE}/api/documents/load-sample`, { method: "POST" });
  return handleJson<DocumentsOverview>(res);
}

export async function fetchProviderSettings(): Promise<ProviderStatus> {
  const res = await fetch(`${API_BASE}/api/settings`, { cache: "no-store" });
  return handleJson<ProviderStatus>(res);
}

export async function updateProviderSettings(payload: {
  llm_provider?: string;
  openai_api_key?: string;
  gemini_api_key?: string;
  ollama_base_url?: string;
  chat_model?: string;
}): Promise<ProviderStatus> {
  const res = await fetch(`${API_BASE}/api/settings`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return handleJson<ProviderStatus>(res);
}

export async function streamChatQuery(params: {
  query: string;
  targetJobId: string | null;
  history: Array<{ role: "user" | "assistant"; content: string }>;
  onToken: (token: string) => void;
  onTrace: (trace: RagTrace) => void;
}): Promise<void> {
  const res = await fetch(`${API_BASE}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      query: params.query,
      target_job_id: params.targetJobId,
      history: params.history,
    }),
  });

  if (!res.ok || !res.body) {
    throw new Error(`Chat request failed (${res.status})`);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const events = buffer.split("\n\n");
    buffer = events.pop() || "";

    for (const rawEvent of events) {
      let eventType = "message";
      let dataLine = "";
      for (const line of rawEvent.split("\n")) {
        if (line.startsWith("event: ")) eventType = line.slice(7).trim();
        if (line.startsWith("data: ")) dataLine = line.slice(6);
      }
      if (!dataLine) continue;
      const parsed = JSON.parse(dataLine);
      if (eventType === "token" && parsed.content) {
        params.onToken(parsed.content);
      } else if (eventType === "trace") {
        params.onTrace(parsed as RagTrace);
      }
    }
  }
}
