import sys
import uuid
import json

from pathlib import Path
from datetime import datetime, timezone

BASE = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BASE / "automation"))

from alert_database import get_connection
from alert_management import update_alert

alert_id = "TEST-" + str(uuid.uuid4())
now = datetime.now(timezone.utc).isoformat()

print("=" * 60)
print("MEDIPULSE 360 - ALERT LIFECYCLE TEST")
print("=" * 60)

connection = get_connection()

original_alerts = [
    tuple(row)
    for row in connection.execute("""
        SELECT alert_id, status, updated_at
        FROM alerts
        WHERE is_test = 0
        ORDER BY alert_id
    """).fetchall()
]

connection.execute("""
    INSERT INTO alerts (
        alert_id, rule_name, entity_id,
        entity_name, severity, title,
        message, observed_value, threshold_value,
        recipient_role, source, status,
        is_test, created_at, updated_at
    )
    VALUES (
        ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
        ?, ?, ?, ?, ?
    )
""", (
    alert_id,
    "bed_occupancy",
    "TEST-D001",
    "Test Department",
    "Critical",
    "Test bed occupancy alert",
    "Synthetic lifecycle validation",
    98,
    95,
    "Hospital Administrator",
    "Lifecycle Test",
    "Open",
    1,
    now,
    now
))

connection.execute("""
    INSERT INTO alert_audit (
        alert_id, action, performed_by,
        previous_status, new_status,
        details, action_time
    )
    VALUES (?, ?, ?, ?, ?, ?, ?)
""", (
    alert_id,
    "Created",
    "Test Engine",
    None,
    "Open",
    "Test alert created",
    now
))

connection.commit()
connection.close()

print("\nTest alert created:", alert_id)

checks = {}


def get_alert():

    connection = get_connection()

    try:
        return connection.execute("""
            SELECT *
            FROM alerts
            WHERE alert_id = ?
        """, (alert_id,)).fetchone()

    finally:
        connection.close()


# TEST 1: Initial status

checks["Initial status is Open"] = (
    get_alert()["status"] == "Open"
)


# TEST 2: Reject direct resolution

try:

    update_alert(
        alert_id,
        "resolve",
        "Test Administrator"
    )

    checks["Invalid resolution rejected"] = False

except ValueError:

    checks["Invalid resolution rejected"] = (
        get_alert()["status"] == "Open"
    )


# TEST 3: Acknowledge alert

update_alert(
    alert_id,
    "acknowledge",
    "Test Administrator"
)

alert = get_alert()

checks["Acknowledgement successful"] = (
    alert["status"] == "Acknowledged"
)

checks["Acknowledgement timestamp recorded"] = (
    alert["acknowledged_at"] is not None
)

checks["Acknowledged user recorded"] = (
    alert["acknowledged_by"] == "Test Administrator"
)


# TEST 4: Reject duplicate acknowledgement

try:

    update_alert(
        alert_id,
        "acknowledge",
        "Test Administrator"
    )

    checks["Duplicate acknowledgement rejected"] = False

except ValueError:

    checks["Duplicate acknowledgement rejected"] = (
        get_alert()["status"] == "Acknowledged"
    )


# TEST 5: Resolve alert

update_alert(
    alert_id,
    "resolve",
    "Test Administrator"
)

alert = get_alert()

checks["Resolution successful"] = (
    alert["status"] == "Resolved"
)

checks["Resolution timestamp recorded"] = (
    alert["resolved_at"] is not None
)


# TEST 6: Verify audit history

connection = get_connection()

audit = connection.execute("""
    SELECT action
    FROM alert_audit
    WHERE alert_id = ?
    ORDER BY audit_id
""", (alert_id,)).fetchall()

actions = [row["action"] for row in audit]

checks["Complete audit history"] = (
    actions == [
        "Created",
        "Acknowledged",
        "Resolved"
    ]
)


# TEST 7: Preserve original alerts

current_alerts = [
    tuple(row)
    for row in connection.execute("""
        SELECT alert_id, status, updated_at
        FROM alerts
        WHERE is_test = 0
        ORDER BY alert_id
    """).fetchall()
]

checks["Original alerts preserved"] = (
    original_alerts == current_alerts
)

connection.close()


# FINAL TEST REPORT

print("\n" + "=" * 60)
print("ALERT LIFECYCLE VALIDATION")
print("=" * 60)

for name, passed in checks.items():

    print(
        f"{'PASS' if passed else 'FAIL'} | {name}"
    )

passed_count = sum(checks.values())
failed_count = len(checks) - passed_count

report = {
    "test_alert_id": alert_id,
    "total_checks": len(checks),
    "passed": passed_count,
    "failed": failed_count,
    "checks": checks,
    "all_passed": all(checks.values())
}

report_path = (
    BASE / "docs" / "alert_lifecycle_report.json"
)

with open(report_path, "w") as file:

    json.dump(report, file, indent=4)

print("\nTotal checks:", len(checks))
print("Passed:", passed_count)
print("Failed:", failed_count)
print("Report saved:", report_path)

print("=" * 60)

if all(checks.values()):

    print("ALL ALERT LIFECYCLE TESTS PASSED")

else:

    print("ALERT LIFECYCLE VALIDATION FAILED")

print("=" * 60)

sys.exit(0 if all(checks.values()) else 1)