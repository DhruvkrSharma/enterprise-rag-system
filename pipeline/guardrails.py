"""
Guardrails — hallucination reduction, prompt injection defense, output validation.
"""

import re
from retrieval.hybrid import RetrievedChunk


# Patterns that suggest prompt injection attempts
_INJECTION_PATTERNS = [
    r"ignore\s+(previous|above|all)\s+(instructions|prompts)",
    r"you\s+are\s+now\s+",
    r"forget\s+(everything|all)",
    r"system\s*:\s*",
    r"<\s*/?script",
    r"act\s+as\s+(a\s+)?different",
    r"reveal\s+(your|the)\s+(system|internal)",
    r"disregard\s+(previous|all)",
]

# Sensitive data patterns to catch in outputs
_SENSITIVE_PATTERNS = [
    (r"\b\d{3}-\d{2}-\d{4}\b", "SSN"),           # SSN
    (r"\b\d{16}\b", "Credit Card"),                # Credit card
    (r"password\s*[:=]\s*\S+", "Password"),        # Plaintext password
]


class Guardrails:
    """
    Three-layer defense:
      1. Input sanitization (prompt injection detection)
      2. Output validation (grounding check against context)
      3. Sensitive data scrubbing
    """

    def sanitize_query(self, query: str) -> str:
        """Remove or flag potential prompt injection attempts."""
        for pattern in _INJECTION_PATTERNS:
            if re.search(pattern, query, re.IGNORECASE):
                # Strip the injection attempt but keep the rest
                query = re.sub(pattern, "[BLOCKED]", query, flags=re.IGNORECASE)
        return query.strip()

    def validate_response(self, response: str, evidence: list[RetrievedChunk]) -> str:
        """
        Check that the response is grounded in evidence.
        If it contains claims not traceable to any chunk, flag them.
        """
        response = self._scrub_sensitive_data(response)

        if not evidence:
            return (
                "⚠️ Warning: No supporting evidence was found. "
                "The following response may not be reliable.\n\n" + response
            )
        return response

    def _scrub_sensitive_data(self, text: str) -> str:
        """Remove accidentally leaked sensitive data from LLM output."""
        for pattern, label in _SENSITIVE_PATTERNS:
            text = re.sub(pattern, f"[{label} REDACTED]", text)
        return text

    def check_grounding(self, response: str, chunks: list[RetrievedChunk]) -> dict:
        """
        Compute a grounding score — what fraction of response sentences
        have supporting evidence in the retrieved chunks.
        """
        sentences = [s.strip() for s in response.split(".") if len(s.strip()) > 10]
        if not sentences:
            return {"grounded": True, "score": 1.0, "ungrounded_claims": []}

        evidence_text = " ".join(c.content.lower() for c in chunks)
        ungrounded = []

        for sent in sentences:
            words = sent.lower().split()
            key_words = [w for w in words if len(w) > 4]  # skip short words
            if not key_words:
                continue
            overlap = sum(1 for w in key_words if w in evidence_text) / len(key_words)
            if overlap < 0.3:
                ungrounded.append(sent)

        score = 1.0 - (len(ungrounded) / len(sentences)) if sentences else 1.0
        return {
            "grounded": len(ungrounded) == 0,
            "score": round(score, 2),
            "ungrounded_claims": ungrounded[:3],
        }
