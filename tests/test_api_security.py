import json

from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.parse import urlencode

BASE = Path(__file__).resolve().parents[1]

API = "http://127.0.0.1:8000"

credentials_file = (
    BASE / "data" / "auth" / "local_credentials.txt"
)

credentials = {}
username = None

for line in credentials_file.read_text(
    encoding="utf-8"
).splitlines():

    if line.startswith("Username:"):
        username = line.split(":", 1)[1].strip()

    elif line.startswith("Password:") and username:
        credentials[username] = (
            line.split(":", 1)[1].strip()
        )


def request(path, token=None, form=None):

    headers = {}

    if token:
        headers["Authorization"] = f"Bearer {token}"

    body = None

    if form is not None:

        body = urlencode(form).encode()

        headers["Content-Type"] = (
            "application/x-www-form-urlencoded"
        )

    req = Request(
        API + path,
        data=body,
        headers=headers
    )

    try:

        with urlopen(req, timeout=120) as response:

            return (
                response.status,
                json.loads(response.read())
            )

    except HTTPError as error:

        return error.code, None


def login(username):

    status, result = request(
        "/auth/login",
        form={
            "username": username,
            "password": credentials[username]
        }
    )

    if status != 200:
        raise RuntimeError(
            f"Login failed for {username}: {status}"
        )

    return result["access_token"]


checks = []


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
print("MEDIPULSE 360 - API SECURITY TESTS")
print("=" * 60)

# Unauthenticated access

endpoints = [
    "/dashboard",
    "/patient/P00001",
    "/departments",
    "/beds/live",
    "/forecasts",
    "/alerts",
    "/events/live",
    "/risk",
    "/data-quality"
]

for endpoint in endpoints:

    status, _ = request(endpoint)

    check(
        f"Unauthenticated {endpoint}",
        status,
        401
    )


# Invalid token

status, _ = request(
    "/dashboard",
    token="invalid-token"
)

check("Invalid token rejected", status, 401)


# Incorrect password

status, _ = request(
    "/auth/login",
    form={
        "username": "admin",
        "password": "incorrect-test-password"
    }
)

check("Incorrect password rejected", status, 401)


# Login for all six roles

tokens = {}

for username in [
    "admin",
    "doctor",
    "operations",
    "pharmacy",
    "laboratory",
    "analyst"
]:

    tokens[username] = login(username)

    status, _ = request(
        "/auth/me",
        token=tokens[username]
    )

    check(
        f"{username} authentication",
        status,
        200
    )


# Role-based permissions

role_tests = [
    ("admin", "/dashboard", 200),
    ("admin", "/alerts", 200),

    ("doctor", "/patient/P00001", 200),
    ("doctor", "/data-quality", 403),
    ("doctor", "/alerts", 403),

    ("operations", "/beds/live", 200),
    ("operations", "/events/live", 200),
    ("operations", "/patient/P00001", 403),

    ("pharmacy", "/patient/P00001", 403),
    ("pharmacy", "/dashboard", 403),

    ("laboratory", "/departments", 200),
    ("laboratory", "/patient/P00001", 403),

    ("analyst", "/data-quality", 200),
    ("analyst", "/forecasts", 200),
    ("analyst", "/patient/P00001", 403)
]

for username, endpoint, expected in role_tests:

    status, _ = request(
        endpoint,
        token=tokens[username]
    )

    check(
        f"{username} access to {endpoint}",
        status,
        expected
    )


# Final report

passed = sum(
    item["passed"] for item in checks
)

failed = len(checks) - passed

report = {
    "total_checks": len(checks),
    "passed": passed,
    "failed": failed,
    "all_passed": failed == 0,
    "checks": checks
}

report_path = (
    BASE / "docs" / "api_security_report.json"
)

report_path.write_text(
    json.dumps(report, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("API SECURITY VALIDATION SUMMARY")
print("=" * 60)

print("Total checks:", len(checks))
print("Passed:", passed)
print("Failed:", failed)
print("Report saved:", report_path)

if failed == 0:
    print("ALL API SECURITY TESTS PASSED")
else:
    print("API SECURITY VALIDATION FAILED")

print("=" * 60)

if __name__ == "__main__":
    raise SystemExit(1 if failed else 0)