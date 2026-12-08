from pathlib import Path
import re

FILE = Path(__file__).resolve().parent / "main.py"

ADMIN = "Hospital Administrator"
DOCTOR = "Doctor"
OPS = "Operations Manager"
LAB = "Laboratory Manager"
ANALYST = "Data Analyst"

permissions = {
    "/dashboard": [ADMIN, OPS, ANALYST],

    "/patient/{patient_id}": [ADMIN, DOCTOR],

    "/departments": [
        ADMIN, DOCTOR, OPS, LAB, ANALYST
    ],

    "/beds/live": [ADMIN, OPS],

    "/forecasts": [ADMIN, OPS, ANALYST],

    "/alerts": [ADMIN],

    "/alerts/{alert_id}/acknowledge": [ADMIN],

    "/events/live": [ADMIN, OPS],

    "/risk": [ADMIN, OPS, ANALYST],

    "/data-quality": [ADMIN, ANALYST]
}

code = FILE.read_text(encoding="utf-8")

updated = code

print("=" * 60)
print("MEDIPULSE 360 - ROLE BASED ACCESS CONTROL")
print("=" * 60)

for endpoint, roles in permissions.items():

    pattern = (
        r'(@app\.(?:get|post)\(\s*["\']'
        + re.escape(endpoint)
        + r'["\'])'
    )

    matches = list(re.finditer(pattern, updated))

    if len(matches) != 1:

        raise RuntimeError(
            f"Expected one endpoint: {endpoint}"
        )

    role_arguments = ", ".join(
        repr(role) for role in roles
    )

    dependency = (
        ", dependencies=[Depends("
        f"require_roles({role_arguments})"
        ")]"
    )

    match = matches[0]

    remaining = updated[match.end():].lstrip()

    if remaining.startswith(", dependencies="):

        print(f"ALREADY PROTECTED | {endpoint}")
        continue

    updated = (
        updated[:match.end()]
        + dependency
        + updated[match.end():]
    )

    print(f"PROTECTED | {endpoint}")

import_line = (
    "from fastapi import Depends\n"
    "from backend.auth import require_roles\n\n"
)

if not updated.startswith(import_line):

    updated = import_line + updated

compile(updated, str(FILE), "exec")

backup = FILE.with_name("main.py.bak")

if not backup.exists():

    backup.write_text(
        code, encoding="utf-8"
    )

FILE.write_text(
    updated, encoding="utf-8"
)

print("-" * 60)
print("Total protected endpoints:", len(permissions))
print("Python syntax validation: PASSED")
print("Backup created:", backup)
print("=" * 60)
print("RBAC CONFIGURATION COMPLETED")
print("=" * 60)