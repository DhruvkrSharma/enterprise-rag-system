"""
FastAPI application — exposes the RAG pipeline as a REST API.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from config import logger

from retrieval.hybrid import DocumentStore
from pipeline.rag import RAGPipeline, RAGResponse
from pipeline.explainability import ExplainabilityLayer
from pipeline.guardrails import Guardrails
from auth.rbac import RBACEngine, AuthenticationError, AuthorizationError
from ingestion.loader import ingest_all

# ── Global state ───────────────────────────────────────────────────────
store = DocumentStore()
pipeline: Optional[RAGPipeline] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global pipeline
    logger.info("Initializing Enterprise RAG system...")
    ingest_all(store)
    pipeline = RAGPipeline(store)
    logger.info("System ready.")
    yield
    logger.info("Shutting down.")


app = FastAPI(
    title="Enterprise RAG Assistant",
    description="Secure, context-aware RAG system with RBAC enforcement",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request / Response Models ──────────────────────────────────────────

class QueryRequest(BaseModel):
    question: str
    username: str


class QueryResponse(BaseModel):
    answer: str
    citations: list[dict]
    confidence: float
    query_category: str
    sources_used: list[str]
    processing_time_ms: float
    trace: dict
    access_decision: dict
    warnings: list[str]


class LoginRequest(BaseModel):
    username: str


class LoginResponse(BaseModel):
    token: str
    user_id: str
    role: str


# ── Endpoints ──────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {
        "status": "healthy",
        "documents_loaded": len(store.chunks),
        "pipeline_ready": pipeline is not None,
    }


@app.post("/auth/login", response_model=LoginResponse)
def login(req: LoginRequest):
    rbac = RBACEngine()
    try:
        user = rbac.authenticate(req.username)
        token = rbac.create_token(user)
        return LoginResponse(token=token, user_id=user.user_id, role=user.role.value)
    except AuthenticationError as e:
        raise HTTPException(status_code=401, detail=str(e))


@app.post("/query", response_model=QueryResponse)
def query(req: QueryRequest):
    if pipeline is None:
        raise HTTPException(status_code=503, detail="Pipeline not initialized")

    try:
        result = pipeline.query(req.username, req.question)
        return QueryResponse(
            answer=result.answer,
            citations=result.citations,
            confidence=result.confidence,
            query_category=result.query_category,
            sources_used=result.sources_used,
            processing_time_ms=result.processing_time_ms,
            trace=result.trace,
            access_decision=result.access_decision,
            warnings=result.warnings,
        )
    except AuthenticationError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except AuthorizationError as e:
        raise HTTPException(status_code=403, detail=str(e))


@app.get("/users")
def list_users():
    """List available demo users and their roles."""
    from auth.models import SAMPLE_USERS
    return {
        name: {"user_id": u.user_id, "role": u.role.value, "department": u.department}
        for name, u in SAMPLE_USERS.items()
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
