"""FastAPI app exposing the RAG pipeline.

Endpoints:
    GET  /health            — pipeline + chroma status
    GET  /projects          — list of indexed projects
    POST /chat              — ask a question, get answer + sources + metrics
    POST /reload            — re-fetch from disk + rebuild Chroma collection
    GET  /metrics/summary   — aggregate stats across all logged queries

The pipeline is built once at startup via the lifespan handler so the first
request isn't slow.
"""

from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager
from typing import Any

from pathlib import Path as _PathLib

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from config import get_settings
from db import init_db, log_query, summary as metrics_summary
from document_loader import list_projects, reload_project_metadata
from evaluator import compute_metrics
from rag_pipeline import documents_to_sources, get_pipeline, reset_pipeline
from retriever import get_retriever


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("rag-chatbot")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    log.info("Starting RAG chatbot. LLM provider=%s", settings.llm_provider)

    try:
        init_db()
        log.info("SQLite query log ready at %s", settings.sqlite_db_path.resolve())
    except Exception as e:
        log.warning("SQLite init failed (logging will be skipped): %s", e)

    try:
        retriever = get_retriever()
        ingested = retriever.ingest_if_empty()
        if ingested:
            log.info("Ingested %d chunks into Chroma collection", ingested)
        else:
            log.info("Chroma collection already populated (%d docs)", retriever.count)
    except Exception as e:
        log.exception("Failed to initialize retriever: %s", e)

    try:
        get_pipeline()
        log.info("RAG pipeline ready.")
    except Exception as e:
        log.exception("Failed to build pipeline (continuing — /health will show degraded): %s", e)

    yield
    log.info("Shutting down.")


app = FastAPI(
    title="RAG Portfolio Chatbot",
    description="Ask questions about Ksheeraj Prakash's AI/ML project portfolio.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origin_list,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve any file dropped into backend/static/ at /static/<filename>.
# Used for resume PDFs and any other downloadables the bot may share.
_STATIC_DIR = _PathLib(__file__).parent / "static"
if _STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(_STATIC_DIR)), name="static")


@app.middleware("http")
async def request_logger(request: Request, call_next):
    t0 = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    log.info("%s %s -> %d (%dms)", request.method, request.url.path, response.status_code, elapsed_ms)
    return response


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=500)
    conversation_history: list[ChatMessage] = Field(default_factory=list)


class Source(BaseModel):
    project_name: str
    excerpt: str
    relevance_score: float
    repo_url: str = ""
    links: dict[str, str] = {}
    access_note: str = ""


class EvalMetrics(BaseModel):
    retrieval_score: float
    source_count: int
    response_length: int
    has_metrics: bool
    confidence: float
    latency_ms: int


class ChatResponse(BaseModel):
    answer: str
    sources: list[Source]
    eval_metrics: EvalMetrics
    detected_project: str | None = None
    suggested_followups: list[str] = []


@app.get("/")
def root() -> dict[str, str]:
    return {
        "service": "rag-portfolio-chatbot",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/health")
def health() -> dict[str, Any]:
    settings = get_settings()
    retriever_health = get_retriever().health()
    ok = retriever_health.get("vector_store_ok", retriever_health.get("chroma_ok", False))
    return {
        "status": "ok" if ok else "degraded",
        "doc_count": retriever_health.get("doc_count", 0),
        "vector_store": retriever_health.get("backend", settings.vector_store),
        "vector_store_ok": ok,
        "llm_provider": settings.llm_provider,
        "llm_model": settings.llm_model if settings.llm_provider == "openai" else settings.hf_llm_model,
    }


@app.get("/projects")
def projects() -> list[dict[str, Any]]:
    return list_projects()


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest, background: BackgroundTasks) -> ChatResponse:
    question = req.message.strip()
    if not question:
        raise HTTPException(status_code=422, detail="Message cannot be empty.")

    try:
        pipeline = get_pipeline()
    except Exception as e:
        log.exception("Pipeline unavailable")
        raise HTTPException(status_code=503, detail=f"RAG pipeline not ready: {e}")

    history = [{"role": m.role, "content": m.content} for m in req.conversation_history]
    try:
        result = pipeline.answer(question, history=history)
    except Exception as e:
        log.exception("LLM/retrieval failure")
        raise HTTPException(status_code=502, detail=f"Upstream failure: {e}")

    sources = documents_to_sources(result["source_documents"], result["scored_documents"])
    metrics = compute_metrics(result["answer"], result["scored_documents"], result["latency_ms"])
    detected = result.get("detected_project")

    background.add_task(
        log_query,
        question=question,
        answer=result["answer"],
        sources=sources,
        eval_metrics=metrics,
        detected_project=detected,
    )

    return ChatResponse(
        answer=result["answer"],
        sources=[Source(**s) for s in sources],
        eval_metrics=EvalMetrics(**metrics),
        detected_project=detected,
        suggested_followups=result.get("suggested_followups", []),
    )


@app.post("/reload")
def reload_index() -> dict[str, Any]:
    try:
        reload_project_metadata()
        count = get_retriever().reload()
        reset_pipeline()
        get_pipeline()
        return {"status": "ok", "ingested_chunks": count}
    except Exception as e:
        log.exception("Reload failed")
        raise HTTPException(status_code=500, detail=f"Reload failed: {e}")


@app.get("/metrics/summary")
def metrics_endpoint() -> dict[str, Any]:
    try:
        return metrics_summary()
    except Exception as e:
        log.exception("metrics/summary failed")
        raise HTTPException(status_code=500, detail=f"Metrics unavailable: {e}")
