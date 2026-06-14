# Enterprise RAG Intelligence System

A secure, context-aware Retrieval-Augmented Generation system built for enterprise environments where data lives in silos, access is role-gated, and every answer needs a paper trail.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run RBAC tests
python tests/test_rbac.py

# Run the demo (15 query scenarios)
python demo.py

# Start the API server
python main.py
# → http://localhost:8000/docs
```

## What This Solves

Enterprise knowledge is scattered across PDFs, databases, spreadsheets, and log files. Employees can't find answers without knowing which system to check. When they do find something, there's no way to verify it's current, complete, or that they should even have access to it.

This system unifies retrieval across all those sources while enforcing strict access controls — the same employee who can read HR policies can't see security incident logs, and the same security analyst who monitors login events can't pull salary data.

## Architecture

```
                          ┌──────────────────────────┐
                          │      FastAPI Server       │
                          │      (main.py)            │
                          └──────────┬───────────────┘
                                     │
                    ┌────────────────┼────────────────┐
                    ▼                ▼                 ▼
            ┌──────────┐    ┌──────────────┐  ┌─────────────┐
            │   Auth   │    │    Query     │  │   Health    │
            │ /login   │    │   /query     │  │  /health    │
            └────┬─────┘    └──────┬───────┘  └─────────────┘
                 │                 │
                 ▼                 ▼
         ┌──────────────────────────────────────────────┐
         │              RAG Pipeline                     │
         │                                               │
         │  ┌─────────┐  ┌──────────┐  ┌─────────────┐ │
         │  │  RBAC   │→ │  Query   │→ │   Hybrid    │ │
         │  │ Engine  │  │  Router  │  │  Retriever  │ │
         │  └─────────┘  └──────────┘  └──────┬──────┘ │
         │                                     │        │
         │  ┌─────────┐  ┌──────────┐  ┌──────▼──────┐ │
         │  │ Guard-  │← │   LLM    │← │  Reranker   │ │
         │  │ rails   │  │Generator │  │ + Filtering │ │
         │  └─────────┘  └──────────┘  └─────────────┘ │
         └──────────────────────────────────────────────┘
                              │
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
      ┌──────────────┐ ┌──────────┐  ┌──────────────┐
      │  Documents   │ │   SQL    │  │  JSON Logs   │
      │  (PDF/TXT)   │ │ Database │  │  + CSV Data  │
      └──────────────┘ └──────────┘  └──────────────┘
```

## Pipeline Flow

Every query goes through these stages in order:

| Stage | What Happens |
|-------|-------------|
| 1. Authentication | Verify user identity (JWT or username lookup) |
| 2. Query Sanitization | Strip prompt injection attempts |
| 3. Classification | Route query to category (HR/Security/Compliance/Ops/Tech) |
| 4. **Authorization** | **RBAC check BEFORE any data retrieval** |
| 5. Hybrid Retrieval | BM25 + vector search with source filtering |
| 6. Cross-Source Fusion | Pull structured data from SQL/CSV/JSON |
| 7. Post-Retrieval Filter | Drop docs that exceed user's clearance |
| 8. Reranking | Score by relevance, keyword overlap, source diversity |
| 9. Context Building | Assemble evidence window within token budget |
| 10. LLM Generation | Generate answer grounded in retrieved evidence |
| 11. Output Guardrails | Scrub PII, validate grounding |
| 12. Citation Building | Attach source references to response |

## RBAC Design

Six roles with distinct access boundaries:

| Role | Categories | Max Sensitivity | PII | Salary | Security Logs |
|------|-----------|----------------|-----|--------|---------------|
| Employee | Ops, Tech | Internal | ✗ | ✗ | ✗ |
| Manager | Ops, Tech, HR | Confidential | ✗ | ✓* | ✗ |
| HR | HR, Compliance, Ops | Confidential | ✓ | ✓ | ✗ |
| Security Analyst | Security, Tech, Ops | Restricted | ✗ | ✗ | ✓ |
| Compliance Officer | Compliance, HR, Security, Ops | Restricted | ✓ | ✓ | ✓ |
| Admin | All | Restricted | ✓ | ✓ | ✓ |

*Manager salary access is scoped to their direct reports.

Authorization is enforced at three points:
1. **Pre-retrieval**: Query category checked against role permissions
2. **Post-retrieval**: Documents filtered by sensitivity level and source type
3. **Field-level**: Restricted fields (salary, SSN) redacted from context

## Data Sources

| Type | Files | Content |
|------|-------|---------|
| Documents (.txt) | 4 | HR Policy, Security Guidelines, Compliance Report, Architecture Docs |
| SQL (SQLite) | 6 tables | Employees, Departments, Access Roles, Assets, Compliance Records, User-Role Mappings |
| CSV | 2 | Incident Reports (12 records), Asset Inventory (12 records) |
| JSON Logs | 3 | Login Events (10), Security Alerts (8), Audit Trail (9) |
| Metadata | 1 | Document registry with classifications and access levels |

## Retrieval Strategy

### Hybrid Search
- **BM25** (weight 0.3): Catches exact keyword matches that embeddings miss
- **Vector Search** (weight 0.7): Semantic similarity via sentence-transformers
- **Fusion**: Reciprocal Rank Fusion (k=60) merges both ranked lists

### Query Router
Keyword-based classifier assigns queries to categories. Each category maps to relevant data sources:

```
HR queries       → PDFs, SQL, CSV, Metadata
Security queries → JSON logs, PDFs, SQL, CSV, Metadata
Compliance       → PDFs, SQL, CSV, JSON, Metadata
Operations       → CSV, SQL, JSON, PDFs
Technical        → PDFs, Metadata
```

## Hallucination Prevention

1. **System prompt** instructs the LLM to use ONLY provided context
2. **Confidence scoring** flags low-evidence answers
3. **Grounding check** measures token overlap between response and evidence
4. **Source citation** requirement — every claim must reference a source
5. **Answer rejection** when no relevant documents are found
6. **Sensitive data scrubbing** catches accidentally leaked PII in outputs

## Security Features

- JWT-based authentication with configurable expiry
- Prompt injection detection (regex pattern matching)
- Audit logging of all auth decisions and document access
- Field-level redaction for sensitive data (salary, SSN, etc.)
- Query sanitization before processing
- Deny-by-default access posture

## Tech Stack

| Component | Technology | Why |
|-----------|-----------|-----|
| API Framework | FastAPI | Async, auto-docs, Pydantic validation |
| Embeddings | sentence-transformers (all-MiniLM-L6-v2) | Fast, good quality, runs locally |
| Sparse Retrieval | rank-bm25 | Standard BM25, no external dependencies |
| LLM | OpenAI GPT-4o-mini (configurable) | Cost-effective, good instruction following |
| Database | SQLite | Zero setup, portable, sufficient for prototype |
| Auth | PyJWT | Lightweight JWT implementation |
| Vector Store | In-memory NumPy | Simple, no infrastructure needed |

## Project Structure

```
├── main.py                  # FastAPI application
├── config.py                # Centralized configuration
├── demo.py                  # Demo script with 15 example queries
├── auth/
│   ├── models.py            # User, Role, Permission dataclasses
│   └── rbac.py              # RBAC enforcement engine
├── retrieval/
│   ├── router.py            # Query classification & routing
│   ├── hybrid.py            # BM25 + vector hybrid retrieval
│   ├── cross_source.py      # SQL/CSV/JSON evidence gathering
│   └── reranker.py          # Result re-ranking
├── pipeline/
│   ├── rag.py               # Main RAG orchestrator
│   ├── explainability.py    # Traces, confidence scoring
│   └── guardrails.py        # Injection defense, grounding
├── ingestion/
│   └── loader.py            # Data loading & chunking
├── evaluation/
│   └── metrics.py           # Precision, recall, RBAC accuracy
├── data/
│   ├── documents/           # Enterprise policy documents
│   ├── sql/                 # Schema + seed data
│   ├── csv/                 # Incident reports, asset inventory
│   ├── json/                # Login events, security alerts, audit trail
│   └── metadata/            # Document classification registry
└── tests/
    └── test_rbac.py         # RBAC verification tests
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | System status and document count |
| POST | `/auth/login` | Get JWT token for a user |
| POST | `/query` | Submit a question (requires username) |
| GET | `/users` | List demo users and their roles |

## Configuration

Copy `.env.example` to `.env` and configure:

```bash
OPENAI_API_KEY=sk-your-key-here    # Optional — system works without it
LLM_MODEL=gpt-4o-mini
EMBEDDING_MODEL=all-MiniLM-L6-v2
CONFIDENCE_THRESHOLD=0.4
BM25_WEIGHT=0.3
VECTOR_WEIGHT=0.7
```

Without an API key, the system returns retrieved context directly instead of LLM-generated answers. All retrieval, RBAC, and explainability features work regardless.
