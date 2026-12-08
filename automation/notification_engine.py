import os
import json
import uuid
import time
import ssl
import smtplib

from pathlib import Path
from datetime import datetime, timezone
from email.message import EmailMessage
from urllib.request import Request, urlopen
from alert_database import get_connection

BASE = Path(__file__).resolve().parents[1]

with open(
    BASE / "automation" / "notification_config.json"
) as file:
    CONFIG = json.load(file)


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def send_email(alert):

    config = CONFIG["email"]

    sender = os.environ.get(config["sender_env"])
    password = os.environ.get(config["password_env"])
    recipient = os.environ.get(config["recipient_env"])

    if not all([sender, password, recipient]):
        raise ValueError("Email credentials not configured")

    message = EmailMessage()

    message["Subject"] = (
        f"MediPulse 360 | {alert['severity']} | "
        f"{alert['title']}"
    )

    message["From"] = sender
    message["To"] = recipient

    message.set_content(
        f"MEDIPULSE 360 - HEALTHCARE ALERT\n\n"
        f"Alert ID: {alert['alert_id']}\n"
        f"Severity: {alert['severity']}\n"
        f"Entity: {alert['entity_name']}\n"
        f"Message: {alert['message']}\n"
        f"Assigned role: {alert['recipient_role']}\n"
        f"Source: {alert['source']}\n"
        f"Created at: {alert['created_at']}\n\n"
        f"Demonstration using synthetic healthcare data."
    )

    with smtplib.SMTP(
        config["smtp_host"],
        config["smtp_port"],
        timeout=20
    ) as server:

        if config["use_tls"]:
            server.starttls(
                context=ssl.create_default_context()
            )
        else:
            raise ValueError("TLS is required")

        server.login(sender, password)
        server.send_message(message)


def send_webhook(alert):

    config = CONFIG["webhook"]

    url = os.environ.get(config["url_env"])

    if not url:
        raise ValueError("Webhook URL not configured")

    payload = {
        "application": "MediPulse 360",
        "alert_id": alert["alert_id"],
        "severity": alert["severity"],
        "title": alert["title"],
        "message": alert["message"],
        "recipient_role": alert["recipient_role"],
        "created_at": alert["created_at"],
        "synthetic_data": True
    }

    request = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Idempotency-Key": alert["alert_id"]
        },
        method="POST"
    )

    with urlopen(
        request,
        timeout=config["timeout_seconds"]
    ) as response:

        if not 200 <= response.status < 300:
            raise RuntimeError("Webhook delivery failed")


def deliver_notification(alert, channel):

    connection = get_connection()

    try:

        connection.execute("BEGIN IMMEDIATE")

        existing = connection.execute("""
            SELECT notification_id
            FROM notifications
            WHERE alert_id = ?
            AND channel = ?
            AND delivery_status IN ('Sent', 'Pending')
        """, (
            alert["alert_id"],
            channel
        )).fetchone()

        if existing:
            connection.commit()
            return "Skipped"

        notification_id = str(uuid.uuid4())

        connection.execute("""
            INSERT INTO notifications (
                notification_id,
                alert_id,
                channel,
                recipient,
                delivery_status,
                attempt_count,
                created_at
            )
            VALUES (?, ?, ?, ?, 'Pending', 0, ?)
        """, (
            notification_id,
            alert["alert_id"],
            channel,
            alert["recipient_role"],
            timestamp()
        ))

        connection.commit()

        max_attempts = CONFIG["delivery"]["max_attempts"]

        for attempt in range(1, max_attempts + 1):

            connection.execute("""
                UPDATE notifications
                SET attempt_count = ?
                WHERE notification_id = ?
            """, (attempt, notification_id))

            connection.commit()

            try:

                if channel == "email":
                    send_email(alert)

                elif channel == "webhook":
                    send_webhook(alert)

            except Exception as error:

                # Avoid storing credentials or private URLs
                error_message = type(error).__name__

                connection.execute("""
                    UPDATE notifications
                    SET error_message = ?
                    WHERE notification_id = ?
                """, (
                    error_message,
                    notification_id
                ))

                connection.commit()

                if attempt < max_attempts:

                    time.sleep(
                        CONFIG["delivery"]["retry_delay_seconds"]
                    )

                    continue

                connection.execute("""
                    UPDATE notifications
                    SET delivery_status = 'Failed'
                    WHERE notification_id = ?
                """, (notification_id,))

                connection.execute("""
                    INSERT INTO alert_audit (
                        alert_id,
                        action,
                        performed_by,
                        details,
                        action_time
                    )
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    alert["alert_id"],
                    "Notification Failed",
                    "Notification Engine",
                    f"{channel}: {error_message}",
                    timestamp()
                ))

                connection.commit()

                return "Failed"

            connection.execute("""
                UPDATE notifications
                SET delivery_status = 'Sent',
                    sent_at = ?,
                    error_message = NULL
                WHERE notification_id = ?
            """, (
                timestamp(),
                notification_id
            ))

            connection.execute("""
                INSERT INTO alert_audit (
                    alert_id,
                    action,
                    performed_by,
                    details,
                    action_time
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                alert["alert_id"],
                "Notification Sent",
                "Notification Engine",
                f"Delivered through {channel}",
                timestamp()
            ))

            connection.commit()

            return "Sent"

    finally:
        connection.close()


def main():

    print("=" * 60)
    print("MEDIPULSE 360 - NOTIFICATION ENGINE")
    print("=" * 60)

    connection = get_connection()

    alerts = connection.execute("""
        SELECT *
        FROM alerts
        WHERE status = 'Open'
        AND is_test = 0
        ORDER BY
            CASE severity
                WHEN 'Critical' THEN 1
                ELSE 2
            END,
            created_at
    """).fetchall()

    connection.close()

    channels = [
        channel
        for channel in ["email", "webhook"]
        if CONFIG[channel]["enabled"]
    ]

    print("Open alerts:", len(alerts))
    print("Email enabled:", CONFIG["email"]["enabled"])
    print("Webhook enabled:", CONFIG["webhook"]["enabled"])

    results = {
        "Sent": 0,
        "Failed": 0,
        "Skipped": 0
    }

    if not channels:

        print("\nNo notification channels enabled.")
        print("External delivery has not been attempted.")

    else:

        for alert in alerts:

            for channel in channels:

                result = deliver_notification(
                    alert,
                    channel
                )

                results[result] += 1

                print(
                    f"{alert['severity']} | "
                    f"{alert['title']} | "
                    f"{channel} | {result}"
                )

    print("\nNOTIFICATION SUMMARY")

    print("Notifications sent:", results["Sent"])
    print("Notifications failed:", results["Failed"])
    print("Duplicates skipped:", results["Skipped"])

    print("=" * 60)
    print("NOTIFICATION ENGINE EXECUTION COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    main()