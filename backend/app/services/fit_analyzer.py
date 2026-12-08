"""Structured skill extraction and resume-to-job fit analysis."""

from __future__ import annotations

import re

from app.models.schemas import ChunkRecord, DocumentInfo, FitSummary

# Canonical skill -> search aliases (lowercase)
SKILL_TAXONOMY: dict[str, tuple[str, ...]] = {
    "Python": ("python",),
    "TypeScript": ("typescript", "ts"),
    "JavaScript": ("javascript", "js", "es6"),
    "Java": ("java",),
    "Go": ("golang", "go"),
    "Rust": ("rust",),
    "SQL": ("sql",),
    "React": ("react", "reactjs", "react.js"),
    "Next.js": ("next.js", "nextjs"),
    "Node.js": ("node.js", "nodejs"),
    "FastAPI": ("fastapi",),
    "Django": ("django",),
    "Flask": ("flask",),
    "PostgreSQL": ("postgresql", "postgres"),
    "MongoDB": ("mongodb", "mongo"),
    "Redis": ("redis",),
    "ChromaDB": ("chromadb", "chroma"),
    "Pinecone": ("pinecone",),
    "Qdrant": ("qdrant",),
    "pgvector": ("pgvector",),
    "Docker": ("docker",),
    "Kubernetes": ("kubernetes", "k8s"),
    "Terraform": ("terraform",),
    "AWS": ("aws", "amazon web services"),
    "GCP": ("gcp", "google cloud", "google cloud platform"),
    "Azure": ("azure", "microsoft azure"),
    "Cloudflare": ("cloudflare", "cloudflare workers"),
    "CI/CD": ("ci/cd", "github actions", "gitlab ci", "jenkins"),
    "RAG": ("rag", "retrieval-augmented generation", "retrieval augmented generation"),
    "LLMs": ("llm", "llms", "large language models", "gpt-4", "openai", "gemini", "claude"),
    "LangChain": ("langchain",),
    "LlamaIndex": ("llamaindex",),
    "PyTorch": ("pytorch",),
    "TensorFlow": ("tensorflow",),
    "GraphQL": ("graphql",),
    "REST APIs": ("rest", "rest api", "restful"),
    "Kafka": ("kafka",),
    "Observability": ("observability", "opentelemetry", "prometheus", "grafana", "langfuse", "structlog"),
    "Pytest": ("pytest",),
    "Tailwind CSS": ("tailwind", "tailwindcss", "tailwind css"),
    "Git": ("git", "github"),
    "Linux": ("linux",),
    "Microservices": ("microservices",),
    "System Design": ("system design", "distributed systems"),
}


def extract_skills(text: str) -> list[str]:
    """Extract canonical technical skills from free text using boundary-safe matching."""
    lowered = text.lower()
    found: list[str] = []
    for canonical, aliases in SKILL_TAXONOMY.items():
        for alias in aliases:
            escaped = re.escape(alias)
            pattern = rf"(?<![a-z0-9]){escaped}(?![a-z0-9])"
            if re.search(pattern, lowered):
                found.append(canonical)
                break
    return found


def extract_jd_skill_tiers(chunks: list[ChunkRecord], full_text: str) -> tuple[list[str], list[str], list[str]]:
    """Return (all_skills, required_skills, preferred_skills) from a job description."""
    all_skills = extract_skills(full_text)
    required_set: list[str] = []
    preferred_set: list[str] = []

    for chunk in chunks:
        sec = chunk.metadata.section.lower()
        chunk_skills = extract_skills(chunk.text)
        if "preferred" in sec or "nice" in sec or "bonus" in sec:
            for s in chunk_skills:
                if s not in preferred_set:
                    preferred_set.append(s)
        elif "required" in sec or "responsibilit" in sec:
            for s in chunk_skills:
                if s not in required_set:
                    required_set.append(s)

    # If the JD didn't use explicit Required/Preferred headings, treat extracted skills as required.
    if not required_set:
        required_set = [s for s in all_skills if s not in preferred_set]

    return all_skills, required_set, preferred_set


def compute_fit_summary(resume: DocumentInfo | None, job: DocumentInfo) -> FitSummary:
    """Compare candidate resume skills against a specific job posting."""
    if resume is None:
        return FitSummary(
            job_id=job.job_id or job.doc_id,
            job_label=job.job_label or job.filename,
            match_score=0,
            matched_skills=[],
            missing_skills=job.required_skills,
            preferred_matched=[],
            preferred_missing=job.preferred_skills,
            summary="Upload your resume to calculate skill match and gap analysis.",
        )

    resume_set = set(resume.skills)
    req_skills = job.required_skills or job.skills
    pref_skills = job.preferred_skills

    matched = [s for s in req_skills if s in resume_set]
    missing = [s for s in req_skills if s not in resume_set]
    pref_matched = [s for s in pref_skills if s in resume_set]
    pref_missing = [s for s in pref_skills if s not in resume_set]

    total_weight = len(req_skills) * 1.0 + len(pref_skills) * 0.4
    earned_weight = len(matched) * 1.0 + len(pref_matched) * 0.4
    score = int(round((earned_weight / total_weight) * 100)) if total_weight > 0 else 50
    score = max(0, min(100, score))

    if missing:
        summary = (
            f"Matches {len(matched)}/{len(req_skills)} required skills. "
            f"Top gaps: {', '.join(missing[:4])}."
        )
    elif req_skills:
        summary = f"Strong match across all {len(req_skills)} extracted required skills."
    else:
        summary = "Uploaded successfully. Ask questions in chat for qualitative alignment."

    return FitSummary(
        job_id=job.job_id or job.doc_id,
        job_label=job.job_label or job.filename,
        match_score=score,
        matched_skills=matched,
        missing_skills=missing,
        preferred_matched=pref_matched,
        preferred_missing=pref_missing,
        summary=summary,
    )
