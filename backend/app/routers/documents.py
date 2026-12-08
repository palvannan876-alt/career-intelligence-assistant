"""Document upload, parsing, indexing, and fit overview endpoints."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.config import get_settings
from app.dependencies import get_store
from app.models.schemas import (
    DocumentInfo,
    DocumentsOverviewResponse,
    JobPasteRequest,
)
from app.services.chunker import chunk_document
from app.services.fit_analyzer import (
    compute_fit_summary,
    extract_jd_skill_tiers,
    extract_skills,
)
from app.services.llm_provider import embed_texts
from app.services.parser import extract_pages_from_bytes
from app.services.vector_store import CareerStore, utc_now_iso

router = APIRouter(prefix="/api/documents", tags=["documents"])


def _validate_size(raw_bytes: bytes, max_mb: int) -> None:
    limit = max_mb * 1024 * 1024
    if len(raw_bytes) > limit:
        raise HTTPException(status_code=413, detail=f"File exceeds {max_mb} MB upload limit.")


async def _index_resume_bytes(
    *,
    filename: str,
    raw_bytes: bytes,
    store: CareerStore,
) -> DocumentInfo:
    settings = get_settings()
    _validate_size(raw_bytes, settings.max_upload_mb)
    try:
        pages = extract_pages_from_bytes(filename, raw_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    full_text = "\n\n".join(text for _, text in pages)
    doc_id = f"resume_{uuid4().hex[:8]}"
    chunks = chunk_document(doc_id=doc_id, doc_type="resume", pages=pages)
    embeddings, _ = await embed_texts([c.text for c in chunks], settings)

    sections = list(dict.fromkeys(c.metadata.section for c in chunks))
    skills = extract_skills(full_text)
    doc = DocumentInfo(
        doc_id=doc_id,
        doc_type="resume",
        filename=filename,
        sections=sections,
        chunk_count=len(chunks),
        word_count=len(full_text.split()),
        skills=skills,
        created_at=utc_now_iso(),
    )
    store.save_document(
        doc=doc,
        raw_text=full_text,
        chunks=chunks,
        embeddings=embeddings,
        replace_resume=True,
    )
    return doc


async def _index_jd_pages(
    *,
    filename: str,
    title: str | None,
    pages: list[tuple[int, str]],
    store: CareerStore,
) -> DocumentInfo:
    settings = get_settings()
    full_text = "\n\n".join(text for _, text in pages)
    doc_id = f"jd_{uuid4().hex[:8]}"
    job_num = store.next_job_number()
    job_id = f"job-{job_num}"
    clean_title = (title or Path(filename).stem).strip() or f"Role {job_num}"
    job_label = f"Job #{job_num}: {clean_title}"

    chunks = chunk_document(
        doc_id=doc_id,
        doc_type="jd",
        pages=pages,
        job_id=job_id,
        job_label=job_label,
    )
    embeddings, _ = await embed_texts([c.text for c in chunks], settings)

    sections = list(dict.fromkeys(c.metadata.section for c in chunks))
    all_skills, required_skills, preferred_skills = extract_jd_skill_tiers(chunks, full_text)
    doc = DocumentInfo(
        doc_id=doc_id,
        doc_type="jd",
        filename=filename,
        job_id=job_id,
        job_label=job_label,
        sections=sections,
        chunk_count=len(chunks),
        word_count=len(full_text.split()),
        skills=all_skills,
        required_skills=required_skills,
        preferred_skills=preferred_skills,
        created_at=utc_now_iso(),
    )
    store.save_document(
        doc=doc,
        raw_text=full_text,
        chunks=chunks,
        embeddings=embeddings,
        replace_resume=False,
    )
    return doc


@router.get("", response_model=DocumentsOverviewResponse)
async def list_documents() -> DocumentsOverviewResponse:
    store = get_store()
    resume, jobs = store.list_documents()
    fit_summaries = [compute_fit_summary(resume, job) for job in jobs]
    return DocumentsOverviewResponse(resume=resume, jobs=jobs, fit_summaries=fit_summaries)


@router.post("/resume", response_model=DocumentInfo)
async def upload_resume(file: UploadFile = File(...)) -> DocumentInfo:
    store = get_store()
    raw_bytes = await file.read()
    return await _index_resume_bytes(
        filename=file.filename or "resume.txt",
        raw_bytes=raw_bytes,
        store=store,
    )


@router.post("/jobs/upload", response_model=DocumentInfo)
async def upload_job(
    file: UploadFile = File(...),
    title: str | None = Form(default=None),
) -> DocumentInfo:
    store = get_store()
    settings = get_settings()
    raw_bytes = await file.read()
    _validate_size(raw_bytes, settings.max_upload_mb)
    filename = file.filename or "job.txt"
    try:
        pages = extract_pages_from_bytes(filename, raw_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return await _index_jd_pages(filename=filename, title=title, pages=pages, store=store)


@router.post("/jobs/paste", response_model=DocumentInfo)
async def paste_job(req: JobPasteRequest) -> DocumentInfo:
    store = get_store()
    pages = extract_pages_from_bytes("pasted_job.txt", req.text.encode("utf-8"))
    return await _index_jd_pages(
        filename=f"{req.title}.txt",
        title=req.title,
        pages=pages,
        store=store,
    )


@router.delete("/jobs/{job_id}")
async def delete_job(job_id: str) -> dict[str, str | bool]:
    store = get_store()
    deleted = store.delete_job(job_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
    return {"deleted": True, "job_id": job_id}


@router.post("/load-sample", response_model=DocumentsOverviewResponse)
async def load_sample_workspace() -> DocumentsOverviewResponse:
    """Load bundled sample resume and 3 job descriptions for quick demo/evaluation."""
    store = get_store()
    sample_dir = Path(__file__).resolve().parents[3] / "sample_data"
    if not sample_dir.exists():
        raise HTTPException(status_code=404, detail="Sample data directory not found.")

    resume_file = sample_dir / "sample_resume.md"
    if resume_file.exists():
        await _index_resume_bytes(
            filename=resume_file.name,
            raw_bytes=resume_file.read_bytes(),
            store=store,
        )

    _, existing_jobs = store.list_documents()
    existing_filenames = {j.filename for j in existing_jobs}

    sample_jobs = [
        ("Forward Deployed AI Engineer", sample_dir / "job_1_fde_ai.txt"),
        ("Senior Backend & RAG Platform Engineer", sample_dir / "job_2_backend_rag.txt"),
        ("Full-Stack Cloud & ML Infrastructure Engineer", sample_dir / "job_3_fullstack_ml_infra.txt"),
    ]
    for title, path in sample_jobs:
        if path.exists() and path.name not in existing_filenames:
            pages = extract_pages_from_bytes(path.name, path.read_bytes())
            await _index_jd_pages(filename=path.name, title=title, pages=pages, store=store)

    return await list_documents()
