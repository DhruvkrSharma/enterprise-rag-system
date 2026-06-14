"""
Configuration module for Enterprise RAG system.
Centralizes all settings, paths, and environment-specific configuration.
"""

import os
from pathlib import Path
import logging

# --- Logging Configuration ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("enterprise_rag")
from dotenv import load_dotenv

load_dotenv()

# ── Paths ──────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DOCUMENTS_DIR = DATA_DIR / "documents"
SQL_DIR = DATA_DIR / "sql"
CSV_DIR = DATA_DIR / "csv"
JSON_DIR = DATA_DIR / "json"
METADATA_DIR = DATA_DIR / "metadata"
VECTOR_STORE_DIR = BASE_DIR / "vector_store"

# ── LLM Settings ──────────────────────────────────────────────────────────
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "llama-3.1-8b-instant")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.1"))
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "1024"))

# ── Retrieval Settings ────────────────────────────────────────────────────
TOP_K_RESULTS = int(os.getenv("TOP_K_RESULTS", "10"))
RERANK_TOP_K = int(os.getenv("RERANK_TOP_K", "5"))
BM25_WEIGHT = float(os.getenv("BM25_WEIGHT", "0.3"))
VECTOR_WEIGHT = float(os.getenv("VECTOR_WEIGHT", "0.7"))
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.4"))

# ── Security Settings ────────────────────────────────────────────────────
JWT_SECRET = os.getenv("JWT_SECRET", "enterprise-rag-secret-key-change-in-prod")
JWT_ALGORITHM = "HS256"
JWT_EXPIRY_HOURS = int(os.getenv("JWT_EXPIRY_HOURS", "8"))

# ── Database ──────────────────────────────────────────────────────────────
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'enterprise.db'}")

# ── Query Categories ──────────────────────────────────────────────────────
QUERY_CATEGORIES = [
    "hr",
    "security",
    "compliance",
    "operations",
    "technical",
]

# ── Data Source Registry ──────────────────────────────────────────────────
DATA_SOURCES = {
    "pdf": {"path": DOCUMENTS_DIR, "description": "Enterprise documents and policies"},
    "sql": {"path": SQL_DIR, "description": "Structured employee and asset data"},
    "csv": {"path": CSV_DIR, "description": "Incident reports and inventory"},
    "json": {"path": JSON_DIR, "description": "System logs and audit trails"},
    "metadata": {"path": METADATA_DIR, "description": "Document classifications"},
}

# ── Audit Settings ────────────────────────────────────────────────────────
AUDIT_LOG_PATH = BASE_DIR / "logs" / "audit.jsonl"
ENABLE_AUDIT_LOGGING = True
