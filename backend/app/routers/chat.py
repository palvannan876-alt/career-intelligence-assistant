"""Conversational RAG streaming and observability trace endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.config import get_settings
from app.dependencies import get_store
from app.models.schemas import ChatRequest, RagTrace
from app.services.chat_engine import stream_rag_chat

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat")
async def chat_stream(req: ChatRequest) -> StreamingResponse:
    store = get_store()
    settings = get_settings()
    return StreamingResponse(
        stream_rag_chat(req=req, store=store, settings=settings),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/traces/{request_id}", response_model=RagTrace)
async def get_trace(request_id: str) -> RagTrace:
    store = get_store()
    trace = store.get_trace(request_id)
    if trace is None:
        raise HTTPException(status_code=404, detail=f"Trace '{request_id}' not found.")
    return trace
