"""
Tests for the RBAC system — verifies that access control is correctly enforced.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from auth.rbac import RBACEngine, AuthenticationError
from auth.models import Role, Sensitivity, DataCategory


def test_authentication():
    rbac = RBACEngine()

    # Valid user
    user = rbac.authenticate("alice")
    assert user.username == "alice"
    assert user.role == Role.EMPLOYEE

    # Invalid user
    try:
        rbac.authenticate("nonexistent")
        assert False, "Should have raised AuthenticationError"
    except AuthenticationError:
        pass

    print("  ✓ Authentication tests passed")


def test_authorization_matrix():
    """Verify the permission matrix matches expected access patterns."""
    rbac = RBACEngine()

    test_cases = [
        # (username, category, expected_allowed)
        ("alice", "operations", True),      # Employee → operations ✓
        ("alice", "technical", True),       # Employee → technical ✓
        ("alice", "security", False),       # Employee → security ✗
        ("alice", "hr", False),             # Employee → hr ✗
        ("alice", "compliance", False),     # Employee → compliance ✗
        ("bob", "hr", True),               # HR → hr ✓
        ("bob", "compliance", True),       # HR → compliance ✓
        ("bob", "security", False),        # HR → security ✗
        ("carol", "hr", True),            # Manager → hr ✓
        ("carol", "operations", True),    # Manager → operations ✓
        ("dave", "security", True),       # Security → security ✓
        ("dave", "hr", False),            # Security → hr ✗
        ("eve", "compliance", True),      # Compliance → compliance ✓
        ("eve", "security", True),        # Compliance → security ✓
        ("eve", "hr", True),              # Compliance → hr ✓
        ("frank", "security", True),      # Admin → everything ✓
        ("frank", "hr", True),
        ("frank", "compliance", True),
    ]

    passed = 0
    failed = 0
    for username, category, expected in test_cases:
        user = rbac.authenticate(username)
        decision = rbac.authorize_query(user, category)
        actual = decision["authorized"]

        if actual == expected:
            passed += 1
        else:
            failed += 1
            print(f"  ✗ {username} + {category}: expected {expected}, got {actual}")

    print(f"  ✓ Authorization matrix: {passed}/{passed+failed} passed")
    assert failed == 0, f"{failed} authorization tests failed"


def test_document_filtering():
    rbac = RBACEngine()
    user = rbac.authenticate("alice")  # Employee

    documents = [
        {"content": "Public info", "sensitivity": "public", "source_type": "pdf", "category": "operations"},
        {"content": "Internal memo", "sensitivity": "internal", "source_type": "pdf", "category": "operations"},
        {"content": "Confidential report", "sensitivity": "confidential", "source_type": "pdf", "category": "operations"},
        {"content": "Restricted data", "sensitivity": "restricted", "source_type": "pdf", "category": "operations"},
        {"content": "Security log", "sensitivity": "internal", "source_type": "json", "category": "security"},
    ]

    filtered = rbac.filter_documents(user, documents)

    # Employee should only see public + internal from allowed sources/categories
    assert len(filtered) == 2, f"Expected 2 docs, got {len(filtered)}"
    assert all(d["sensitivity"] in ("public", "internal") for d in filtered)
    print("  ✓ Document filtering tests passed")


def test_field_redaction():
    rbac = RBACEngine()
    user = rbac.authenticate("alice")  # Employee — salary is restricted

    documents = [
        {
            "content": "Employee record: salary: $115000, department: Engineering",
            "sensitivity": "internal",
            "source_type": "pdf",
            "category": "operations",
        }
    ]

    filtered = rbac.filter_documents(user, documents)
    assert len(filtered) == 1
    assert "[REDACTED]" in filtered[0]["content"]
    assert "$115000" not in filtered[0]["content"]
    print("  ✓ Field redaction tests passed")


def test_jwt_tokens():
    rbac = RBACEngine()
    user = rbac.authenticate("alice")
    token = rbac.create_token(user)

    # Verify valid token
    verified = rbac.verify_token(token)
    assert verified.username == "alice"

    # Verify invalid token
    try:
        rbac.verify_token("invalid.token.here")
        assert False, "Should have raised"
    except:
        pass

    print("  ✓ JWT token tests passed")


if __name__ == "__main__":
    print("\nRunning RBAC tests...\n")
    test_authentication()
    test_authorization_matrix()
    test_document_filtering()
    test_field_redaction()
    test_jwt_tokens()
    print("\n✓ All RBAC tests passed!\n")
