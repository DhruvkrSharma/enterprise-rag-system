"""
Explainability layer — retrieval traces, confidence scoring, source attribution.
"""

from dataclasses import dataclass, asdict
from retrieval.hybrid import RetrievedChunk
from retrieval.router import RoutingDecision
import config


@dataclass
class RetrievalTrace:
    query: str
    category: str
    routing_confidence: float
    routing_reasoning: str
    auth_decision: str
    retrieved_count: int
    filtered_count: int
    reranked_count: int
    confidence: float
    sources_consulted: list[str]


class ExplainabilityLayer:
    """Builds human-readable explanations of how a response was generated."""

    def compute_confidence(self, chunks: list[RetrievedChunk], answer: str) -> float:
        """
        Confidence = weighted combination of:
          - Average retrieval score (how well chunks matched)
          - Coverage (did we find enough evidence)
          - Source diversity (multiple sources = more reliable)
        """
        if not chunks:
            return 0.0

        avg_score = sum(c.score for c in chunks) / len(chunks)
        coverage = min(len(chunks) / config.RERANK_TOP_K, 1.0)
        unique_sources = len(set(c.source_type for c in chunks))
        diversity = min(unique_sources / 3, 1.0)

        confidence = avg_score * 0.5 + coverage * 0.3 + diversity * 0.2
        return round(min(confidence, 1.0), 2)

    def build_trace(
        self,
        query: str,
        routing: RoutingDecision,
        auth_decision: dict,
        retrieved_count: int,
        filtered_count: int,
        reranked_count: int,
        confidence: float,
    ) -> dict:
        trace = RetrievalTrace(
            query=query,
            category=routing.category,
            routing_confidence=routing.confidence,
            routing_reasoning=routing.reasoning,
            auth_decision="granted" if auth_decision["authorized"] else "denied",
            retrieved_count=retrieved_count,
            filtered_count=filtered_count,
            reranked_count=reranked_count,
            confidence=confidence,
            sources_consulted=routing.target_sources,
        )
        return asdict(trace)

    def format_trace_human(self, trace: dict) -> str:
        """Format trace as human-readable string."""
        lines = [
            "── Retrieval Trace ──",
            f"  Query category : {trace['category']}",
            f"  Routing conf.  : {trace['routing_confidence']}",
            f"  Auth decision  : {trace['auth_decision']}",
            f"  Docs retrieved : {trace['retrieved_count']}",
            f"  After filtering: {trace['filtered_count']}",
            f"  After reranking: {trace['reranked_count']}",
            f"  Confidence     : {trace['confidence']}",
            f"  Sources        : {', '.join(trace['sources_consulted'])}",
            f"  Reasoning      : {trace['routing_reasoning']}",
        ]
        return "\n".join(lines)
