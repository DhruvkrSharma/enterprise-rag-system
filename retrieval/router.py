"""
Query classification and routing.

Classifies incoming queries into one of five enterprise categories and
decides which data sources to hit. Uses a lightweight keyword + embedding
approach — fast enough for real-time, accurate enough for a prototype.
"""

from dataclasses import dataclass
from auth.models import DataCategory


@dataclass
class RoutingDecision:
    category: str
    confidence: float
    target_sources: list[str]
    reasoning: str


# ── Keyword signals per category ──────────────────────────────────────────
_CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "hr": [
        "leave", "salary", "compensation", "benefits", "onboarding", "hiring",
        "termination", "pto", "employee", "payroll", "promotion", "appraisal",
        "performance review", "hr policy", "maternity", "paternity", "handbook",
        "workplace", "harassment", "diversity", "remote work", "wfh",
    ],
    "security": [
        "breach", "incident", "vulnerability", "firewall", "malware", "phishing",
        "intrusion", "login", "failed login", "mfa", "2fa", "access log",
        "threat", "attack", "ransomware", "encryption", "vpn", "siem", "alert",
        "security incident", "unauthorized", "suspicious", "anomaly",
    ],
    "compliance": [
        "audit", "regulation", "gdpr", "hipaa", "sox", "iso 27001", "pci",
        "compliance", "policy violation", "data retention", "consent",
        "risk assessment", "regulatory", "framework", "certification", "control",
        "finding", "remediation", "gap analysis",
    ],
    "operations": [
        "asset", "inventory", "server", "uptime", "downtime", "deployment",
        "infrastructure", "network", "database", "maintenance", "sla",
        "capacity", "monitoring", "disk", "cpu", "memory", "outage",
    ],
    "technical": [
        "api", "documentation", "architecture", "code", "sdk", "integration",
        "microservice", "ci/cd", "pipeline", "kubernetes", "docker", "git",
        "tech stack", "system design", "specification", "endpoint",
    ],
}

# ── Source relevance by category ──────────────────────────────────────────
_CATEGORY_SOURCES: dict[str, list[str]] = {
    "hr": ["pdf", "sql", "csv", "metadata"],
    "security": ["json", "pdf", "sql", "csv", "metadata"],
    "compliance": ["pdf", "sql", "csv", "json", "metadata"],
    "operations": ["csv", "sql", "json", "pdf"],
    "technical": ["pdf", "metadata"],
}


class QueryRouter:
    """
    Two-stage classifier:
      1. Keyword scoring — fast, interpretable.
      2. If no clear winner, fall back to a default with low confidence.

    In a production system, stage 2 would use a small fine-tuned classifier
    or the embedding model. For the hackathon we keep it simple.
    """

    def classify(self, query: str) -> RoutingDecision:
        query_lower = query.lower()
        scores: dict[str, float] = {}

        for category, keywords in _CATEGORY_KEYWORDS.items():
            hits = sum(1 for kw in keywords if kw in query_lower)
            if hits > 0:
                scores[category] = hits / len(keywords)

        if not scores:
            return RoutingDecision(
                category="operations",
                confidence=0.3,
                target_sources=_CATEGORY_SOURCES["operations"],
                reasoning="No strong keyword match; defaulting to operations",
            )

        best_cat = max(scores, key=lambda k: scores[k])
        best_score = scores[best_cat]

        # Normalize to a 0-1 confidence (keyword density is usually low)
        confidence = min(best_score * 5, 1.0)

        return RoutingDecision(
            category=best_cat,
            confidence=round(confidence, 2),
            target_sources=_CATEGORY_SOURCES[best_cat],
            reasoning=f"Matched {int(best_score * len(_CATEGORY_KEYWORDS[best_cat]))} "
                      f"keywords in '{best_cat}' category",
        )

    def get_source_weights(self, category: str) -> dict[str, float]:
        """Returns a relevance weight for each data source given the category."""
        sources = _CATEGORY_SOURCES.get(category, ["pdf"])
        n = len(sources)
        # First source is most relevant, linear decay
        weights = {}
        for i, src in enumerate(sources):
            weights[src] = round(1.0 - (i * 0.15), 2)
        return weights
