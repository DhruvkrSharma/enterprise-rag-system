-- Seed data for enterprise database

-- Departments
INSERT OR IGNORE INTO departments VALUES ('DEPT-ENG', 'Engineering', 'EMP-003', 2400000, 'Building A, Floor 3', datetime('now'));
INSERT OR IGNORE INTO departments VALUES ('DEPT-HR', 'Human Resources', 'EMP-002', 800000, 'Building A, Floor 1', datetime('now'));
INSERT OR IGNORE INTO departments VALUES ('DEPT-SEC', 'Information Security', 'EMP-004', 1200000, 'Building B, Floor 2', datetime('now'));
INSERT OR IGNORE INTO departments VALUES ('DEPT-COMP', 'Compliance', 'EMP-005', 600000, 'Building A, Floor 2', datetime('now'));
INSERT OR IGNORE INTO departments VALUES ('DEPT-IT', 'IT Operations', 'EMP-006', 1800000, 'Building B, Floor 1', datetime('now'));
INSERT OR IGNORE INTO departments VALUES ('DEPT-FIN', 'Finance', 'EMP-010', 900000, 'Building A, Floor 4', datetime('now'));

-- Employees
INSERT OR IGNORE INTO employees VALUES ('EMP-001', 'Alice', 'Chen', 'alice@acmecorp.com', 'DEPT-ENG', 'Software Engineer', '2022-03-15', 115000, 4, 'EMP-003', 'active', datetime('now'));
INSERT OR IGNORE INTO employees VALUES ('EMP-002', 'Bob', 'Martinez', 'bob@acmecorp.com', 'DEPT-HR', 'HR Director', '2019-06-01', 145000, 4, NULL, 'active', datetime('now'));
INSERT OR IGNORE INTO employees VALUES ('EMP-003', 'Carol', 'Patel', 'carol@acmecorp.com', 'DEPT-ENG', 'Engineering Manager', '2020-01-10', 165000, 5, NULL, 'active', datetime('now'));
INSERT OR IGNORE INTO employees VALUES ('EMP-004', 'Dave', 'Kim', 'dave@acmecorp.com', 'DEPT-SEC', 'Senior Security Analyst', '2021-08-20', 135000, 4, NULL, 'active', datetime('now'));
INSERT OR IGNORE INTO employees VALUES ('EMP-005', 'Eve', 'Johnson', 'eve@acmecorp.com', 'DEPT-COMP', 'Compliance Officer', '2020-11-05', 128000, 3, NULL, 'active', datetime('now'));
INSERT OR IGNORE INTO employees VALUES ('EMP-006', 'Frank', 'O''Brien', 'frank@acmecorp.com', 'DEPT-IT', 'IT Director', '2018-02-14', 170000, 5, NULL, 'active', datetime('now'));
INSERT OR IGNORE INTO employees VALUES ('EMP-007', 'Grace', 'Liu', 'grace@acmecorp.com', 'DEPT-ENG', 'Frontend Developer', '2023-01-09', 105000, 3, 'EMP-003', 'active', datetime('now'));
INSERT OR IGNORE INTO employees VALUES ('EMP-008', 'Hank', 'Wilson', 'hank@acmecorp.com', 'DEPT-SEC', 'Security Engineer', '2022-07-11', 125000, 4, 'EMP-004', 'active', datetime('now'));
INSERT OR IGNORE INTO employees VALUES ('EMP-009', 'Iris', 'Nguyen', 'iris@acmecorp.com', 'DEPT-HR', 'HR Specialist', '2023-04-17', 85000, 3, 'EMP-002', 'active', datetime('now'));
INSERT OR IGNORE INTO employees VALUES ('EMP-010', 'Jack', 'Thompson', 'jack@acmecorp.com', 'DEPT-FIN', 'Finance Manager', '2019-09-22', 155000, 4, NULL, 'active', datetime('now'));
INSERT OR IGNORE INTO employees VALUES ('EMP-011', 'Karen', 'Davis', 'karen@acmecorp.com', 'DEPT-ENG', 'DevOps Engineer', '2021-05-03', 130000, 4, 'EMP-003', 'active', datetime('now'));
INSERT OR IGNORE INTO employees VALUES ('EMP-012', 'Leo', 'Brown', 'leo@acmecorp.com', 'DEPT-IT', 'System Administrator', '2022-10-28', 110000, 3, 'EMP-006', 'active', datetime('now'));

-- Access Roles
INSERT OR IGNORE INTO access_roles VALUES ('ROLE-EMP', 'Employee', 'Standard employee access', 'internal', 0, 0, 0, datetime('now'));
INSERT OR IGNORE INTO access_roles VALUES ('ROLE-MGR', 'Manager', 'Department manager with team oversight', 'confidential', 0, 0, 0, datetime('now'));
INSERT OR IGNORE INTO access_roles VALUES ('ROLE-HR', 'HR', 'Human resources with PII access', 'confidential', 1, 1, 0, datetime('now'));
INSERT OR IGNORE INTO access_roles VALUES ('ROLE-SEC', 'Security Analyst', 'Security team with log access', 'restricted', 0, 0, 1, datetime('now'));
INSERT OR IGNORE INTO access_roles VALUES ('ROLE-COMP', 'Compliance Officer', 'Full audit and compliance access', 'restricted', 1, 1, 1, datetime('now'));
INSERT OR IGNORE INTO access_roles VALUES ('ROLE-ADMIN', 'Admin', 'System administrator with full access', 'restricted', 1, 1, 1, datetime('now'));

-- User-Role Mappings
INSERT OR IGNORE INTO user_roles VALUES ('UR-001', 'EMP-001', 'ROLE-EMP', 'EMP-006', datetime('now'), NULL);
INSERT OR IGNORE INTO user_roles VALUES ('UR-002', 'EMP-002', 'ROLE-HR', 'EMP-006', datetime('now'), NULL);
INSERT OR IGNORE INTO user_roles VALUES ('UR-003', 'EMP-003', 'ROLE-MGR', 'EMP-006', datetime('now'), NULL);
INSERT OR IGNORE INTO user_roles VALUES ('UR-004', 'EMP-004', 'ROLE-SEC', 'EMP-006', datetime('now'), NULL);
INSERT OR IGNORE INTO user_roles VALUES ('UR-005', 'EMP-005', 'ROLE-COMP', 'EMP-006', datetime('now'), NULL);
INSERT OR IGNORE INTO user_roles VALUES ('UR-006', 'EMP-006', 'ROLE-ADMIN', 'EMP-006', datetime('now'), NULL);

-- Assets
INSERT OR IGNORE INTO assets VALUES ('AST-001', 'laptop', 'MacBook Pro 16" M3', 'SN-MB-2024-001', 'EMP-001', 'DEPT-ENG', '2024-01-15', 3499.00, 'active', 'Building A', datetime('now'));
INSERT OR IGNORE INTO assets VALUES ('AST-002', 'laptop', 'MacBook Pro 14" M3', 'SN-MB-2024-002', 'EMP-007', 'DEPT-ENG', '2024-01-15', 2499.00, 'active', 'Building A', datetime('now'));
INSERT OR IGNORE INTO assets VALUES ('AST-003', 'server', 'Dell PowerEdge R750', 'SN-DL-2023-015', NULL, 'DEPT-IT', '2023-06-20', 12500.00, 'active', 'DC-East', datetime('now'));
INSERT OR IGNORE INTO assets VALUES ('AST-004', 'monitor', 'LG 34" Ultrawide', 'SN-LG-2024-008', 'EMP-003', 'DEPT-ENG', '2024-02-10', 699.00, 'active', 'Building A', datetime('now'));
INSERT OR IGNORE INTO assets VALUES ('AST-005', 'server', 'Dell PowerEdge R750', 'SN-DL-2023-016', NULL, 'DEPT-IT', '2023-06-20', 12500.00, 'active', 'DC-West', datetime('now'));
INSERT OR IGNORE INTO assets VALUES ('AST-006', 'laptop', 'ThinkPad X1 Carbon', 'SN-TP-2024-003', 'EMP-004', 'DEPT-SEC', '2024-03-01', 1899.00, 'active', 'Building B', datetime('now'));
INSERT OR IGNORE INTO assets VALUES ('AST-007', 'network', 'Cisco Catalyst 9300', 'SN-CC-2023-022', NULL, 'DEPT-IT', '2023-09-15', 8750.00, 'active', 'Building A', datetime('now'));
INSERT OR IGNORE INTO assets VALUES ('AST-008', 'laptop', 'MacBook Air M2', 'SN-MB-2024-005', 'EMP-009', 'DEPT-HR', '2024-04-20', 1299.00, 'active', 'Building A', datetime('now'));

-- Compliance Records
INSERT OR IGNORE INTO compliance_records VALUES ('CR-001', 'SOX', 'SOX-AC-01', 'compliant', '2024-10-15', 'External Auditor', 'Access controls properly implemented', '2025-04-15', '/audits/sox/2024/ac01.pdf', datetime('now'));
INSERT OR IGNORE INTO compliance_records VALUES ('CR-002', 'GDPR', 'GDPR-DP-03', 'compliant', '2024-11-01', 'DPO', 'Data processing agreements updated for all vendors', '2025-05-01', '/audits/gdpr/2024/dp03.pdf', datetime('now'));
INSERT OR IGNORE INTO compliance_records VALUES ('CR-003', 'PCI-DSS', 'PCI-6.1', 'in_progress', '2024-09-20', 'InfoSec Team', 'WAF rule updates pending for PCI DSS v4.0', '2025-03-31', NULL, datetime('now'));
INSERT OR IGNORE INTO compliance_records VALUES ('CR-004', 'HIPAA', 'HIPAA-164.312', 'compliant', '2024-10-01', 'Compliance Team', 'PHI access controls verified', '2025-10-01', '/audits/hipaa/2024/312.pdf', datetime('now'));
INSERT OR IGNORE INTO compliance_records VALUES ('CR-005', 'ISO27001', 'A.9.2.1', 'compliant', '2024-11-10', 'External Auditor', 'User registration and deregistration process verified', NULL, '/audits/iso/2024/a921.pdf', datetime('now'));
INSERT OR IGNORE INTO compliance_records VALUES ('CR-006', 'SOX', 'SOX-IT-05', 'non_compliant', '2024-10-15', 'External Auditor', 'Stale admin accounts found during audit period', '2024-12-31', '/audits/sox/2024/it05.pdf', datetime('now'));
