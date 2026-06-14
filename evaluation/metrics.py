"""
Evaluation metrics for the RAG system.
"""

from dataclasses import dataclass
from retrieval.hybrid import RetrievedChunk


@dataclass
class EvaluationResult:
    metric: str
    value: float
    details: str


class RAGEvaluator:
    """Computes quality metrics for RAG responses."""

    def retrieval_precision(self, retrieved: list[dict], relevant_ids: set[str]) -> EvaluationResult:
        """Precision = |relevant ∩ retrieved| / |retrieved|"""
        if not retrieved:
            return EvaluationResult("retrieval_precision", 0.0, "No documents retrieved")
        hits = sum(1 for d in retrieved if d.get("chunk_id") in relevant_ids)
        precision = hits / len(retrieved)
        return EvaluationResult("retrieval_precision", round(precision, 3),
                                f"{hits}/{len(retrieved)} relevant")

    def retrieval_recall(self, retrieved: list[dict], relevant_ids: set[str]) -> EvaluationResult:
        """Recall = |relevant ∩ retrieved| / |relevant|"""
        if not relevant_ids:
            return EvaluationResult("retrieval_recall", 0.0, "No relevant docs defined")
        hits = sum(1 for d in retrieved if d.get("chunk_id") in relevant_ids)
        recall = hits / len(relevant_ids)
        return EvaluationResult("retrieval_recall", round(recall, 3),
                                f"{hits}/{len(relevant_ids)} found")

    def rbac_accuracy(self, test_cases: list[dict]) -> EvaluationResult:
        """
        RBAC accuracy = correct access decisions / total test cases.
        Each test case: {"user_role": str, "query_category": str, "expected_allowed": bool, "actual_allowed": bool}
        """
        if not test_cases:
            return EvaluationResult("rbac_accuracy", 0.0, "No test cases")
        correct = sum(1 for tc in test_cases if tc["expected_allowed"] == tc["actual_allowed"])
        accuracy = correct / len(test_cases)
        return EvaluationResult("rbac_accuracy", round(accuracy, 3),
                                f"{correct}/{len(test_cases)} correct")

    def citation_accuracy(self, citations: list[dict], expected_sources: set[str]) -> EvaluationResult:
        """What fraction of cited sources are actually relevant."""
        if not citations:
            return EvaluationResult("citation_accuracy", 0.0, "No citations")
        hits = sum(1 for c in citations if c.get("source") in expected_sources)
        accuracy = hits / len(citations)
        return EvaluationResult("citation_accuracy", round(accuracy, 3),
                                f"{hits}/{len(citations)} correct sources")

    def grounding_score(self, response: str, evidence_texts: list[str]) -> EvaluationResult:
        """
        Grounding = fraction of response key terms that appear in evidence.
        Simple token overlap metric.
        """
        if not response or not evidence_texts:
            return EvaluationResult("grounding_score", 0.0, "Empty input")

        response_words = set(w.lower() for w in response.split() if len(w) > 4)
        evidence_words: set[str] = set()
        for text in evidence_texts:
            evidence_words.update(w.lower() for w in text.split() if len(w) > 4)

        if not response_words:
            return EvaluationResult("grounding_score", 1.0, "No significant words")

        overlap = len(response_words & evidence_words) / len(response_words)
        return EvaluationResult("grounding_score", round(overlap, 3),
                                f"{len(response_words & evidence_words)}/{len(response_words)} grounded")
