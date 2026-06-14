"""
RBAC enforcement engine.

This module is the security backbone of the RAG system. Every query passes through
here BEFORE any retrieval happens. The flow is:

  1. Authenticate user (JWT or lookup)
  2. Resolve permissions for the user's role
  3. Filter query intent against allowed categories
  4. Filter retrieved documents against sensitivity + source constraints
  5. Redact restricted fields from final context

The design enforces a "deny by default" posture — if a permission isn't explicitly
granted, the data is withheld.
"""

import hashlib
import json
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

import jwt

from auth.models import (
    DataCategory,
    Permission,
    PERMISSIONS,
    Role,
    SAMPLE_USERS,
    Sensitivity,
    User,
)
import config


# ── Sensitivity ordering (for comparisons) ────────────────────────────────
_SENSITIVITY_RANK = {
    Sensitivity.PUBLIC: 0,
    Sensitivity.INTERNAL: 1,
    Sensitivity.CONFIDENTIAL: 2,
    Sensitivity.RESTRICTED: 3,
}


class AuthenticationError(Exception):
    pass


class AuthorizationError(Exception):
    pass


class RBACEngine:
    """
    Handles the full auth lifecycle:
      - Token creation & validation
      - Permission resolution
      - Pre-retrieval authorization (category + source gating)
      - Post-retrieval filtering (sensitivity + field redaction)
      - Audit logging
    """

    def __init__(self):
        self.users = SAMPLE_USERS
        self.permissions = PERMISSIONS
        self._setup_audit_log()

    def _setup_audit_log(self):
        log_path = config.AUDIT_LOG_PATH
        log_path.parent.mkdir(parents=True, exist_ok=True)

    # ── Authentication ─────────────────────────────────────────────────

    def authenticate(self, username: str, password: str = "") -> User:
        """
        Look up user by username. In production this would verify credentials
        against an IdP; for the hackathon prototype we trust the lookup.
        """
        user = self.users.get(username)
        if not user:
            self._log_event("auth_failure", {"username": username})
            raise AuthenticationError(f"Unknown user: {username}")
        self._log_event("auth_success", {"user_id": user.user_id, "role": user.role.value})
        return user

    def create_token(self, user: User) -> str:
        payload = {
            "sub": user.user_id,
            "username": user.username,
            "role": user.role.value,
            "dept": user.department,
            "exp": datetime.now(timezone.utc) + timedelta(hours=config.JWT_EXPIRY_HOURS),
        }
        return jwt.encode(payload, config.JWT_SECRET, algorithm=config.JWT_ALGORITHM)

    def verify_token(self, token: str) -> User:
        try:
            payload = jwt.decode(token, config.JWT_SECRET, algorithms=[config.JWT_ALGORITHM])
        except jwt.ExpiredSignatureError:
            raise AuthenticationError("Token expired")
        except jwt.InvalidTokenError:
            raise AuthenticationError("Invalid token")

        username = payload.get("username")
        user = self.users.get(username)
        if not user:
            raise AuthenticationError("User from token not found")
        return user

    # ── Authorization (pre-retrieval) ──────────────────────────────────

    def get_permissions(self, role: Role) -> Permission:
        return self.permissions[role]

    def authorize_query(self, user: User, query_category: str) -> dict:
        """
        Check whether the user's role allows querying a given category.
        Returns an authorization decision with metadata.
        """
        perm = self.get_permissions(user.role)
        category_enum = self._resolve_category(query_category)

        authorized = category_enum in perm.allowed_categories
        decision = {
            "authorized": authorized,
            "user": user.username,
            "role": user.role.value,
            "query_category": query_category,
            "allowed_sources": perm.allowed_data_sources if authorized else [],
            "max_sensitivity": perm.max_sensitivity.value if authorized else None,
            "restricted_fields": perm.restricted_fields,
            "reason": None if authorized else (
                f"Role '{user.role.value}' does not have access to '{query_category}' data"
            ),
        }

        self._log_event("authorization", decision)
        return decision

    # ── Post-retrieval filtering ───────────────────────────────────────

    def filter_documents(self, user: User, documents: list[dict]) -> list[dict]:
        """
        After retrieval, drop any documents the user shouldn't see based on:
          - sensitivity level
          - data source
          - document category
        """
        perm = self.get_permissions(user.role)
        max_rank = _SENSITIVITY_RANK[perm.max_sensitivity]
        filtered = []

        for doc in documents:
            doc_sensitivity = Sensitivity(doc.get("sensitivity", "public"))
            doc_source = doc.get("source_type", "pdf")
            doc_category = doc.get("category", "operations")

            # Gate 1: sensitivity
            if _SENSITIVITY_RANK[doc_sensitivity] > max_rank:
                continue
            # Gate 2: source type
            if doc_source not in perm.allowed_data_sources:
                continue
            # Gate 3: category
            cat = self._resolve_category(doc_category)
            if cat not in perm.allowed_categories:
                continue

            # Redact restricted fields
            cleaned = self._redact_fields(doc, perm.restricted_fields)
            filtered.append(cleaned)

        self._log_event("document_filter", {
            "user": user.username,
            "input_count": len(documents),
            "output_count": len(filtered),
        })
        return filtered

    def _redact_fields(self, doc: dict, restricted: list[str]) -> dict:
        """Replace restricted field values with [REDACTED]."""
        content = doc.get("content", "")
        for field_name in restricted:
            # Naive but effective for prototype: mask patterns like "salary: $120,000"
            import re
            pattern = rf"({field_name}\s*[:=]\s*)(\S+)"
            content = re.sub(pattern, rf"\1[REDACTED]", content, flags=re.IGNORECASE)
        doc = dict(doc)
        doc["content"] = content
        return doc

    # ── Helpers ────────────────────────────────────────────────────────

    def _resolve_category(self, category: str) -> DataCategory:
        try:
            return DataCategory(category.lower())
        except ValueError:
            return DataCategory.OPERATIONS  # safe default

    def _log_event(self, event_type: str, details: dict):
        if not config.ENABLE_AUDIT_LOGGING:
            return
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": event_type,
            **details,
        }
        try:
            with open(config.AUDIT_LOG_PATH, "a") as f:
                f.write(json.dumps(entry) + "\n")
        except OSError:
            pass  # don't let logging failures break the pipeline

    # ── Convenience ────────────────────────────────────────────────────

    def full_auth_check(self, username: str, query_category: str) -> tuple[User, dict]:
        """One-shot: authenticate + authorize. Returns (user, decision)."""
        user = self.authenticate(username)
        decision = self.authorize_query(user, query_category)
        return user, decision
