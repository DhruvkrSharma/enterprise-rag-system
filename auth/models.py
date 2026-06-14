"""
User and role models for the RBAC system.
Defines the complete role hierarchy, permissions matrix, and data sensitivity levels.
"""

from enum import Enum
from dataclasses import dataclass, field
from typing import Optional


class Role(str, Enum):
    EMPLOYEE = "employee"
    MANAGER = "manager"
    HR = "hr"
    SECURITY_ANALYST = "security_analyst"
    COMPLIANCE_OFFICER = "compliance_officer"
    ADMIN = "admin"


class Sensitivity(str, Enum):
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"


class DataCategory(str, Enum):
    HR = "hr"
    SECURITY = "security"
    COMPLIANCE = "compliance"
    OPERATIONS = "operations"
    TECHNICAL = "technical"
    FINANCIAL = "financial"


@dataclass
class User:
    user_id: str
    username: str
    role: Role
    department: str
    clearance_level: Sensitivity
    email: str = ""
    manager_id: Optional[str] = None


@dataclass
class Permission:
    """Defines what a role can access."""
    allowed_categories: list[DataCategory]
    max_sensitivity: Sensitivity
    allowed_data_sources: list[str]
    restricted_fields: list[str] = field(default_factory=list)
    can_access_pii: bool = False
    can_access_salary: bool = False
    can_view_security_logs: bool = False
    can_view_audit_trails: bool = False


# ── Permission Matrix ─────────────────────────────────────────────────────
# Each role maps to a Permission object that governs what data they can touch.

PERMISSIONS: dict[Role, Permission] = {
    Role.EMPLOYEE: Permission(
        allowed_categories=[DataCategory.OPERATIONS, DataCategory.TECHNICAL],
        max_sensitivity=Sensitivity.INTERNAL,
        allowed_data_sources=["pdf", "csv"],
        restricted_fields=["salary", "ssn", "performance_rating", "disciplinary_action"],
        can_access_pii=False,
        can_access_salary=False,
        can_view_security_logs=False,
        can_view_audit_trails=False,
    ),
    Role.MANAGER: Permission(
        allowed_categories=[DataCategory.OPERATIONS, DataCategory.TECHNICAL, DataCategory.HR],
        max_sensitivity=Sensitivity.CONFIDENTIAL,
        allowed_data_sources=["pdf", "csv", "sql"],
        restricted_fields=["ssn", "disciplinary_action"],
        can_access_pii=False,
        can_access_salary=True,  # own team only — enforced at query time
        can_view_security_logs=False,
        can_view_audit_trails=False,
    ),
    Role.HR: Permission(
        allowed_categories=[DataCategory.HR, DataCategory.COMPLIANCE, DataCategory.OPERATIONS],
        max_sensitivity=Sensitivity.CONFIDENTIAL,
        allowed_data_sources=["pdf", "csv", "sql", "metadata"],
        restricted_fields=["security_clearance"],
        can_access_pii=True,
        can_access_salary=True,
        can_view_security_logs=False,
        can_view_audit_trails=False,
    ),
    Role.SECURITY_ANALYST: Permission(
        allowed_categories=[DataCategory.SECURITY, DataCategory.TECHNICAL, DataCategory.OPERATIONS],
        max_sensitivity=Sensitivity.RESTRICTED,
        allowed_data_sources=["pdf", "csv", "json", "sql", "metadata"],
        restricted_fields=["salary", "ssn", "performance_rating"],
        can_access_pii=False,
        can_access_salary=False,
        can_view_security_logs=True,
        can_view_audit_trails=True,
    ),
    Role.COMPLIANCE_OFFICER: Permission(
        allowed_categories=[
            DataCategory.COMPLIANCE, DataCategory.HR, DataCategory.SECURITY,
            DataCategory.OPERATIONS,
        ],
        max_sensitivity=Sensitivity.RESTRICTED,
        allowed_data_sources=["pdf", "csv", "sql", "json", "metadata"],
        restricted_fields=[],
        can_access_pii=True,
        can_access_salary=True,
        can_view_security_logs=True,
        can_view_audit_trails=True,
    ),
    Role.ADMIN: Permission(
        allowed_categories=list(DataCategory),
        max_sensitivity=Sensitivity.RESTRICTED,
        allowed_data_sources=["pdf", "csv", "sql", "json", "metadata"],
        restricted_fields=[],
        can_access_pii=True,
        can_access_salary=True,
        can_view_security_logs=True,
        can_view_audit_trails=True,
    ),
}


# ── Sample Users ──────────────────────────────────────────────────────────

SAMPLE_USERS: dict[str, User] = {
    "alice": User(
        user_id="USR-001", username="alice", role=Role.EMPLOYEE,
        department="Engineering", clearance_level=Sensitivity.INTERNAL,
        email="alice@acmecorp.com", manager_id="USR-003",
    ),
    "bob": User(
        user_id="USR-002", username="bob", role=Role.HR,
        department="Human Resources", clearance_level=Sensitivity.CONFIDENTIAL,
        email="bob@acmecorp.com",
    ),
    "carol": User(
        user_id="USR-003", username="carol", role=Role.MANAGER,
        department="Engineering", clearance_level=Sensitivity.CONFIDENTIAL,
        email="carol@acmecorp.com",
    ),
    "dave": User(
        user_id="USR-004", username="dave", role=Role.SECURITY_ANALYST,
        department="InfoSec", clearance_level=Sensitivity.RESTRICTED,
        email="dave@acmecorp.com",
    ),
    "eve": User(
        user_id="USR-005", username="eve", role=Role.COMPLIANCE_OFFICER,
        department="Compliance", clearance_level=Sensitivity.RESTRICTED,
        email="eve@acmecorp.com",
    ),
    "frank": User(
        user_id="USR-006", username="frank", role=Role.ADMIN,
        department="IT", clearance_level=Sensitivity.RESTRICTED,
        email="frank@acmecorp.com",
    ),
}
