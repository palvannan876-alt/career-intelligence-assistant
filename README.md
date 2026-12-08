# Career Intelligence Assistant (Option 4)

A full-stack conversational AI assistant that analyzes a candidate's resume against multiple job descriptions (`Job #1`, `Job #2`, `Job #3`, ...) using **metadata-scoped hybrid RAG**, structured skill-gap extraction, strict grounding guardrails, and live RAG trace observability.

---

## 1. Quick Setup Instructions

### Option A: Local Development

#### Backend (FastAPI + Python)
```powershell
cd D:\career-intelligence-assistant\backend
.\.venv\Scripts\Activate.ps1
# Optional: copy ..\.env.example to ..\.env and add OPENAI_API_KEY or GEMINI_API_KEY
uvicorn app.main:app --reload --port 8000
```

#### Frontend (Next.js + TypeScript)
```powershell
cd D:\career-intelligence-assistant\frontend
npm install
npm run dev
```

Open **http://localhost:3000** and click **Load Sample Demo** (or upload your own Resume + JDs).  
> Configure an OpenAI key, Gemini key, or Ollama URL anytime via the **Provider Settings** modal in the header (or `.env`), or run offline in **Local Grounded Mode** with zero API key.

### Option B: Docker Compose
```powershell
cd D:\career-intelligence-assistant
copy .env.example .env
docker compose up --build
```

### Running Tests
```powershell
cd D:\career-intelligence-assistant\backend
.\.venv\Scripts\python.exe -m pytest tests -v
```

---

## 2. Architecture Overview

```text
┌────────────────────────────────────────────────────────────────────┐
│  Next.js Frontend (3-Panel Workspace + Live RAG Trace Inspector)   │
│  Sidebar (Resume + Multi-JD) │ Fit Matrix + Chat │ Trace Drawer    │
└───────────────────────────────┬────────────────────────────────────┘
                                │ REST Uploads + SSE Streaming
                                ▼
┌────────────────────────────────────────────────────────────────────┐
│  FastAPI Backend (backend/app/main.py)                             │
│  ├─ Ingestion:  parser.py (PDF/DOCX/TXT/MD) -> chunker.py         │
│  ├─ Storage:    vector_store.py (SQLite docs, chunks, vectors)     │
│  ├─ Fit Engine: fit_analyzer.py (canonical skill & gap matrix)     │
│  └─ RAG Engine: chat_engine.py                                     │
│       ├─ Scope Router ("Job #2" -> ["job-2"], "compare" -> all)    │
│       ├─ Scoped Hybrid Retriever (Dense Cosine + BM25 + RRF)       │
│       ├─ Guardrails (injection sanitization, strict citations)     │
│       └─ Provider Adapter (OpenAI / Gemini / Ollama / Local)       │
└────────────────────────────────────────────────────────────────────┘
```

---

## 3. RAG / LLM Approach & Decisions (Choices Considered vs. Final Choice)

| Layer | Options Considered | Final Choice & Reasoning |
| :--- | :--- | :--- |
| **LLM** | OpenAI `gpt-4o-mini`, Gemini `2.5-flash`, local Ollama, offline extractive | **Swappable adapter (`llm_provider.py`)** supporting OpenAI, Gemini, Ollama, and a deterministic **Local Grounded Mode** (`extractive-rag-v1`) so the app and test suite run reliably even without external API keys. |
| **Embedding Model** | OpenAI `text-embedding-3-small`, Gemini `text-embedding-004`, SentenceTransformers, local hashed n-grams | **Provider-matched embeddings + `hashed-ngram-256d` fallback** to avoid heavy 500MB local PyTorch/ONNX downloads while keeping dense similarity functional offline. |
| **Vector Database** | ChromaDB, Qdrant, pgvector, SQLite + pure-Python vector store | **SQLite (`CareerStore`) behind a clean repository boundary** — ChromaDB requires native C/Rust builds (`numpy==1.26.4`, `onnxruntime`) that lack wheels on Python 3.15 Windows. SQLite gives zero-friction local persistence and is trivial to swap for `pgvector` or Qdrant in prod. |
| **Orchestration Framework** | LangChain, LlamaIndex, custom lightweight Python pipeline | **Custom lightweight pipeline** (`parser` → `chunker` → `retriever` → `chat_engine`) — avoids framework abstraction bloat, keeps streaming SSE, token budgeting, and trace telemetry 100% transparent and testable. |
| **Chunking Strategy** | Fixed-character splitting vs. section-aware chunking | **Section-aware chunker (`chunker.py`)** detecting Resume/JD headings (~240 words, 40-word overlap) so skills, experience, and required qualifications keep section context and never bleed across documents. |
| **Retrieval Strategy** | Pure dense vector search vs. Hybrid (Dense + BM25) | **Metadata-scoped Hybrid Search (Cosine + BM25 + Reciprocal Rank Fusion)** run separately over `resume` and target `job_id` pools so `Job #1` never pollutes `Job #2` answers and exact acronyms (`Kubernetes`, `pgvector`) rank accurately. |
| **Prompt & Context Management** | Unbounded history vs. structured budget | **Structured context assembly** combining the skill snapshot, retrieved excerpts, and a **6-turn sliding conversation window**. |
| **Guardrails & Quality** | Basic prompt only vs. multi-layer checks | **4 active guardrail checks**: document readiness, regex prompt-injection redaction inside `<untrusted_document>` tags, scoped retrieval verification, and strict no-hallucination citation rules. |
| **Observability** | Console logs only vs. structured telemetry + UI | **Structured JSON logs + persisted `RagTrace`** surfaced live in the **RAG Trace Inspector** drawer (retrieval/LLM latency, tokens, resolved `job_id`s, guardrail pass/fail, and Dense/BM25/RRF scores). |

---

## 4. Key Technical Decisions & Why

1. **Metadata-Scoped Dual-Pool Retrieval over Global Top-K:** A single global top-k search across all uploaded documents causes cross-job contamination when comparing roles. Isolating retrieval per `doc_type="resume"` and `job_id="job-N"` guarantees clean per-role answers.
2. **Deterministic Skill Matrix + Conversational RAG:** Extracting canonical skills (`fit_analyzer.py`) on upload gives instant visual fit scores in the UI while the RAG pipeline handles nuanced, evidence-backed experience explanations and interview prep.
3. **First-Class Observability in the Product UI:** Exposing the `RagTrace` directly inside the **Trace Inspector** drawer makes debugging retrieval quality and demonstrating grounding effortless during reviews.

---

## 5. Productionizing on a Hyperscaler (AWS / GCP / Azure / Cloudflare)

To scale this prototype for multi-tenant production traffic:

1. **Compute & Edge Routing:** Host Next.js on **Cloudflare Pages/Workers** or **Cloud Run / AWS ECS Fargate**; run FastAPI behind an API Gateway/ALB with autoscaling and SSE streaming timeouts configured.
2. **Managed Vector & Object Storage:** Migrate `CareerStore` from SQLite to **PostgreSQL + `pgvector`** (RDS / Cloud SQL / Neon) or **Qdrant Cloud** with `tenant_id`, `doc_type`, and `job_id` indexes; store raw PDFs/DOCX files in **S3 / GCS / Cloudflare R2**.
3. **Asynchronous Ingestion Pipeline:** Offload parsing, OCR (AWS Textract / GCP Document AI for scanned PDFs), and embedding generation to a queue (**SQS / Cloud Tasks / BullMQ**).
4. **LLM Gateway, Rate Limiting & Caching:** Route model calls through **LiteLLM / Cloudflare AI Gateway** for semantic caching, per-user quotas, retries, and cost tracking.
5. **Observability & Continuous Evaluation:** Export OpenTelemetry traces to **Langfuse / Arize / Datadog** and gate prompt/retriever updates on a golden RAG evaluation dataset (context precision, faithfulness, and citation accuracy).

---

## 6. Personal Engineering Reflections *(Complete Before Final Submission)*

> [!IMPORTANT]
> Per the assignment instructions, the sections below are intentionally left for **your own thoughts and reflections** rather than LLM boilerplate. Fill these in before sharing your repo with Newpage Solutions:

### Engineering Standards Followed (and What Was Skipped)
- *Implemented in repo:* Typed Pydantic schemas, section-aware metadata isolation, 6 `pytest` unit/integration tests, containerized Docker Compose setup, structured trace logging.
- **[TODO — Your words]:** *Explain the engineering practices you prioritized (e.g., clean module boundaries, testability, observability) and what you intentionally skipped to stay within time constraints (e.g., user auth, DB migrations, OCR, Playwright E2E).*

### How I Used AI Tools in My Development Process
- **[TODO — Your words]:** *Share how you directed AI coding tools, how you verified and shaped generated code to match your standards, and your personal do's and don'ts with AI assistants.*

### What I'd Do Differently With More Time
- **[TODO — Your words]:** *Share concrete next iterations (e.g., automated LLM-as-a-judge RAG evals, cross-encoder reranking, side-by-side PDF citation highlighting, tailored resume bullet export).*

---

## 7. Screenshots & Video Walkthrough

### Application Workspace & Live RAG Trace Inspector
![Career Intelligence Assistant Workspace](docs/screenshots/career-intelligence-workspace.png)

### Demo Video
https://drive.google.com/file/d/1tHFanuniN8auzNMExRzT7yVA7U89QKWI/view?usp=drive_link
