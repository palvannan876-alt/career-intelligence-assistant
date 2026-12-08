"""Section-aware chunking with metadata tagging for resumes and job descriptions."""

from __future__ import annotations

import re
from uuid import uuid4

from app.models.schemas import ChunkMetadata, ChunkRecord, DocumentType

_SECTION_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"^(professional\s+)?summary$|^profile$|^objective$|^about(\s+me)?$", re.I), "Summary"),
    (re.compile(r"^(technical\s+)?skills$|^core\s+competencies$|^tech\s+stack$|^tools$", re.I), "Skills"),
    (re.compile(r"^(work\s+|professional\s+)?experience$|^employment(\s+history)?$", re.I), "Experience"),
    (re.compile(r"^(key\s+|selected\s+)?projects$", re.I), "Projects"),
    (re.compile(r"^education(\s+&\s+training)?$", re.I), "Education"),
    (re.compile(r"^certifications?$|^awards?$|^publications?$", re.I), "Certifications"),
    (re.compile(r"^(key\s+)?responsibilities$|^what\s+you.?ll\s+do$|^role\s+overview$|^the\s+role$", re.I), "Responsibilities"),
    (re.compile(r"^(required\s+|minimum\s+)?(qualifications|requirements)$|^must\s+have$|^what\s+we.?re\s+looking\s+for$", re.I), "Required Qualifications"),
    (re.compile(r"^(preferred|nice[- ]to[- ]have|bonus)\s*(qualifications|skills)?$", re.I), "Preferred Qualifications"),
    (re.compile(r"^about\s+(the\s+)?company$|^who\s+we\s+are$|^benefits$|^compensation$", re.I), "Company & Benefits"),
]


def detect_section_heading(line: str) -> str | None:
    """Return canonical section name if a line looks like a section heading."""
    cleaned = re.sub(r"^[#*\-\s]+|[:\s]+$", "", line.strip())
    if not cleaned or len(cleaned) > 60 or len(cleaned.split()) > 6:
        return None
    for pattern, canonical in _SECTION_PATTERNS:
        if pattern.match(cleaned):
            return canonical
    return None


def chunk_document(
    *,
    doc_id: str,
    doc_type: DocumentType,
    pages: list[tuple[int, str]],
    job_id: str | None = None,
    job_label: str | None = None,
    target_words: int = 240,
    overlap_words: int = 40,
) -> list[ChunkRecord]:
    """Split extracted document pages into section-aware, metadata-tagged chunks."""
    segments = _split_into_sections(pages)
    chunks: list[ChunkRecord] = []
    chunk_idx = 0

    for page_num, section_name, section_text in segments:
        blocks = _window_text(section_text, target_words=target_words, overlap_words=overlap_words)
        for block in blocks:
            prefix = f"[{job_label or doc_type.upper()} | Section: {section_name}]\n"
            full_text = f"{prefix}{block}"
            chunks.append(
                ChunkRecord(
                    chunk_id=f"{doc_id}_c{chunk_idx}_{uuid4().hex[:6]}",
                    text=full_text,
                    metadata=ChunkMetadata(
                        doc_id=doc_id,
                        doc_type=doc_type,
                        job_id=job_id,
                        job_label=job_label,
                        section=section_name,
                        page=page_num,
                        chunk_index=chunk_idx,
                        token_estimate=int(len(full_text.split()) * 1.3),
                    ),
                )
            )
            chunk_idx += 1

    return chunks


def _split_into_sections(pages: list[tuple[int, str]]) -> list[tuple[int, str, str]]:
    segments: list[tuple[int, str, str]] = []
    current_section = "Overview"
    current_lines: list[str] = []
    current_page = pages[0][0] if pages else 1

    for page_num, page_text in pages:
        for raw_line in page_text.split("\n"):
            line = raw_line.strip()
            heading = detect_section_heading(line)
            if heading:
                if current_lines:
                    body = "\n".join(current_lines).strip()
                    if body:
                        segments.append((current_page, current_section, body))
                    current_lines = []
                current_section = heading
                current_page = page_num
            else:
                if not current_lines:
                    current_page = page_num
                current_lines.append(raw_line)

    if current_lines:
        body = "\n".join(current_lines).strip()
        if body:
            segments.append((current_page, current_section, body))

    return segments


def _window_text(text: str, *, target_words: int, overlap_words: int) -> list[str]:
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    if not lines:
        return []

    total_words = sum(len(line.split()) for line in lines)
    if total_words <= target_words:
        return ["\n".join(lines)]

    chunks: list[str] = []
    start = 0
    while start < len(lines):
        word_count = 0
        end = start
        while end < len(lines):
            line_words = len(lines[end].split())
            if word_count > 0 and word_count + line_words > target_words:
                break
            word_count += line_words
            end += 1

        if end == start:
            end = start + 1

        chunks.append("\n".join(lines[start:end]))
        if end >= len(lines):
            break

        # Step back by overlap_words while ensuring forward progress.
        back_words = 0
        next_start = end
        while next_start > start + 1 and back_words < overlap_words:
            next_start -= 1
            back_words += len(lines[next_start].split())
        start = next_start

    return chunks
