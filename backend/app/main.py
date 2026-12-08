"""FastAPI application entrypoint for Career Intelligence Assistant."""

from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings, update_runtime_settings
from app.models.schemas import ProviderStatusResponse, RuntimeSettingsUpdate
from app.routers import chat, documents
from app.services.llm_provider import get_provider_metadata

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

app = FastAPI(
    title="Career Intelligence Assistant API",
    version="1.0.0",
    description="Metadata-scoped hybrid RAG assistant for resume vs. job description analysis.",
)

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents.router)
app.include_router(chat.router)


def _provider_status() -> ProviderStatusResponse:
    cfg = get_settings()
    meta = get_provider_metadata(cfg)
    return ProviderStatusResponse(
        configured_mode=cfg.llm_provider,
        active_provider=meta.provider,
        chat_model=meta.chat_model,
        embed_model=meta.embed_model,
        has_openai_key=bool(cfg.openai_api_key.strip()),
        has_gemini_key=bool(cfg.gemini_api_key.strip()),
        ollama_base_url=cfg.ollama_base_url,
    )


@app.get("/api/health")
async def health() -> dict:
    status = _provider_status()
    return {"status": "ok", "provider": status.model_dump()}


@app.get("/api/settings", response_model=ProviderStatusResponse)
async def read_settings() -> ProviderStatusResponse:
    return _provider_status()


@app.put("/api/settings", response_model=ProviderStatusResponse)
async def write_settings(payload: RuntimeSettingsUpdate) -> ProviderStatusResponse:
    update_runtime_settings(
        llm_provider=payload.llm_provider,
        openai_api_key=payload.openai_api_key,
        gemini_api_key=payload.gemini_api_key,
        ollama_base_url=payload.ollama_base_url,
        chat_model=payload.chat_model,
    )
    return _provider_status()
