import os
from datetime import datetime, timezone



def load_alert_snapshot():
    import json
    from pathlib import Path
    from automation.alert_database import get_connection

    snapshot_path = os.getenv("MEDIPULSE_ALERT_SNAPSHOT")

    if not snapshot_path:
        return

    data = json.loads(
        Path(snapshot_path).read_text(encoding="utf-8")
    )

    alert_columns = (
        "alert_id", "rule_name", "entity_id", "entity_name",
        "severity", "title", "message", "observed_value",
        "threshold_value", "recipient_role", "source",
        "status", "is_test", "created_at", "updated_at",
        "acknowledged_at", "acknowledged_by", "resolved_at"
    )

    notification_columns = (
        "notification_id", "alert_id", "channel", "recipient",
        "delivery_status", "attempt_count", "created_at",
        "sent_at", "error_message"
    )

    connection = get_connection()

    try:
        with connection:
            for table, columns, records in (
                ("alerts", alert_columns, data["alerts"]),
                ("notifications", notification_columns, data["notifications"])
            ):
                placeholders = ", ".join("?" for _ in columns)

                connection.executemany(
                    f"INSERT INTO {table} ({', '.join(columns)}) "
                    f"VALUES ({placeholders}) "
                    f"ON CONFLICT({columns[0]}) DO NOTHING",
                    [tuple(record[column] for column in columns)
                     for record in records]
                )

        print("SAVED ALERT SNAPSHOT LOADED")

    finally:
        connection.close()


def initialize_cloud():

    jwt_secret = os.getenv("MEDIPULSE_JWT_SECRET", "")
    admin_password = os.getenv("MEDIPULSE_ADMIN_PASSWORD", "")

    if len(jwt_secret) < 32:
        raise RuntimeError("Cloud JWT secret is missing or too short")

    if len(admin_password) < 16:
        raise RuntimeError("Cloud administrator password is missing or too short")

    from backend.auth import hash_password
    from backend.user_database import get_user_connection
    from automation.alert_database import initialize_database

    users = [
        ("admin", "Hospital Administrator", "Hospital Administrator"),
        ("doctor", "Hospital Doctor", "Doctor"),
        ("operations", "Operations Manager", "Operations Manager"),
        ("pharmacy", "Pharmacy Manager", "Pharmacy Manager"),
        ("laboratory", "Laboratory Manager", "Laboratory Manager"),
        ("analyst", "Data Analyst", "Data Analyst")
    ]

    connection = get_user_connection()

    try:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                full_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            )
        """)

        for username, full_name, role in users:

            password = os.getenv(
                f"MEDIPULSE_{username.upper()}_PASSWORD"
            )

            if not password:
                continue

            if len(password) < 16:
                raise RuntimeError(
                    f"Password too short for {username}"
                )

            connection.execute("""
                INSERT INTO users (
                    username,
                    full_name,
                    password_hash,
                    role,
                    is_active,
                    created_at
                )
                VALUES (?, ?, ?, ?, 1, ?)
                ON CONFLICT(username) DO UPDATE SET
                    password_hash = excluded.password_hash,
                    role = excluded.role,
                    is_active = 1
            """, (
                username,
                full_name,
                hash_password(password),
                role,
                datetime.now(timezone.utc).isoformat()
            ))

        connection.commit()

    finally:
        connection.close()

    initialize_database()
    load_alert_snapshot()

    print("MEDIPULSE 360 CLOUD INITIALIZATION COMPLETED")


if __name__ == "__main__":
    initialize_cloud()