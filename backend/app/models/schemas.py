"""Pydantic schemas for documents, fit analysis, RAG traces, and chat."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

DocumentType = Literal["resume", "jd"]


class ChunkMetadata(BaseModel):
    doc_id: str
    doc_type: DocumentType
    job_id: str | None = None
    job_label: str | None = None
    section: str = "General"
    page: int = 1
    chunk_index: int = 0
    token_estimate: int = 0


class ChunkRecord(BaseModel):
    chunk_id: str
    text: str
    metadata: ChunkMetadata


class DocumentInfo(BaseModel):
    doc_id: str
    doc_type: DocumentType
    filename: str
    job_id: str | None = None
    job_label: str | None = None
    sections: list[str] = Field(default_factory=list)
    chunk_count: int = 0
    word_count: int = 0
    skills: list[str] = Field(default_factory=list)
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    created_at: str


class FitSummary(BaseModel):
    job_id: str
    job_label: str
    match_score: int = Field(ge=0, le=100)
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    preferred_matched: list[str] = Field(default_factory=list)
    preferred_missing: list[str] = Field(default_factory=list)
    summary: str = ""


class DocumentsOverviewResponse(BaseModel):
    resume: DocumentInfo | None = None
    jobs: list[DocumentInfo] = Field(default_factory=list)
    fit_summaries: list[FitSummary] = Field(default_factory=list)


class JobPasteRequest(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    text: str = Field(min_length=20)


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    target_job_id: str | None = None
    history: list[ChatMessage] = Field(default_factory=list)


class RetrievedChunkTrace(BaseModel):
    chunk_id: str
    doc_type: DocumentType
    job_id: str | None = None
    job_label: str | None = None
    section: str
    page: int
    dense_score: float
    bm25_score: float
    rrf_score: float
    snippet: str


class GuardrailCheck(BaseModel):
    name: str
    passed: bool
    detail: str


class RagTrace(BaseModel):
    request_id: str
    query: str
    resolved_job_ids: list[str] = Field(default_factory=list)
    intent: str
    provider: str
    model: str
    retrieval_ms: float
    llm_ms: float
    total_ms: float
    prompt_tokens: int = 0
    completion_tokens: int = 0
    chunks: list[RetrievedChunkTrace] = Field(default_factory=list)
    guardrails: list[GuardrailCheck] = Field(default_factory=list)
    created_at: str


class RuntimeSettingsUpdate(BaseModel):
    llm_provider: str | None = None
    openai_api_key: str | None = None
    gemini_api_key: str | None = None
    ollama_base_url: str | None = None
    chat_model: str | None = None


class ProviderStatusResponse(BaseModel):
    configured_mode: str
    active_provider: str
    chat_model: str
    embed_model: str
    has_openai_key: bool
    has_gemini_key: bool
    ollama_base_url: str
