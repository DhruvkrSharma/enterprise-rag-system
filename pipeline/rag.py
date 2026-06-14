"""
Main RAG pipeline orchestrator.

Implements the full flow:
  User Query → Auth → Classify → Retrieve → Filter → Rerank → Generate → Cite

Uses LangChain for LLM integration and builds context windows carefully
to avoid exceeding token limits.
"""

import time
from dataclasses import dataclass, field
from typing import Optional

from auth.rbac import RBACEngine, AuthorizationError
from auth.models import User
from retrieval.router import QueryRouter
from retrieval.hybrid import HybridRetriever, DocumentStore, RetrievedChunk
from retrieval.cross_source import CrossSourceRetriever
from retrieval.reranker import Reranker
from pipeline.explainability import ExplainabilityLayer, RetrievalTrace
from pipeline.guardrails import Guardrails
import config
from config import logger


@dataclass
class RAGResponse:
    answer: str
    citations: list[dict]
    confidence: float
    trace: dict
    query_category: str
    sources_used: list[str]
    processing_time_ms: float
    access_decision: dict
    warnings: list[str] = field(default_factory=list)


SYSTEM_PROMPT = """You are an enterprise assistant for AcmeCorp. Answer questions using ONLY the provided context.

Rules:
1. Base your answer strictly on the retrieved evidence below.
2. If the context doesn't contain enough information, say so explicitly.
3. Never fabricate data, statistics, or policy details.
4. Cite your sources using [Source: filename] notation.
5. If information seems contradictory across sources, flag the discrepancy.
6. For numerical data, quote the exact figures from the source.
7. Keep answers concise and actionable.

Context:
{context}

Question: {question}

Answer (with citations):"""


class RAGPipeline:
    """Orchestrates the complete RAG flow with RBAC enforcement."""

    def __init__(self, document_store: DocumentStore):
        self.rbac = RBACEngine()
        self.router = QueryRouter()
        self.retriever = HybridRetriever(document_store)
        self.cross_source = CrossSourceRetriever()
        self.reranker = Reranker()
        self.explainability = ExplainabilityLayer()
        self.guardrails = Guardrails()
        self.document_store = document_store

    def query(self, username: str, question: str) -> RAGResponse:
        """Execute the full pipeline."""
        start = time.time()
        warnings = []

        # ── Step 1: Authentication ─────────────────────────────────
        user = self.rbac.authenticate(username)

        # ── Step 2: Query sanitization ─────────────────────────────
        clean_query = self.guardrails.sanitize_query(question)
        if clean_query != question:
            warnings.append("Query was sanitized for safety")

        # ── Step 3: Query classification ───────────────────────────
        routing = self.router.classify(clean_query)

        # ── Step 4: Authorization (BEFORE retrieval) ───────────────
        auth_decision = self.rbac.authorize_query(user, routing.category)

        if not auth_decision["authorized"]:
            elapsed = (time.time() - start) * 1000
            return RAGResponse(
                answer=f"Access denied. {auth_decision['reason']}. "
                       f"Your role ({user.role.value}) does not have permission to "
                       f"access {routing.category} data.",
                citations=[],
                confidence=1.0,
                trace={"stage": "authorization", "decision": "denied"},
                query_category=routing.category,
                sources_used=[],
                processing_time_ms=round(elapsed, 1),
                access_decision=auth_decision,
            )

        # ── Step 5: Hybrid retrieval ───────────────────────────────
        allowed_sources = auth_decision["allowed_sources"]
        chunks = self.retriever.search(clean_query, allowed_sources=allowed_sources)

        # ── Step 6: Cross-source evidence ──────────────────────────
        structured_evidence = self.cross_source.gather_evidence(
            clean_query, routing.target_sources, routing.category
        )
        # Convert structured evidence to chunk-compatible dicts for RBAC filtering
        evidence_dicts = []
        for ev in structured_evidence:
            evidence_dicts.append(ev)

        # ── Step 7: RBAC post-retrieval filtering ──────────────────
        chunk_dicts = [
            {
                "content": c.content,
                "source": c.source,
                "source_type": c.source_type,
                "category": c.category,
                "sensitivity": c.sensitivity,
                "chunk_id": c.chunk_id,
                "metadata": c.metadata,
            }
            for c in chunks
        ]
        all_docs = chunk_dicts + evidence_dicts
        filtered_docs = self.rbac.filter_documents(user, all_docs)

        # Convert back to chunks for reranking
        filtered_chunks = [
            RetrievedChunk(
                chunk_id=d.get("chunk_id", ""),
                content=d["content"],
                source=d.get("source", "unknown"),
                source_type=d.get("source_type", "pdf"),
                category=d.get("category", "operations"),
                sensitivity=d.get("sensitivity", "internal"),
                score=0.5,
                metadata=d.get("metadata", {}),
            )
            for d in filtered_docs
        ]

        # ── Step 8: Rerank ─────────────────────────────────────────
        reranked = self.reranker.rerank(clean_query, filtered_chunks)

        if not reranked:
            elapsed = (time.time() - start) * 1000
            return RAGResponse(
                answer="No relevant documents found for your query within your access scope.",
                citations=[],
                confidence=0.0,
                trace={"stage": "retrieval", "decision": "no_results"},
                query_category=routing.category,
                sources_used=[],
                processing_time_ms=round(elapsed, 1),
                access_decision=auth_decision,
            )

        # ── Step 9: Build context ──────────────────────────────────
        context = self._build_context(reranked)

        # ── Step 10: Generate response ─────────────────────────────
        answer = self._generate(clean_query, context)

        # ── Step 11: Guardrails check on output ────────────────────
        answer = self.guardrails.validate_response(answer, reranked)

        # ── Step 12: Build citations ───────────────────────────────
        citations = self._build_citations(reranked)

        # ── Step 13: Confidence scoring ────────────────────────────
        confidence = self.explainability.compute_confidence(reranked, answer)

        # ── Step 14: Build trace ───────────────────────────────────
        trace = self.explainability.build_trace(
            query=clean_query,
            routing=routing,
            auth_decision=auth_decision,
            retrieved_count=len(chunks),
            filtered_count=len(filtered_chunks),
            reranked_count=len(reranked),
            confidence=confidence,
        )

        elapsed = (time.time() - start) * 1000

        return RAGResponse(
            answer=answer,
            citations=citations,
            confidence=confidence,
            trace=trace,
            query_category=routing.category,
            sources_used=list(set(c.source for c in reranked)),
            processing_time_ms=round(elapsed, 1),
            access_decision=auth_decision,
            warnings=warnings,
        )

    def _build_context(self, chunks: list[RetrievedChunk], max_chars: int = 6000) -> str:
        """Concatenate chunks into a context string, respecting token budget."""
        parts = []
        total = 0
        for i, chunk in enumerate(chunks):
            entry = f"[Source {i+1}: {chunk.source}]\n{chunk.content}\n"
            if total + len(entry) > max_chars:
                break
            parts.append(entry)
            total += len(entry)
        return "\n".join(parts)

    def _generate(self, question: str, context: str) -> str:
        """Call the LLM. Falls back to a context-summary if API key missing."""
        prompt = SYSTEM_PROMPT.format(context=context, question=question)

        if config.GROQ_API_KEY and config.GROQ_API_KEY != "gsk-your-groq-api-key-here":
            try:
                from groq import Groq
                client = Groq(api_key=config.GROQ_API_KEY)
                response = client.chat.completions.create(
                    model=config.LLM_MODEL,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=config.LLM_TEMPERATURE,
                    max_tokens=config.LLM_MAX_TOKENS,
                )
                return response.choices[0].message.content or ""
            except Exception as e:
                logger.error("LLM call failed", exc_info=True)
                return f"LLM call failed ({e}). Falling back to context summary.\n\n{context[:1500]}"

        # Fallback: return context digest when no API key
        return (
            f"[Offline mode — no LLM API key configured]\n\n"
            f"Based on the retrieved evidence, here is the relevant information:\n\n"
            f"{context[:2000]}"
        )

    def _build_citations(self, chunks: list[RetrievedChunk]) -> list[dict]:
        return [
            {
                "source": c.source,
                "source_type": c.source_type,
                "relevance_score": c.score,
                "snippet": c.content[:200],
            }
            for c in chunks
        ]
