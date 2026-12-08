export type DocumentType = "resume" | "jd";

export interface DocumentInfo {
  doc_id: string;
  doc_type: DocumentType;
  filename: string;
  job_id: string | null;
  job_label: string | null;
  sections: string[];
  chunk_count: number;
  word_count: number;
  skills: string[];
  required_skills: string[];
  preferred_skills: string[];
  created_at: string;
}

export interface FitSummary {
  job_id: string;
  job_label: string;
  match_score: number;
  matched_skills: string[];
  missing_skills: string[];
  preferred_matched: string[];
  preferred_missing: string[];
  summary: string;
}

export interface DocumentsOverview {
  resume: DocumentInfo | null;
  jobs: DocumentInfo[];
  fit_summaries: FitSummary[];
}

export interface RetrievedChunkTrace {
  chunk_id: string;
  doc_type: DocumentType;
  job_id: string | null;
  job_label: string | null;
  section: string;
  page: number;
  dense_score: number;
  bm25_score: number;
  rrf_score: number;
  snippet: string;
}

export interface GuardrailCheck {
  name: string;
  passed: boolean;
  detail: string;
}

export interface RagTrace {
  request_id: string;
  query: string;
  resolved_job_ids: string[];
  intent: string;
  provider: string;
  model: string;
  retrieval_ms: number;
  llm_ms: number;
  total_ms: number;
  prompt_tokens: number;
  completion_tokens: number;
  chunks: RetrievedChunkTrace[];
  guardrails: GuardrailCheck[];
  created_at: string;
}

export interface ProviderStatus {
  configured_mode: string;
  active_provider: string;
  chat_model: string;
  embed_model: string;
  has_openai_key: boolean;
  has_gemini_key: boolean;
  ollama_base_url: string;
}

export interface ChatTurn {
  id: string;
  role: "user" | "assistant";
  content: string;
  trace?: RagTrace;
}
