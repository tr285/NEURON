"""Quick endpoint verification script for NEURON backend."""
import urllib.request
import json
import sys

BASE = "http://127.0.0.1:8765/api/v1"

def get(path):
    try:
        with urllib.request.urlopen(BASE + path, timeout=10) as r:
            return r.status, json.loads(r.read().decode())
    except Exception as e:
        return None, str(e)

endpoints = [
    "/health",
    "/overview",
    "/company/dashboard",
    "/company/floors",
    "/company/departments",
    "/company/employees?limit=5",
    "/company/projects?limit=5",
    "/models/providers",
    "/models/available",
    "/models/settings",
    "/dashboard/summary",
]

print("=== NEURON Backend Endpoint Verification ===\n")
all_ok = True
for ep in endpoints:
    status, data = get(ep)
    if status == 200:
        if isinstance(data, dict):
            print(f"  [OK] {ep} -> 200 ({len(data)} keys)")
        elif isinstance(data, list):
            print(f"  [OK] {ep} -> 200 ({len(data)} items)")
        else:
            print(f"  [OK] {ep} -> 200")
    else:
        print(f"  [FAIL] {ep} -> {status} {data}")
        all_ok = False

# Detailed dashboard check
status, data = get("/company/dashboard")
if status == 200:
    emp = data.get("employees", {})
    print(f"\nDashboard: {emp.get('total')} employees, {emp.get('online')} online, {emp.get('idle')} idle, {emp.get('active')} active")
    print(f"  {data.get('projects_total')} projects")
    tasks = data.get("tasks", {})
    print(f"  {tasks.get('total')} tasks ({tasks.get('completed')} completed, {tasks.get('failed')} failed)")

# Detailed employees check
status, data = get("/company/employees?limit=3")
if status == 200:
    print(f"\nSample employees:")
    for e in data:
        print(f"  {e.get('employee_code')}: {e.get('name')} ({e.get('role')}) - {e.get('status')} - Floor {e.get('floor_number')}")

print(f"\n{'ALL OK' if all_ok else 'SOME FAILURES'}")