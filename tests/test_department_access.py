import json
from pathlib import Path

from test_api_security import request, tokens

BASE = Path(__file__).resolve().parents[1]

tests = [
    ("admin", "/pharmacy/risk", 200),
    ("admin", "/laboratory/performance", 200),
    ("admin", "/alerts/my-department", 200),

    ("pharmacy", "/pharmacy/risk", 200),
    ("pharmacy", "/laboratory/performance", 403),
    ("pharmacy", "/alerts/my-department", 200),

    ("laboratory", "/laboratory/performance", 200),
    ("laboratory", "/pharmacy/risk", 403),
    ("laboratory", "/alerts/my-department", 200),

    ("operations", "/alerts/my-department", 200),
    ("doctor", "/alerts/my-department", 403),
    ("analyst", "/alerts/my-department", 403)
]

checks = []

print("=" * 60)
print("DEPARTMENT ACCESS VALIDATION")
print("=" * 60)

for username, endpoint, expected in tests:

    status, result = request(
        endpoint,
        token=tokens[username]
    )

    passed = status == expected

    checks.append({
        "username": username,
        "endpoint": endpoint,
        "expected": expected,
        "actual": status,
        "passed": passed
    })

    print(
        f"{'PASS' if passed else 'FAIL'} | "
        f"{username} | {endpoint} | HTTP {status}"
    )

# Verify alert isolation

allowed_roles = {
    "pharmacy": ["Pharmacy Manager"],
    "laboratory": ["Laboratory Manager"],
    "operations": [
        "Bed Manager",
        "Emergency Manager",
        "Hospital Administrator"
    ]
}

for username, roles in allowed_roles.items():

    status, result = request(
        "/alerts/my-department",
        token=tokens[username]
    )

    passed = (
        status == 200
        and all(
            alert["recipient_role"] in roles
            for alert in result["alerts"]
        )
    )

    checks.append({
        "test": f"{username} alert isolation",
        "passed": passed
    })

    print(
        f"{'PASS' if passed else 'FAIL'} | "
        f"{username} alert isolation"
    )

passed = sum(item["passed"] for item in checks)
failed = len(checks) - passed

report = {
    "total_checks": len(checks),
    "passed": passed,
    "failed": failed,
    "checks": checks
}

report_path = (
    BASE / "docs" / "department_access_report.json"
)

report_path.write_text(
    json.dumps(report, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("DEPARTMENT ACCESS SUMMARY")
print("Total checks:", len(checks))
print("Passed:", passed)
print("Failed:", failed)
print("Report saved:", report_path)
print("=" * 60)

raise SystemExit(1 if failed else 0)