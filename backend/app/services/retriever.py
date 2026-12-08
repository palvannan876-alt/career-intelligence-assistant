"""Metadata-scoped hybrid retrieval (Dense Cosine + BM25 + Reciprocal Rank Fusion)."""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

from app.models.schemas import ChunkRecord, DocumentType
from app.services.vector_store import CareerStore


@dataclass
class ScoredChunk:
    chunk: ChunkRecord
    dense_score: float
    bm25_score: float
    rrf_score: float


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9+#.]+", text.lower())


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def _compute_bm25_scores(query_tokens: list[str], docs_tokens: list[list[str]]) -> list[float]:
    if not docs_tokens or not query_tokens:
        return [0.0] * len(docs_tokens)

    k1 = 1.5
    b = 0.75
    n_docs = len(docs_tokens)
    avgdl = sum(len(d) for d in docs_tokens) / max(n_docs, 1)

    df: Counter[str] = Counter()
    tfs: list[Counter[str]] = []
    for doc_tokens in docs_tokens:
        counts = Counter(doc_tokens)
        tfs.append(counts)
        for term in counts:
            df[term] += 1

    scores: list[float] = []
    for idx, doc_tokens in enumerate(docs_tokens):
        dl = len(doc_tokens)
        score = 0.0
        for term in query_tokens:
            tf = tfs[idx].get(term, 0)
            if tf == 0:
                continue
            n_q = df.get(term, 0)
            idf = math.log((n_docs - n_q + 0.5) / (n_q + 0.5) + 1.0)
            denom = tf + k1 * (1.0 - b + b * (dl / max(avgdl, 1.0)))
            score += idf * ((tf * (k1 + 1.0)) / max(denom, 1e-9))
        scores.append(score)
    return scores


def search_pool(
    *,
    store: CareerStore,
    query_text: str,
    query_embedding: list[float],
    doc_type: DocumentType,
    job_ids: list[str] | None = None,
    top_k: int = 5,
    rrf_k: int = 60,
) -> list[ScoredChunk]:
    """Run hybrid dense + BM25 search scoped strictly to doc_type and optional job_ids."""
    items = store.get_chunks(doc_type=doc_type, job_ids=job_ids)
    if not items:
        return []

    query_tokens = _tokenize(query_text)
    docs_tokens = [_tokenize(chunk.text) for chunk, _ in items]
    bm25_scores = _compute_bm25_scores(query_tokens, docs_tokens)
    dense_scores = [_cosine_similarity(query_embedding, vec) for _, vec in items]

    dense_ranks = _rank_indices(dense_scores)
    bm25_ranks = _rank_indices(bm25_scores)

    scored: list[ScoredChunk] = []
    for idx, (chunk, _) in enumerate(items):
        rrf = (1.0 / (rrf_k + dense_ranks[idx])) + (1.0 / (rrf_k + bm25_ranks[idx]))
        scored.append(
            ScoredChunk(
                chunk=chunk,
                dense_score=round(dense_scores[idx], 4),
                bm25_score=round(bm25_scores[idx], 4),
                rrf_score=round(rrf, 5),
            )
        )

    scored.sort(key=lambda item: item.rrf_score, reverse=True)
    return scored[:top_k]


def _rank_indices(scores: list[float]) -> dict[int, int]:
    order = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
    return {idx: rank + 1 for rank, idx in enumerate(order)}
