"""SQLite-backed persistent document, chunk vector, and RAG trace store."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from app.models.schemas import ChunkMetadata, ChunkRecord, DocumentInfo, DocumentType, RagTrace


class CareerStore:
    """Persistent local store for parsed documents, embeddings, and RAG traces."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    doc_id TEXT PRIMARY KEY,
                    doc_type TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    job_id TEXT,
                    job_label TEXT,
                    sections_json TEXT NOT NULL,
                    chunk_count INTEGER NOT NULL,
                    word_count INTEGER NOT NULL,
                    skills_json TEXT NOT NULL,
                    required_skills_json TEXT NOT NULL,
                    preferred_skills_json TEXT NOT NULL,
                    raw_text TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS chunks (
                    chunk_id TEXT PRIMARY KEY,
                    doc_id TEXT NOT NULL,
                    doc_type TEXT NOT NULL,
                    job_id TEXT,
                    job_label TEXT,
                    section TEXT NOT NULL,
                    page INTEGER NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    token_estimate INTEGER NOT NULL,
                    text TEXT NOT NULL,
                    embedding_json TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_chunks_scope
                ON chunks (doc_type, job_id);

                CREATE TABLE IF NOT EXISTS traces (
                    request_id TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    def next_job_number(self) -> int:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT job_id FROM documents WHERE doc_type = 'jd' AND job_id IS NOT NULL"
            ).fetchall()
        max_num = 0
        for row in rows:
            raw = str(row["job_id"])
            if raw.startswith("job-") and raw[4:].isdigit():
                max_num = max(max_num, int(raw[4:]))
        return max_num + 1

    def save_document(
        self,
        *,
        doc: DocumentInfo,
        raw_text: str,
        chunks: list[ChunkRecord],
        embeddings: list[list[float]],
        replace_resume: bool = False,
    ) -> None:
        with self._connect() as conn:
            if replace_resume:
                old_ids = [
                    r["doc_id"]
                    for r in conn.execute("SELECT doc_id FROM documents WHERE doc_type = 'resume'").fetchall()
                ]
                for old_id in old_ids:
                    conn.execute("DELETE FROM chunks WHERE doc_id = ?", (old_id,))
                    conn.execute("DELETE FROM documents WHERE doc_id = ?", (old_id,))

            conn.execute(
                """
                INSERT INTO documents (
                    doc_id, doc_type, filename, job_id, job_label,
                    sections_json, chunk_count, word_count,
                    skills_json, required_skills_json, preferred_skills_json,
                    raw_text, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    doc.doc_id,
                    doc.doc_type,
                    doc.filename,
                    doc.job_id,
                    doc.job_label,
                    json.dumps(doc.sections),
                    doc.chunk_count,
                    doc.word_count,
                    json.dumps(doc.skills),
                    json.dumps(doc.required_skills),
                    json.dumps(doc.preferred_skills),
                    raw_text,
                    doc.created_at,
                ),
            )

            for chunk, vector in zip(chunks, embeddings, strict=True):
                conn.execute(
                    """
                    INSERT INTO chunks (
                        chunk_id, doc_id, doc_type, job_id, job_label,
                        section, page, chunk_index, token_estimate, text, embedding_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        chunk.chunk_id,
                        chunk.metadata.doc_id,
                        chunk.metadata.doc_type,
                        chunk.metadata.job_id,
                        chunk.metadata.job_label,
                        chunk.metadata.section,
                        chunk.metadata.page,
                        chunk.metadata.chunk_index,
                        chunk.metadata.token_estimate,
                        chunk.text,
                        json.dumps(vector),
                    ),
                )

    def delete_job(self, job_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM chunks WHERE doc_type = 'jd' AND job_id = ?", (job_id,))
            doc_cur = conn.execute("DELETE FROM documents WHERE doc_type = 'jd' AND job_id = ?", (job_id,))
            return (cur.rowcount + doc_cur.rowcount) > 0

    def list_documents(self) -> tuple[DocumentInfo | None, list[DocumentInfo]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM documents ORDER BY created_at ASC").fetchall()

        resume: DocumentInfo | None = None
        jobs: list[DocumentInfo] = []
        for row in rows:
            info = DocumentInfo(
                doc_id=row["doc_id"],
                doc_type=row["doc_type"],
                filename=row["filename"],
                job_id=row["job_id"],
                job_label=row["job_label"],
                sections=json.loads(row["sections_json"]),
                chunk_count=row["chunk_count"],
                word_count=row["word_count"],
                skills=json.loads(row["skills_json"]),
                required_skills=json.loads(row["required_skills_json"]),
                preferred_skills=json.loads(row["preferred_skills_json"]),
                created_at=row["created_at"],
            )
            if info.doc_type == "resume":
                resume = info
            else:
                jobs.append(info)
        return resume, jobs

    def get_chunks(
        self,
        *,
        doc_type: DocumentType | None = None,
        job_ids: Iterable[str] | None = None,
    ) -> list[tuple[ChunkRecord, list[float]]]:
        query = "SELECT * FROM chunks WHERE 1=1"
        params: list[str] = []

        if doc_type is not None:
            query += " AND doc_type = ?"
            params.append(doc_type)

        if job_ids is not None:
            id_list = list(job_ids)
            if not id_list:
                return []
            placeholders = ",".join("?" for _ in id_list)
            query += f" AND job_id IN ({placeholders})"
            params.extend(id_list)

        query += " ORDER BY chunk_index ASC"
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()

        results: list[tuple[ChunkRecord, list[float]]] = []
        for row in rows:
            record = ChunkRecord(
                chunk_id=row["chunk_id"],
                text=row["text"],
                metadata=ChunkMetadata(
                    doc_id=row["doc_id"],
                    doc_type=row["doc_type"],
                    job_id=row["job_id"],
                    job_label=row["job_label"],
                    section=row["section"],
                    page=row["page"],
                    chunk_index=row["chunk_index"],
                    token_estimate=row["token_estimate"],
                ),
            )
            results.append((record, json.loads(row["embedding_json"])))
        return results

    def save_trace(self, trace: RagTrace) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO traces (request_id, payload_json, created_at) VALUES (?, ?, ?)",
                (trace.request_id, trace.model_dump_json(), trace.created_at),
            )

    def get_trace(self, request_id: str) -> RagTrace | None:
        with self._connect() as conn:
            row = conn.execute("SELECT payload_json FROM traces WHERE request_id = ?", (request_id,)).fetchone()
        if not row:
            return None
        return RagTrace.model_validate_json(row["payload_json"])


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()
