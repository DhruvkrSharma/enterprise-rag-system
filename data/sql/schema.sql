-- AcmeCorp Enterprise Database Schema
-- This schema supports the RAG system's structured data needs

-- ── Departments ──────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS departments (
    dept_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    head_employee_id TEXT,
    budget_usd REAL,
    location TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

-- ── Employees ────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS employees (
    employee_id TEXT PRIMARY KEY,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    department_id TEXT REFERENCES departments(dept_id),
    job_title TEXT,
    hire_date TEXT,
    salary REAL,
    performance_rating INTEGER CHECK(performance_rating BETWEEN 1 AND 5),
    manager_id TEXT REFERENCES employees(employee_id),
    status TEXT DEFAULT 'active',
    created_at TEXT DEFAULT (datetime('now'))
);

-- ── Access Roles ─────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS access_roles (
    role_id TEXT PRIMARY KEY,
    role_name TEXT NOT NULL,
    description TEXT,
    clearance_level TEXT CHECK(clearance_level IN ('public', 'internal', 'confidential', 'restricted')),
    can_access_pii INTEGER DEFAULT 0,
    can_access_financial INTEGER DEFAULT 0,
    can_access_security_logs INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now'))
);

-- ── User-Role Mapping ────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS user_roles (
    mapping_id TEXT PRIMARY KEY,
    employee_id TEXT REFERENCES employees(employee_id),
    role_id TEXT REFERENCES access_roles(role_id),
    granted_by TEXT,
    granted_at TEXT DEFAULT (datetime('now')),
    expires_at TEXT
);

-- ── Assets ───────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS assets (
    asset_id TEXT PRIMARY KEY,
    asset_type TEXT NOT NULL,
    name TEXT NOT NULL,
    serial_number TEXT,
    assigned_to TEXT REFERENCES employees(employee_id),
    department_id TEXT REFERENCES departments(dept_id),
    purchase_date TEXT,
    purchase_cost REAL,
    status TEXT DEFAULT 'active',
    location TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

-- ── Compliance Records ───────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS compliance_records (
    record_id TEXT PRIMARY KEY,
    framework TEXT NOT NULL,
    control_id TEXT,
    status TEXT CHECK(status IN ('compliant', 'non_compliant', 'in_progress', 'not_applicable')),
    last_assessed TEXT,
    assessor TEXT,
    finding_description TEXT,
    remediation_deadline TEXT,
    evidence_link TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

-- ── Indices ──────────────────────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_employees_dept ON employees(department_id);
CREATE INDEX IF NOT EXISTS idx_employees_manager ON employees(manager_id);
CREATE INDEX IF NOT EXISTS idx_assets_assigned ON assets(assigned_to);
CREATE INDEX IF NOT EXISTS idx_user_roles_employee ON user_roles(employee_id);
CREATE INDEX IF NOT EXISTS idx_compliance_framework ON compliance_records(framework);
