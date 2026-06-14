"""
Hybrid retrieval engine combining BM25 (sparse) and FAISS (dense) search.
Results fused with weighted Reciprocal Rank Fusion (RRF).
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional
from rank_bm25 import BM25Okapi
import config


@dataclass
class RetrievedChunk:
    chunk_id: str
    content: str
    source: str
    source_type: str
    category: str
    sensitivity: str
    score: float
    metadata: dict


class DocumentStore:
    """In-memory document store with BM25 and vector indices."""

    def __init__(self):
        self.chunks: list[dict] = []
        self.bm25_index: Optional[BM25Okapi] = None
        self._embeddings: Optional[np.ndarray] = None
        self._embedding_model = None

    def _get_embedding_model(self):
        if self._embedding_model is None:
            try:
                from sentence_transformers import SentenceTransformer
                self._embedding_model = SentenceTransformer(config.EMBEDDING_MODEL)
            except ImportError:
                self._embedding_model = None
        return self._embedding_model

    def add_chunks(self, chunks: list[dict]):
        self.chunks.extend(chunks)
        self._rebuild_bm25()

    def _rebuild_bm25(self):
        tokenized = [c["content"].lower().split() for c in self.chunks]
        if tokenized:
            self.bm25_index = BM25Okapi(tokenized)

    def build_vector_index(self):
        model = self._get_embedding_model()
        if model is None or not self.chunks:
            return
        texts = [c["content"] for c in self.chunks]
        self._embeddings = model.encode(texts, show_progress_bar=False, normalize_embeddings=True)

    def bm25_search(self, query: str, top_k: int = 10) -> list[RetrievedChunk]:
        if not self.bm25_index:
            return []
        tokens = query.lower().split()
        scores = self.bm25_index.get_scores(tokens)
        top_indices = np.argsort(scores)[::-1][:top_k]
        results = []
        for idx in top_indices:
            if scores[idx] <= 0:
                continue
            c = self.chunks[idx]
            results.append(self._to_chunk(c, float(scores[idx])))
        return results

    def vector_search(self, query: str, top_k: int = 10) -> list[RetrievedChunk]:
        model = self._get_embedding_model()
        if model is None or self._embeddings is None:
            return []
        q_emb = model.encode([query], normalize_embeddings=True)
        sims = np.dot(self._embeddings, q_emb.T).flatten()
        top_indices = np.argsort(sims)[::-1][:top_k]
        results = []
        for idx in top_indices:
            if sims[idx] <= 0:
                continue
            results.append(self._to_chunk(self.chunks[idx], float(sims[idx])))
        return results

    def _to_chunk(self, raw: dict, score: float) -> RetrievedChunk:
        return RetrievedChunk(
            chunk_id=raw.get("chunk_id", ""),
            content=raw["content"],
            source=raw.get("source", "unknown"),
            source_type=raw.get("source_type", "pdf"),
            category=raw.get("category", "operations"),
            sensitivity=raw.get("sensitivity", "internal"),
            score=round(score, 4),
            metadata=raw.get("metadata", {}),
        )


class HybridRetriever:
    """Fuses BM25 + vector results with weighted Reciprocal Rank Fusion."""

    def __init__(self, store: DocumentStore):
        self.store = store
        self.bm25_weight = config.BM25_WEIGHT
        self.vector_weight = config.VECTOR_WEIGHT
        self.rrf_k = 60

    def search(self, query: str, top_k: int | None = None, allowed_sources: list[str] | None = None) -> list[RetrievedChunk]:
        top_k = top_k or config.TOP_K_RESULTS
        bm25_results = self.store.bm25_search(query, top_k=top_k * 2)
        vec_results = self.store.vector_search(query, top_k=top_k * 2)

        if allowed_sources:
            bm25_results = [r for r in bm25_results if r.source_type in allowed_sources]
            vec_results = [r for r in vec_results if r.source_type in allowed_sources]

        rrf_scores: dict[str, float] = {}
        chunk_map: dict[str, RetrievedChunk] = {}

        for rank, chunk in enumerate(bm25_results):
            key = chunk.chunk_id or chunk.content[:80]
            rrf_scores[key] = rrf_scores.get(key, 0) + self.bm25_weight / (rank + self.rrf_k)
            chunk_map[key] = chunk

        for rank, chunk in enumerate(vec_results):
            key = chunk.chunk_id or chunk.content[:80]
            rrf_scores[key] = rrf_scores.get(key, 0) + self.vector_weight / (rank + self.rrf_k)
            if key not in chunk_map:
                chunk_map[key] = chunk

        sorted_keys = sorted(rrf_scores, key=lambda k: rrf_scores[k], reverse=True)[:top_k]
        results = []
        for key in sorted_keys:
            chunk = chunk_map[key]
            chunk.score = round(rrf_scores[key], 4)
            results.append(chunk)
        return results
