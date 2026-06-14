"""
Data ingestion module.
Loads enterprise data from all sources into the document store.
"""

import csv
import json
import sqlite3
import uuid
import logging
from pathlib import Path
from retrieval.hybrid import DocumentStore
import config

logger = logging.getLogger(__name__)


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 100) -> list[str]:
    """Split text into overlapping chunks."""
    words = text.split()
    chunks = []
    for i in range(0, len(words), chunk_size - overlap):
        chunk = " ".join(words[i:i + chunk_size])
        if chunk.strip():
            chunks.append(chunk)
    return chunks


def load_text_documents(store: DocumentStore):
    """Load .txt documents from the documents directory."""
    docs_dir = config.DOCUMENTS_DIR
    if not docs_dir.exists():
        return

    # Metadata mapping for documents
    metadata_file = config.METADATA_DIR / "document_registry.json"
    doc_metadata = {}
    if metadata_file.exists():
        with open(metadata_file) as f:
            for entry in json.load(f):
                doc_metadata[entry["filename"]] = entry

    chunks = []
    for txt_file in docs_dir.glob("*.txt"):
        content = txt_file.read_text()
        meta = doc_metadata.get(txt_file.name, {})

        for i, chunk_text_content in enumerate(chunk_text(content)):
            chunks.append({
                "chunk_id": f"{txt_file.stem}_{i}",
                "content": chunk_text_content,
                "source": txt_file.name,
                "source_type": "pdf",
                "category": meta.get("category", "operations"),
                "sensitivity": meta.get("sensitivity", "internal"),
                "metadata": {
                    "owner": meta.get("owner", "unknown"),
                    "classification": meta.get("classification", "internal"),
                },
            })

    store.add_chunks(chunks)
    logger.info(f"Loaded {len(chunks)} chunks from {len(list(docs_dir.glob('*.txt')))} documents")


def load_csv_data(store: DocumentStore):
    """Load CSV files as searchable chunks."""
    csv_dir = config.CSV_DIR
    if not csv_dir.exists():
        return

    chunks = []
    for csv_file in csv_dir.glob("*.csv"):
        with open(csv_file) as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        # Group rows into chunks of 5
        for i in range(0, len(rows), 5):
            batch = rows[i:i+5]
            content = "\n".join(
                ", ".join(f"{k}: {v}" for k, v in row.items())
                for row in batch
            )
            category = "security" if "incident" in csv_file.stem.lower() else "operations"
            chunks.append({
                "chunk_id": f"{csv_file.stem}_{i}",
                "content": content,
                "source": csv_file.name,
                "source_type": "csv",
                "category": category,
                "sensitivity": "internal",
                "metadata": {"row_range": f"{i+1}-{i+len(batch)}"},
            })

    store.add_chunks(chunks)
    logger.info(f"Loaded {len(chunks)} chunks from CSV files")


def load_json_logs(store: DocumentStore):
    """Load JSON log files as searchable chunks."""
    json_dir = config.JSON_DIR
    if not json_dir.exists():
        return

    chunks = []
    for json_file in json_dir.glob("*.json"):
        with open(json_file) as f:
            data = json.load(f)

        entries = data if isinstance(data, list) else [data]

        for i in range(0, len(entries), 3):
            batch = entries[i:i+3]
            content = "\n".join(json.dumps(e, indent=2) for e in batch)
            chunks.append({
                "chunk_id": f"{json_file.stem}_{i}",
                "content": content,
                "source": json_file.name,
                "source_type": "json",
                "category": "security",
                "sensitivity": "confidential",
                "metadata": {"entry_range": f"{i+1}-{i+len(batch)}"},
            })

    store.add_chunks(chunks)
    logger.info(f"Loaded {len(chunks)} chunks from JSON logs")


def setup_sql_database():
    """Create and populate the SQLite database with enterprise tables."""
    db_path = config.BASE_DIR / "enterprise.db"
    conn = sqlite3.connect(str(db_path))
    c = conn.cursor()

    # Read and execute schema
    schema_file = config.SQL_DIR / "schema.sql"
    if schema_file.exists():
        c.executescript(schema_file.read_text())

    # Read and execute seed data
    seed_file = config.SQL_DIR / "seed_data.sql"
    if seed_file.exists():
        c.executescript(seed_file.read_text())

    # Load dynamic faker data if it exists
    faker_seed = config.SQL_DIR / "faker_seed.sql"
    if faker_seed.exists():
        c.executescript(faker_seed.read_text())

    conn.commit()
    conn.close()
    logger.info(f"SQLite database created at {db_path}")


def ingest_all(store: DocumentStore):
    """Run full ingestion pipeline."""
    logger.info("Starting data ingestion...")
    setup_sql_database()
    load_text_documents(store)
    load_csv_data(store)
    load_json_logs(store)
    logger.info("Building vector index...")
    store.build_vector_index()
    logger.info("Ingestion complete.")
