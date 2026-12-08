import argparse

from datetime import datetime, timezone
from alert_database import get_connection


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def list_alerts():

    connection = get_connection()

    try:

        alerts = connection.execute("""
            SELECT alert_id, severity, title,
                   entity_name, status
            FROM alerts
            ORDER BY
                CASE severity
                    WHEN 'Critical' THEN 1
                    ELSE 2
                END,
                created_at
        """).fetchall()

        print("\nAVAILABLE ALERTS")
        print("=" * 60)

        for alert in alerts:

            print("Alert ID:", alert["alert_id"])
            print("Severity:", alert["severity"])
            print("Title:", alert["title"])
            print("Entity:", alert["entity_name"])
            print("Status:", alert["status"])
            print("-" * 60)

        print("Total alerts:", len(alerts))

    finally:
        connection.close()


def update_alert(alert_id, action, performed_by):

    connection = get_connection()

    try:

        connection.execute("BEGIN IMMEDIATE")

        alert = connection.execute("""
            SELECT *
            FROM alerts
            WHERE alert_id = ?
        """, (alert_id,)).fetchone()

        if not alert:
            raise ValueError("Alert ID not found")

        previous_status = alert["status"]
        now = timestamp()

        if action == "acknowledge":

            if previous_status != "Open":
                raise ValueError(
                    "Only open alerts can be acknowledged"
                )

            new_status = "Acknowledged"

            connection.execute("""
                UPDATE alerts
                SET status = ?,
                    acknowledged_at = ?,
                    acknowledged_by = ?,
                    updated_at = ?
                WHERE alert_id = ?
            """, (
                new_status,
                now,
                performed_by,
                now,
                alert_id
            ))

        elif action == "resolve":

            if previous_status != "Acknowledged":
                raise ValueError(
                    "Alert must be acknowledged before resolution"
                )

            new_status = "Resolved"

            connection.execute("""
                UPDATE alerts
                SET status = ?,
                    resolved_at = ?,
                    updated_at = ?
                WHERE alert_id = ?
            """, (
                new_status,
                now,
                now,
                alert_id
            ))

        else:
            raise ValueError("Invalid action")

        connection.execute("""
            INSERT INTO alert_audit (
                alert_id,
                action,
                performed_by,
                previous_status,
                new_status,
                details,
                action_time
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            alert_id,
            new_status,
            performed_by,
            previous_status,
            new_status,
            f"Alert changed from {previous_status} to {new_status}",
            now
        ))

        connection.commit()

        print("\nALERT UPDATED SUCCESSFULLY")
        print("Alert ID:", alert_id)
        print("Previous status:", previous_status)
        print("New status:", new_status)
        print("Performed by:", performed_by)
        print("Audit record created successfully")

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


def show_audit():

    connection = get_connection()

    try:

        records = connection.execute("""
            SELECT *
            FROM alert_audit
            ORDER BY audit_id DESC
        """).fetchall()

        print("\nALERT AUDIT HISTORY")
        print("=" * 60)

        for record in records:

            print("Alert ID:", record["alert_id"])
            print("Action:", record["action"])
            print("Performed by:", record["performed_by"])
            print("Previous status:", record["previous_status"])
            print("New status:", record["new_status"])
            print("Action time:", record["action_time"])
            print("-" * 60)

        print("Total audit records:", len(records))

    finally:

        connection.close()


def main():

    parser = argparse.ArgumentParser(
        description="MediPulse 360 Alert Management"
    )

    parser.add_argument(
        "action",
        choices=[
            "list",
            "acknowledge",
            "resolve",
            "audit"
        ]
    )

    parser.add_argument("--alert-id")
    parser.add_argument("--user")

    args = parser.parse_args()

    print("=" * 60)
    print("MEDIPULSE 360 - ALERT MANAGEMENT")
    print("=" * 60)

    if args.action == "list":

        list_alerts()

    elif args.action == "audit":

        show_audit()

    else:

        if not args.alert_id or not args.user:
            parser.error(
                "--alert-id and --user are required"
            )

        try:

            update_alert(
                args.alert_id,
                args.action,
                args.user
            )

        except ValueError as error:

            parser.exit(1, f"ERROR: {error}\n")


if __name__ == "__main__":
    main()