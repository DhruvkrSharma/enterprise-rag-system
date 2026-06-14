import os
import csv
import json
import random
from datetime import datetime
from faker import Faker

fake = Faker()

# Base directories
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
CSV_DIR = os.path.join(DATA_DIR, "csv")
JSON_DIR = os.path.join(DATA_DIR, "json")
SQL_DIR = os.path.join(DATA_DIR, "sql")

NUM_EMPLOYEES = 250
NUM_INCIDENTS = 100
NUM_LOGIN_EVENTS = 500

departments = ["DEPT-ENG", "DEPT-HR", "DEPT-SEC", "DEPT-COMP", "DEPT-IT", "DEPT-FIN"]

def generate_sql_seed():
    """Generates hundreds of random employees and inserts them into the DB."""
    with open(os.path.join(SQL_DIR, "faker_seed.sql"), "w") as f:
        # Start IDs from 100 to avoid clashing with the core test users
        for i in range(100, 100 + NUM_EMPLOYEES):
            emp_id = f"EMP-{i:03d}"
            first = fake.first_name().replace("'", "")
            last = fake.last_name().replace("'", "")
            email = f"{first.lower()}.{last.lower()}@acmecorp.com"
            dept = random.choice(departments)
            title = fake.job().replace("'", "")
            hire_date = fake.date_between(start_date='-5y', end_date='today').isoformat()
            salary = random.randint(60000, 180000)
            
            # Write employee record
            f.write(f"INSERT OR IGNORE INTO employees VALUES ('{emp_id}', '{first}', '{last}', '{email}', '{dept}', '{title}', '{hire_date}', {salary}, 3, NULL, 'active', datetime('now'));\n")
            
            # Assign them the standard Employee role
            f.write(f"INSERT OR IGNORE INTO user_roles VALUES ('UR-{emp_id}', '{emp_id}', 'ROLE-EMP', 'EMP-006', datetime('now'), NULL);\n")
    print(f"Generated {NUM_EMPLOYEES} employees in faker_seed.sql")

def generate_incidents_csv():
    """Generates random incident reports for the CSV parser to ingest."""
    file_path = os.path.join(CSV_DIR, "faker_incidents.csv")
    with open(file_path, "w", newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["incident_id","date","severity","category","description","affected_system","status","assigned_to","resolution_time_hours","root_cause"])
        
        categories = ["malware", "phishing", "policy_violation", "data_breach", "unauthorized_access"]
        for i in range(1, NUM_INCIDENTS + 1):
            inc_id = f"INC-FAK-{i:04d}"
            date = fake.date_this_year().isoformat()
            severity = random.choice(["SEV1", "SEV2", "SEV3", "SEV4"])
            cat = random.choice(categories)
            desc = fake.sentence()
            system = random.choice(["Workstation", "Email", "File Server", "Cloud Storage", "VPN Gateway"])
            status = random.choice(["resolved", "investigating"])
            assignee = fake.name()
            res_time = round(random.uniform(0.5, 48.0), 1)
            root = fake.sentence()
            writer.writerow([inc_id, date, severity, cat, desc, system, status, assignee, res_time, root])
    print(f"Generated {NUM_INCIDENTS} incidents in faker_incidents.csv")

def generate_login_json():
    """Generates random JSON logs to simulate SIEM log ingestion."""
    events = []
    for _ in range(NUM_LOGIN_EVENTS):
        is_success = random.random() > 0.2
        user = fake.email()
        events.append({
            "timestamp": fake.date_time_this_month().isoformat() + "Z",
            "event": "login_success" if is_success else "login_failure",
            "user": user,
            "source_ip": fake.ipv4(),
            "location": fake.city(),
            "device": random.choice(["MacBook Pro", "ThinkPad", "iPhone", "Unknown"]),
            "mfa_used": is_success,
            "failure_reason": None if is_success else random.choice(["invalid_credentials", "invalid_mfa_token", "account_locked"])
        })
        
    with open(os.path.join(JSON_DIR, "faker_login_events.json"), "w") as f:
        json.dump(events, f, indent=2)
    print(f"Generated {NUM_LOGIN_EVENTS} login events in faker_login_events.json")

if __name__ == "__main__":
    print("Starting Faker data generation...")
    generate_sql_seed()
    generate_incidents_csv()
    generate_login_json()
    print("Synthetic enterprise scale-up complete!")
