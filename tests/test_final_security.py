import sys
import json
import jwt
import sqlite3

from pathlib import Path
from datetime import datetime, timedelta, timezone
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.parse import urlencode

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

from backend.auth import SECRET_KEY, ALGORITHM
from backend.user_database import get_user_connection

API = "http://127.0.0.1:8000"

checks = []


def request(path, token=None, body=None, form=None):

    headers = {}
    data = None

    if token:
        headers["Authorization"] = f"Bearer {token}"

    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"

    if form is not None:
        data = urlencode(form).encode()
        headers["Content-Type"] = (
            "application/x-www-form-urlencoded"
        )

    req = Request(
        API + path,
        data=data,
        headers=headers
    )

    try:
        with urlopen(req, timeout=60) as response:
            return response.status

    except HTTPError as error:
        return error.code


def make_token(username, role, expired=False):

    now = datetime.now(timezone.utc)

    issued = (
        now - timedelta(hours=2)
        if expired else now
    )

    expiry = (
        now - timedelta(hours=1)
        if expired else now + timedelta(minutes=10)
    )

    return jwt.encode(
        {
            "sub": username,
            "role": role,
            "iat": issued,
            "exp": expiry,
            "iss": "medipulse-360"
        },
        SECRET_KEY,
        algorithm=ALGORITHM
    )


def check(name, actual, expected):

    passed = actual == expected

    checks.append({
        "test": name,
        "expected": expected,
        "actual": actual,
        "passed": passed
    })

    print(
        f"{'PASS' if passed else 'FAIL'} | "
        f"{name} | HTTP {actual}"
    )


print("=" * 60)
print("MEDIPULSE 360 - FINAL SECURITY VALIDATION")
print("=" * 60)

admin_token = make_token(
    "admin", "Hospital Administrator"
)

doctor_token = make_token(
    "doctor", "Doctor"
)

analyst_token = make_token(
    "analyst", "Data Analyst"
)

expired_token = make_token(
    "admin", "Hospital Administrator", expired=True
)

check(
    "Expired token rejected",
    request("/auth/me", expired_token),
    401
)

check(
    "Unknown user rejected",
    request(
        "/auth/me",
        make_token("unknown-user", "Doctor")
    ),
    401
)

check(
    "Incorrect role claim rejected",
    request(
        "/auth/me",
        make_token("doctor", "Hospital Administrator")
    ),
    401
)

# Test inactive account enforcement

connection = get_user_connection()

original_status = connection.execute(
    "SELECT is_active FROM users WHERE username = ?",
    ("analyst",)
).fetchone()["is_active"]

try:

    connection.execute(
        "UPDATE users SET is_active = 0 WHERE username = ?",
        ("analyst",)
    )

    connection.commit()

    check(
        "Inactive account rejected",
        request("/auth/me", analyst_token),
        401
    )

finally:

    connection.execute(
        "UPDATE users SET is_active = ? WHERE username = ?",
        (original_status, "analyst")
    )

    connection.commit()
    connection.close()


check(
    "Restored account accepted",
    request("/auth/me", analyst_token),
    200
)

# Test POST endpoint without changing real alerts

endpoint = "/alerts/TEST-NOT-FOUND/acknowledge"

body = {
    "acknowledged_by": "test-user"
}

check(
    "Unauthenticated POST rejected",
    request(endpoint, body=body),
    401
)

check(
    "Unauthorized doctor POST rejected",
    request(endpoint, doctor_token, body),
    403
)

check(
    "Unknown alert handled correctly",
    request(endpoint, admin_token, body),
    404
)

check(
    "Invalid request body rejected",
    request(endpoint, admin_token, {}),
    422
)

passed = sum(item["passed"] for item in checks)
failed = len(checks) - passed

report = {
    "total_checks": len(checks),
    "passed": passed,
    "failed": failed,
    "checks": checks
}

report_path = BASE / "docs" / "final_security_report.json"

report_path.write_text(
    json.dumps(report, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("FINAL SECURITY VALIDATION SUMMARY")
print("Total checks:", len(checks))
print("Passed:", passed)
print("Failed:", failed)
print("Report saved:", report_path)
print("=" * 60)

raise SystemExit(1 if failed else 0)