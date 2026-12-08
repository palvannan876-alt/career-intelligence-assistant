"""Swappable LLM and embedding provider adapter (OpenAI, Gemini, Ollama, Local Extractive)."""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections.abc import AsyncIterator
from dataclasses import dataclass

import httpx

from app.config import Settings

LOCAL_EMBED_DIM = 256


@dataclass
class ProviderMetadata:
    provider: str
    chat_model: str
    embed_model: str


def get_provider_metadata(settings: Settings) -> ProviderMetadata:
    active = settings.resolve_active_provider()
    if active == "openai":
        return ProviderMetadata("openai", settings.openai_chat_model, settings.openai_embed_model)
    if active == "gemini":
        return ProviderMetadata("gemini", settings.gemini_chat_model, settings.gemini_embed_model)
    if active == "ollama":
        return ProviderMetadata("ollama", settings.ollama_chat_model, settings.ollama_embed_model)
    return ProviderMetadata("local_extractive", "extractive-rag-v1", "hashed-ngram-256d")


def _local_hashed_embedding(text: str, dim: int = LOCAL_EMBED_DIM) -> list[float]:
    """Deterministic normalized n-gram vector for zero-dependency local semantic+lexical search."""
    vec = [0.0] * dim
    tokens = re.findall(r"[a-z0-9+#.]+", text.lower())
    features: list[str] = list(tokens)
    for tok in tokens:
        if len(tok) >= 4:
            for i in range(len(tok) - 2):
                features.append(tok[i : i + 3])
    for i in range(len(tokens) - 1):
        features.append(f"{tokens[i]}_{tokens[i + 1]}")

    for feat in features:
        digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        raw = int.from_bytes(digest, "little")
        idx = raw % dim
        sign = 1.0 if ((raw >> 8) & 1) == 0 else -1.0
        vec[idx] += sign

    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 0:
        vec = [v / norm for v in vec]
    return vec


async def embed_texts(texts: list[str], settings: Settings) -> tuple[list[list[float]], str]:
    """Generate embeddings via the configured provider, falling back safely if local."""
    if not texts:
        return [], "none"

    active = settings.resolve_active_provider()
    if active == "openai" and settings.openai_api_key:
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    "https://api.openai.com/v1/embeddings",
                    headers={"Authorization": f"Bearer {settings.openai_api_key}"},
                    json={"model": settings.openai_embed_model, "input": texts},
                )
                resp.raise_for_status()
                data = resp.json()["data"]
                data.sort(key=lambda item: item["index"])
                return [item["embedding"] for item in data], f"openai:{settings.openai_embed_model}"
        except Exception:
            pass

    if active == "gemini" and settings.gemini_api_key:
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                requests_payload = [
                    {
                        "model": f"models/{settings.gemini_embed_model}",
                        "content": {"parts": [{"text": t}]},
                    }
                    for t in texts
                ]
                resp = await client.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_embed_model}:batchEmbedContents",
                    params={"key": settings.gemini_api_key},
                    json={"requests": requests_payload},
                )
                resp.raise_for_status()
                embeddings = resp.json().get("embeddings", [])
                if len(embeddings) == len(texts):
                    return [e["values"] for e in embeddings], f"gemini:{settings.gemini_embed_model}"
        except Exception:
            pass

    if active == "ollama":
        try:
            vectors: list[list[float]] = []
            async with httpx.AsyncClient(timeout=30.0) as client:
                for text in texts:
                    resp = await client.post(
                        f"{settings.ollama_base_url}/api/embeddings",
                        json={"model": settings.ollama_embed_model, "prompt": text},
                    )
                    resp.raise_for_status()
                    vectors.append(resp.json()["embedding"])
            return vectors, f"ollama:{settings.ollama_embed_model}"
        except Exception:
            pass

    return [_local_hashed_embedding(t) for t in texts], "local:hashed-ngram-256d"


async def stream_chat_completion(
    *,
    settings: Settings,
    system_prompt: str,
    messages: list[dict[str, str]],
    fallback_response: str,
) -> AsyncIterator[dict]:
    """Stream tokens from OpenAI, Gemini, Ollama, or deterministic grounded fallback."""
    meta = get_provider_metadata(settings)

    if meta.provider == "openai" and settings.openai_api_key:
        try:
            async for event in _stream_openai(settings, system_prompt, messages):
                yield event
            return
        except Exception as exc:
            yield {
                "type": "token",
                "content": f"> *OpenAI request failed ({exc}). Falling back to grounded local analysis.*\n\n",
            }

    if meta.provider == "gemini" and settings.gemini_api_key:
        try:
            async for event in _stream_gemini(settings, system_prompt, messages):
                yield event
            return
        except Exception as exc:
            yield {
                "type": "token",
                "content": f"> *Gemini request failed ({exc}). Falling back to grounded local analysis.*\n\n",
            }

    if meta.provider == "ollama":
        try:
            async for event in _stream_ollama(settings, system_prompt, messages):
                yield event
            return
        except Exception as exc:
            yield {
                "type": "token",
                "content": f"> *Ollama request failed ({exc}). Falling back to grounded local analysis.*\n\n",
            }

    # Deterministic local extractive mode streams cleanly in small chunks.
    words = fallback_response.split(" ")
    batch_size = 6
    for i in range(0, len(words), batch_size):
        piece = " ".join(words[i : i + batch_size])
        if i + batch_size < len(words):
            piece += " "
        yield {"type": "token", "content": piece}

    prompt_tokens = sum(len(m["content"].split()) for m in messages) + len(system_prompt.split())
    completion_tokens = int(len(words) * 1.3)
    yield {
        "type": "done",
        "provider": "local_extractive",
        "model": "extractive-rag-v1",
        "prompt_tokens": int(prompt_tokens * 1.3),
        "completion_tokens": completion_tokens,
    }


async def _stream_openai(
    settings: Settings,
    system_prompt: str,
    messages: list[dict[str, str]],
) -> AsyncIterator[dict]:
    payload = {
        "model": settings.openai_chat_model,
        "temperature": 0.2,
        "stream": True,
        "stream_options": {"include_usage": True},
        "messages": [{"role": "system", "content": system_prompt}, *messages],
    }
    prompt_tokens = 0
    completion_tokens = 0

    async with httpx.AsyncClient(timeout=60.0) as client:
        async with client.stream(
            "POST",
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {settings.openai_api_key}"},
            json=payload,
        ) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if not line.startswith("data: "):
                    continue
                raw = line[6:].strip()
                if raw == "[DONE]":
                    break
                data = json.loads(raw)
                if data.get("usage"):
                    prompt_tokens = data["usage"].get("prompt_tokens", prompt_tokens)
                    completion_tokens = data["usage"].get("completion_tokens", completion_tokens)
                choices = data.get("choices") or []
                if choices:
                    delta = choices[0].get("delta", {}).get("content")
                    if delta:
                        yield {"type": "token", "content": delta}

    yield {
        "type": "done",
        "provider": "openai",
        "model": settings.openai_chat_model,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
    }


async def _stream_gemini(
    settings: Settings,
    system_prompt: str,
    messages: list[dict[str, str]],
) -> AsyncIterator[dict]:
    contents = [
        {
            "role": "model" if m["role"] == "assistant" else "user",
            "parts": [{"text": m["content"]}],
        }
        for m in messages
    ]
    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": contents,
        "generationConfig": {"temperature": 0.2},
    }
    prompt_tokens = 0
    completion_tokens = 0

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.gemini_chat_model}:streamGenerateContent"
    )
    async with httpx.AsyncClient(timeout=60.0) as client:
        async with client.stream(
            "POST",
            url,
            params={"key": settings.gemini_api_key, "alt": "sse"},
            json=payload,
        ) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if not line.startswith("data: "):
                    continue
                raw = line[6:].strip()
                if not raw:
                    continue
                data = json.loads(raw)
                usage = data.get("usageMetadata") or {}
                if usage:
                    prompt_tokens = usage.get("promptTokenCount", prompt_tokens)
                    completion_tokens = usage.get("candidatesTokenCount", completion_tokens)
                candidates = data.get("candidates") or []
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    for part in parts:
                        text = part.get("text")
                        if text:
                            yield {"type": "token", "content": text}

    yield {
        "type": "done",
        "provider": "gemini",
        "model": settings.gemini_chat_model,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
    }


async def _stream_ollama(
    settings: Settings,
    system_prompt: str,
    messages: list[dict[str, str]],
) -> AsyncIterator[dict]:
    payload = {
        "model": settings.ollama_chat_model,
        "stream": True,
        "messages": [{"role": "system", "content": system_prompt}, *messages],
    }
    prompt_tokens = 0
    completion_tokens = 0

    async with httpx.AsyncClient(timeout=90.0) as client:
        async with client.stream(
            "POST",
            f"{settings.ollama_base_url}/api/chat",
            json=payload,
        ) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if not line.strip():
                    continue
                data = json.loads(line)
                content = data.get("message", {}).get("content")
                if content:
                    yield {"type": "token", "content": content}
                if data.get("done"):
                    prompt_tokens = data.get("prompt_eval_count", 0)
                    completion_tokens = data.get("eval_count", 0)

    yield {
        "type": "done",
        "provider": "ollama",
        "model": settings.ollama_chat_model,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
    }
