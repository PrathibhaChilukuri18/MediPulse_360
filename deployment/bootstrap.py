import os
from datetime import datetime, timezone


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

    print("MEDIPULSE 360 CLOUD INITIALIZATION COMPLETED")


if __name__ == "__main__":
    initialize_cloud()