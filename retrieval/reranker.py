"""
Re-ranking module. Applies a lightweight cross-encoder style re-ranker
to boost the most relevant chunks after initial retrieval.
"""

from retrieval.hybrid import RetrievedChunk
import config


class Reranker:
    """
    Simple re-ranker that combines retrieval score with keyword overlap
    and source diversity bonus. A production system would use a cross-encoder
    model (e.g. ms-marco-MiniLM), but this is sufficient for the prototype.
    """

    def rerank(self, query: str, chunks: list[RetrievedChunk], top_k: int | None = None) -> list[RetrievedChunk]:
        top_k = top_k or config.RERANK_TOP_K
        query_tokens = set(query.lower().split())

        scored = []
        seen_sources = set()

        for chunk in chunks:
            chunk_tokens = set(chunk.content.lower().split())
            overlap = len(query_tokens & chunk_tokens) / max(len(query_tokens), 1)

            # Diversity bonus: first chunk from a source gets a boost
            diversity = 0.1 if chunk.source not in seen_sources else 0.0
            seen_sources.add(chunk.source)

            final_score = chunk.score * 0.6 + overlap * 0.3 + diversity
            scored.append((final_score, chunk))

        scored.sort(key=lambda x: x[0], reverse=True)

        results = []
        for score, chunk in scored[:top_k]:
            chunk.score = round(score, 4)
            results.append(chunk)
        return results
