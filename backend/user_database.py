import sqlite3
import secrets

from datetime import datetime, timezone
from backend.auth import AUTH_DIR, hash_password

USER_DB = AUTH_DIR / "medipulse_users.db"


def get_user_connection():

    connection = sqlite3.connect(
        USER_DB,
        timeout=30
    )

    connection.row_factory = sqlite3.Row

    return connection


def initialize_users():

    connection = get_user_connection()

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

    users = [
        (
            "admin",
            "Hospital Administrator",
            "Hospital Administrator"
        ),
        (
            "doctor",
            "Hospital Doctor",
            "Doctor"
        ),
        (
            "operations",
            "Operations Manager",
            "Operations Manager"
        ),
        (
            "pharmacy",
            "Pharmacy Manager",
            "Pharmacy Manager"
        ),
        (
            "laboratory",
            "Laboratory Manager",
            "Laboratory Manager"
        ),
        (
            "analyst",
            "Data Analyst",
            "Data Analyst"
        )
    ]

    credentials = []

    for username, full_name, role in users:

        existing = connection.execute("""
            SELECT username
            FROM users
            WHERE username = ?
        """, (username,)).fetchone()

        if existing:
            continue

        password = secrets.token_urlsafe(16)

        connection.execute("""
            INSERT INTO users (
                username,
                full_name,
                password_hash,
                role,
                is_active,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            username,
            full_name,
            hash_password(password),
            role,
            1,
            datetime.now(timezone.utc).isoformat()
        ))

        credentials.append(
            f"Username: {username}\n"
            f"Password: {password}\n"
            f"Role: {role}\n"
        )

    connection.commit()

    if credentials:

        credentials_file = (
            AUTH_DIR / "local_credentials.txt"
        )

        with credentials_file.open(
            "a", encoding="utf-8"
        ) as file:

            file.write(
                "\n".join(credentials) + "\n"
            )

    print("=" * 60)
    print("MEDIPULSE 360 - USER ACCOUNT DATABASE")
    print("=" * 60)

    accounts = connection.execute("""
        SELECT username, role, is_active
        FROM users
        ORDER BY username
    """).fetchall()

    for account in accounts:

        status = (
            "Active"
            if account["is_active"]
            else "Inactive"
        )

        print(
            f"{account['username']} | "
            f"{account['role']} | "
            f"{status}"
        )

    print("-" * 60)
    print("Total users:", len(accounts))
    print("New users created:", len(credentials))
    print("Passwords securely hashed")
    print("Database:", USER_DB)

    print(
        "Local credentials:",
        AUTH_DIR / "local_credentials.txt"
    )

    connection.close()

    print("=" * 60)
    print("USER DATABASE INITIALIZATION COMPLETED")
    print("=" * 60)


if __name__ == "__main__":

    initialize_users()