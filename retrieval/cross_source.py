"""
Cross-source retrieval and evidence fusion.
Gathers evidence from PDFs, SQL, CSV, and JSON logs, then merges results.
"""

import json
import csv
import sqlite3
from pathlib import Path
from typing import Optional
import config
from config import logger


class CrossSourceRetriever:
    """Pulls structured data from SQL/CSV/JSON to supplement vector retrieval."""

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or str(config.BASE_DIR / "enterprise.db")

    def query_sql(self, sql_query: str, params: tuple = ()) -> list[dict]:
        """Execute a read-only SQL query and return rows as dicts."""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(sql_query, params)
            rows = [dict(row) for row in cursor.fetchall()]
            conn.close()
            return rows
        except Exception as e:
            logger.error("SQL query execution failed", exc_info=True)
            return []

    def search_csv(self, filepath: Path, search_term: str, max_results: int = 10) -> list[dict]:
        """Search CSV rows for a term across all columns."""
        results = []
        try:
            with open(filepath, "r") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    row_text = " ".join(str(v) for v in row.values()).lower()
                    if search_term.lower() in row_text:
                        results.append(dict(row))
                        if len(results) >= max_results:
                            break
        except FileNotFoundError:
            pass
        return results

    def search_json_logs(self, filepath: Path, search_term: str, max_results: int = 10) -> list[dict]:
        """Search JSON log entries (one JSON object per line or a JSON array)."""
        results = []
        try:
            with open(filepath, "r") as f:
                content = f.read().strip()
                if content.startswith("["):
                    entries = json.loads(content)
                else:
                    entries = [json.loads(line) for line in content.splitlines() if line.strip()]

            for entry in entries:
                entry_text = json.dumps(entry).lower()
                if search_term.lower() in entry_text:
                    results.append(entry)
                    if len(results) >= max_results:
                        break
        except (FileNotFoundError, json.JSONDecodeError):
            pass
        return results

    def gather_evidence(self, query: str, target_sources: list[str], category: str) -> list[dict]:
        """
        Collect evidence from structured sources based on query category.
        Returns a list of evidence dicts ready for context building.
        """
        evidence = []

        if "sql" in target_sources:
            evidence.extend(self._sql_evidence(query, category))

        if "csv" in target_sources:
            for csv_file in config.CSV_DIR.glob("*.csv"):
                rows = self.search_csv(csv_file, query.split()[-1] if query.split() else query)
                for row in rows:
                    evidence.append({
                        "content": ", ".join(f"{k}: {v}" for k, v in row.items()),
                        "source": csv_file.name,
                        "source_type": "csv",
                        "category": category,
                        "sensitivity": "internal",
                    })

        if "json" in target_sources:
            for json_file in config.JSON_DIR.glob("*.json"):
                entries = self.search_json_logs(json_file, query.split()[0] if query.split() else query)
                for entry in entries:
                    evidence.append({
                        "content": json.dumps(entry, indent=2),
                        "source": json_file.name,
                        "source_type": "json",
                        "category": category,
                        "sensitivity": "confidential",
                    })

        return evidence

    def _sql_evidence(self, query: str, category: str) -> list[dict]:
        """Run pre-defined SQL queries based on category."""
        evidence = []
        query_lower = query.lower()

        sql_map = {
            "hr": [
                ("SELECT * FROM employees LIMIT 5", "employees"),
                ("SELECT * FROM departments LIMIT 5", "departments"),
            ],
            "security": [
                ("SELECT * FROM access_roles LIMIT 5", "access_roles"),
            ],
            "compliance": [
                ("SELECT * FROM compliance_records LIMIT 5", "compliance_records"),
            ],
            "operations": [
                ("SELECT * FROM assets LIMIT 5", "assets"),
            ],
        }

        queries = sql_map.get(category, [])
        for sql, table_name in queries:
            rows = self.query_sql(sql)
            if rows and "error" not in rows[0]:
                for row in rows:
                    evidence.append({
                        "content": ", ".join(f"{k}: {v}" for k, v in row.items()),
                        "source": f"{table_name} (SQL)",
                        "source_type": "sql",
                        "category": category,
                        "sensitivity": "confidential",
                    })
        return evidence
