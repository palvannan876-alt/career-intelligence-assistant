"""Document text extraction for PDF, DOCX, TXT, and Markdown files."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

from docx import Document as DocxDocument
from pypdf import PdfReader

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}


def extract_pages_from_bytes(filename: str, raw_bytes: bytes) -> list[tuple[int, str]]:
    """Extract cleaned (page_number, text) tuples from supported document formats."""
    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise ValueError(f"Unsupported file type '{ext}'. Supported formats: {supported}.")

    if not raw_bytes:
        raise ValueError(f"Uploaded file '{filename}' is empty.")

    if ext == ".pdf":
        pages = _extract_pdf(raw_bytes)
    elif ext == ".docx":
        pages = _extract_docx(raw_bytes)
    else:
        pages = _extract_plain_text(raw_bytes)

    cleaned = [(page_num, _normalize_text(text)) for page_num, text in pages if _normalize_text(text)]
    if not cleaned:
        raise ValueError(
            f"No readable text could be extracted from '{filename}'. "
            "If this is a scanned image-only PDF, please upload a text-based PDF, DOCX, or TXT."
        )
    return cleaned


def _extract_pdf(raw_bytes: bytes) -> list[tuple[int, str]]:
    reader = PdfReader(BytesIO(raw_bytes))
    pages: list[tuple[int, str]] = []
    for idx, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        pages.append((idx, text))
    return pages


def _extract_docx(raw_bytes: bytes) -> list[tuple[int, str]]:
    doc = DocxDocument(BytesIO(raw_bytes))
    parts: list[str] = []
    for para in doc.paragraphs:
        if para.text.strip():
            parts.append(para.text.strip())
    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return [(1, "\n".join(parts))]


def _extract_plain_text(raw_bytes: bytes) -> list[tuple[int, str]]:
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        text = raw_bytes.decode("latin-1", errors="replace")
    return [(1, text)]


def _normalize_text(text: str) -> str:
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    compact: list[str] = []
    blank_run = 0
    for line in lines:
        if not line.strip():
            blank_run += 1
            if blank_run <= 1:
                compact.append("")
        else:
            blank_run = 0
            compact.append(line.strip())
    return "\n".join(compact).strip()
